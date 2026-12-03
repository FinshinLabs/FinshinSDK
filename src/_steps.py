"""分步输入

- 定义按人存卡的流程
- 定义按命令声明绑定的分步入口
"""

from collections.abc import Awaitable, Callable
from typing import Generic, TypeVar, cast

from .contracts import HandlerContext, PluginDeclaration
from .domain import BindFailure, BoundCommand, StepInput, bind_command

CardT = TypeVar("CardT")

# 键是流程名与主体身份串
_CARDS: dict[tuple[str, str], object] = {}


class StepFlow(Generic[CardT]):
    """分步输入流程

    - 按流程名与主体身份串存一张卡，同一人同一流程的新卡覆盖旧卡
    - 卡只在进程内存里，不落盘、不设超时
    """

    def __init__(
        self,
        name: str,
        *,
        cancel_text: str,
        run: Callable[[HandlerContext, CardT, BoundCommand], Awaitable[bool]],
    ) -> None:
        self._name = name
        self._cancel_text = cancel_text
        self._run = run

    def _key(self, ctx: HandlerContext) -> tuple[str, str]:
        return (self._name, ctx.event.principal.dotted)

    def hold(self, ctx: HandlerContext, card: CardT) -> None:
        """存下本次流程的卡"""
        _CARDS[self._key(ctx)] = card

    def card(self, ctx: HandlerContext) -> CardT | None:
        """取本次流程的卡，没有即交 None"""
        return cast("CardT | None", _CARDS.get(self._key(ctx)))

    def discard(self, ctx: HandlerContext) -> None:
        """销掉本次流程的卡"""
        _CARDS.pop(self._key(ctx), None)

    def awaits(self, ctx: HandlerContext) -> bool:
        """判定这条消息是否轮到本流程接

        - 有本流程卡、不是命令、不是格式错误，且有文字或媒体
        """
        if self.card(ctx) is None:
            return False
        command = ctx.event.command
        if command.matched or command.format_error:
            return False
        content = ctx.event.content
        return bool(content.text or content.media)

    async def route(self, platform_raw: object, ctx: HandlerContext) -> None:
        """接本流程的下一步输入

        - 正文去掉首尾空白后是中止串即销卡并回取消文案
        - 卡交给回调，回调交回真即销卡，交回假即留卡
        """
        text = ctx.event.content.text.strip()
        if text == StepInput.STOP:
            self.discard(ctx)
            await ctx.respond(self._cancel_text)
            return
        card = self.card(ctx)
        if card is None:
            return
        if await self._run(ctx, card, BoundCommand(args=(text,) if text else ())):
            self.discard(ctx)


async def handle_command(
    ctx: HandlerContext,
    declaration: PluginDeclaration,
    cmd: str,
    flow: StepFlow[CardT],
    card: CardT,
    ask_text: str,
    usage_text: str,
    run: Callable[[HandlerContext, CardT, BoundCommand], Awaitable[bool]],
) -> None:
    """按命令声明绑定输入并推进流程

    - 零个位置参数即挂卡并提问，一个即调回调
    - 多于一个或绑不进即回用法，不动已有的卡
    - 声明里没有该命令即抛 `ValueError`
    """
    command_help = next(
        (
            command
            for section in declaration.help
            for command in section.commands
            if command.cmd == cmd
        ),
        None,
    )
    if command_help is None:
        raise ValueError(f"声明里没有命令 {cmd}")

    bound = bind_command(
        ctx.event.command.pieces,
        [(flag.name, flag.default) for flag in command_help.flags],
        bool(command_help.args),
    )
    if isinstance(bound, BindFailure) or len(bound.args) > 1:
        await ctx.respond(usage_text)
        return
    if not bound.args:
        flow.hold(ctx, card)
        await ctx.respond(ask_text)
        return
    if await run(ctx, card, bound):
        flow.discard(ctx)
    else:
        flow.hold(ctx, card)
