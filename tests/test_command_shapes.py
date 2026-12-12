"""命令匹配、权限守卫与分步输入用例

- 覆盖分步流程的存卡、接续与取消
- 覆盖按命令声明绑定输入的分步入口
- 覆盖命令头匹配与三档权限判定
- 覆盖权限守卫拦人与插件声明注入
"""

import asyncio
from collections.abc import Awaitable

import pytest

from finshin_sdk import (
    CommandMatch,
    StepFlow,
    bind_access,
    bind_logger,
    handle_command,
    require_role,
    role_of,
)
from finshin_sdk.contracts import (
    BasePlugin,
    CommandHelp,
    FlagHelp,
    HandlerContext,
    InteractionPort,
    PluginContract,
    PluginDeclaration,
    SectionHelp,
    SourceDeclaration,
)
from finshin_sdk.domain import (
    BoundCommand,
    ChatScope,
    CommandFlag,
    CommandRole,
    ContentKind,
    PluginMark,
    StepInput,
)
from finshin_sdk.domain.ids import (
    ContainerCode,
    MessageId,
    PlatformCode,
    PrincipalKey,
    UserId,
)
from finshin_sdk.dto import (
    CommandDTO,
    ContentDTO,
    InboundEventDTO,
    MediaEntryDTO,
    MessageRefDTO,
    OutboundPayloadDTO,
    PrincipalDTO,
)


class _Port(InteractionPort):
    """记录外发文字的交互端口"""

    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_message(
        self,
        principal: PrincipalDTO,
        content: OutboundPayloadDTO,
        *,
        reply_ref: MessageRefDTO | None = None,
    ) -> MessageRefDTO | None:
        self.sent.append(content.text)
        return None

    async def probe_existence(self, target: MessageRefDTO) -> bool:
        return True

    async def fetch_media(self, ref: MessageRefDTO) -> tuple[str, ...]:
        return ()


class _FakeGrants:
    """内存授权名单"""

    def __init__(self, members: tuple[str, ...] = ()) -> None:
        self.members = set(members)

    async def grant(
        self,
        user: UserId,
        granted_by: PrincipalKey,
        expires_at: float | None = None,
    ) -> bool:
        if user in self.members:
            return False
        self.members.add(user)
        return True

    async def revoke(self, user: UserId) -> bool:
        if user not in self.members:
            return False
        self.members.discard(user)
        return True

    async def list_active(self) -> tuple[UserId, ...]:
        return tuple(UserId(key) for key in self.members)

    async def contains(self, user: UserId) -> bool:
        return user in self.members


async def _repo_of(repo: _FakeGrants) -> _FakeGrants:
    """授权仓储的异步取值替身"""
    return repo


def _event(
    *,
    user: str = "456",
    text: str = "",
    media: tuple[MediaEntryDTO, ...] = (),
    command: CommandDTO | None = None,
    scope: ChatScope = ChatScope.PRIVATE,
) -> InboundEventDTO:
    """一只固定入站事件"""
    return InboundEventDTO(
        ref=MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("1")),
        principal=PrincipalDTO(
            PlatformCode("demo"), ContainerCode("g100"), UserId(user)
        ),
        content=ContentDTO(text=text, media=media),
        scope=scope,
        command=CommandDTO() if command is None else command,
    )


def _context(event: InboundEventDTO) -> tuple[HandlerContext, _Port]:
    """给事件配一只记录端口"""
    port = _Port()
    return HandlerContext(event, port), port


async def _keep(ctx: HandlerContext, card: str, bound: BoundCommand) -> bool:
    """回调留卡"""
    return False


async def _take(ctx: HandlerContext, card: str, bound: BoundCommand) -> bool:
    """回调销卡"""
    return True


async def _drive(awaitable: Awaitable[None]) -> None:
    """把守卫交回的等待对象跑完"""
    await awaitable


def _declaration() -> PluginDeclaration:
    """一份带开关声明的命令表"""
    return PluginDeclaration(
        title="示例",
        summary="说明",
        help=(
            SectionHelp(
                section="示例",
                commands=(
                    CommandHelp(
                        "take",
                        "取值",
                        (FlagHelp("-n", "次数", 2),),
                        args="目标",
                    ),
                ),
            ),
        ),
    )


def test_step_flow_keeps_cards_per_person() -> None:
    """同一流程按主体身份串分开存卡"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    first, _ = _context(_event(user="456", text="下一步"))
    second, _ = _context(_event(user="789", text="下一步"))
    flow.hold(first, "卡1")
    assert flow.card(first) == "卡1"
    assert flow.card(second) is None
    assert flow.awaits(first) is True
    assert flow.awaits(second) is False


def test_step_flow_instances_keep_separate_cards() -> None:
    """两只流程实例的卡互不相通"""
    one = StepFlow(cancel_text="已取消", run=_keep)
    two = StepFlow(cancel_text="已取消", run=_keep)
    ctx, _ = _context(_event(user="456", text="下一步"))
    one.hold(ctx, "卡1")
    assert one.card(ctx) == "卡1"
    assert two.card(ctx) is None


def test_step_flow_new_card_overwrites_old() -> None:
    """同一人同一流程的新卡覆盖旧卡"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    ctx, _ = _context(_event(user="456"))
    flow.hold(ctx, "旧卡")
    flow.hold(ctx, "新卡")
    assert flow.card(ctx) == "新卡"


def test_step_flow_awaits_skips_commands_and_format_errors() -> None:
    """命令与格式错误的消息不进分步"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    ctx, _ = _context(_event(user="456", text="下一步"))
    flow.hold(ctx, "卡")
    command_ctx, _ = _context(
        _event(
            user="456",
            text="下一步",
            command=CommandDTO(matched=True, head="grant"),
        )
    )
    error_ctx, _ = _context(
        _event(user="456", text="下一步", command=CommandDTO(format_error=True))
    )
    assert flow.awaits(ctx) is True
    assert flow.awaits(command_ctx) is False
    assert flow.awaits(error_ctx) is False


def test_step_flow_awaits_allows_media_only() -> None:
    """只有媒体的消息照常进分步"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    ctx, _ = _context(
        _event(user="456", media=(MediaEntryDTO(kind=ContentKind.PHOTO),))
    )
    flow.hold(ctx, "卡")
    assert flow.awaits(ctx) is True


def test_step_flow_stop_cancels_and_discards() -> None:
    """中止串回取消文案并销卡"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    ctx, port = _context(_event(user="456", text=f" {StepInput.STOP} "))
    flow.hold(ctx, "卡")
    asyncio.run(flow.route(None, ctx))
    assert port.sent == ["已取消"]
    assert flow.card(ctx) is None


def test_step_flow_route_keeps_card_when_run_returns_false() -> None:
    """回调交回假即留卡，无卡被调用时直接返回"""
    flow = StepFlow(cancel_text="已取消", run=_keep)
    empty, empty_port = _context(_event(user="456", text="下一步"))
    asyncio.run(flow.route(None, empty))
    assert empty_port.sent == []
    ctx, _ = _context(_event(user="456", text="下一步"))
    flow.hold(ctx, "卡")
    asyncio.run(flow.route(None, ctx))
    assert flow.card(ctx) == "卡"


def test_step_flow_route_discards_card_when_run_returns_true() -> None:
    """回调交回真即销卡"""
    flow = StepFlow(cancel_text="已取消", run=_take)
    ctx, _ = _context(_event(user="456", text="下一步"))
    flow.hold(ctx, "卡")
    asyncio.run(flow.route(None, ctx))
    assert flow.card(ctx) is None


def test_step_flow_route_hands_original_context_and_text() -> None:
    """回调拿到原上下文与按正文绑出的命令"""
    seen: list[tuple[HandlerContext, str, BoundCommand]] = []

    async def capture(ctx: HandlerContext, card: str, bound: BoundCommand) -> bool:
        seen.append((ctx, card, bound))
        return False

    flow = StepFlow(cancel_text="已取消", run=capture)
    media = (MediaEntryDTO(kind=ContentKind.PHOTO),)
    ctx, _ = _context(_event(user="456", text=" 目标 ", media=media))
    flow.hold(ctx, "卡")
    asyncio.run(flow.route(None, ctx))
    assert seen == [(ctx, "卡", BoundCommand(args=("目标",)))]
    assert seen[0][0].event.content.media == media


def test_handle_command_zero_args_holds_and_asks() -> None:
    """零个位置参数挂卡并提问"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_take)
    ctx, port = _context(
        _event(command=CommandDTO(matched=True, head="take", pieces=()))
    )
    asyncio.run(
        handle_command(
            ctx, _declaration(), "take", flow, "卡", "请发目标", "用法错误", _take
        )
    )
    assert flow.card(ctx) == "卡"
    assert port.sent == ["请发目标"]


def test_handle_command_one_arg_binds_defaults_and_keeps_card() -> None:
    """一个参数调回调，开关取声明默认值，交回假即留卡"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_keep)
    seen: list[BoundCommand] = []

    async def record(ctx: HandlerContext, card: str, bound: BoundCommand) -> bool:
        seen.append(bound)
        return False

    ctx, port = _context(
        _event(command=CommandDTO(matched=True, head="take", pieces=("目标",)))
    )
    asyncio.run(
        handle_command(
            ctx, _declaration(), "take", flow, "卡", "请发目标", "用法错误", record
        )
    )
    assert seen == [BoundCommand(flags=(("-n", 2),), args=("目标",))]
    assert flow.card(ctx) == "卡"
    assert port.sent == []


def test_handle_command_binds_typed_flag_and_discards_card() -> None:
    """带值开关绑出整数，回调交回真即销卡"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_take)
    seen: list[BoundCommand] = []

    async def record(ctx: HandlerContext, card: str, bound: BoundCommand) -> bool:
        seen.append(bound)
        return True

    ctx, _ = _context(
        _event(
            command=CommandDTO(matched=True, head="take", pieces=("目标", "-n", "3")),
        )
    )
    asyncio.run(
        handle_command(
            ctx, _declaration(), "take", flow, "卡", "请发目标", "用法错误", record
        )
    )
    assert seen == [BoundCommand(flags=(("-n", 3),), args=("目标",))]
    assert flow.card(ctx) is None


def test_handle_command_many_args_replies_usage() -> None:
    """位置参数多于一个只回用法，不动卡"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_take)
    ctx, port = _context(
        _event(command=CommandDTO(matched=True, head="take", pieces=("甲", "乙")))
    )
    asyncio.run(
        handle_command(
            ctx, _declaration(), "take", flow, "卡", "请发目标", "用法错误", _take
        )
    )
    assert port.sent == ["用法错误"]
    assert flow.card(ctx) is None


def test_handle_command_bind_failures_reply_usage_and_keep_card() -> None:
    """绑不进即回用法，已有的卡原样留着"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_take)
    first, port = _context(_event(user="456"))
    flow.hold(first, "旧卡")
    for pieces in (("-x", "目标"), ("-n",), ("-n", "abc", "目标")):
        ctx = HandlerContext(
            _event(
                user="456",
                command=CommandDTO(matched=True, head="take", pieces=pieces),
            ),
            port,
        )
        asyncio.run(
            handle_command(
                ctx, _declaration(), "take", flow, "卡", "请发目标", "用法错误", _take
            )
        )
        assert flow.card(ctx) == "旧卡"
    assert port.sent == ["用法错误", "用法错误", "用法错误"]


def test_handle_command_missing_command_raises() -> None:
    """声明里没有的命令按编程错误抛出"""
    flow: StepFlow[str] = StepFlow(cancel_text="已取消", run=_take)
    ctx, _ = _context(_event())
    with pytest.raises(ValueError, match="声明里没有命令 missing"):
        asyncio.run(
            handle_command(
                ctx,
                _declaration(),
                "missing",
                flow,
                "卡",
                "请发目标",
                "用法错误",
                _take,
            )
        )


def test_command_match_reads_head_and_skips_help() -> None:
    """命令头命中即真，带 -h 一律不命中"""
    match = CommandMatch("say")
    assert match.command_name == "say"
    assert getattr(match, PluginMark.COMMAND_NAME) == "say"
    ctx, _ = _context(_event(command=CommandDTO(matched=True, head="say", pieces=())))
    help_ctx, _ = _context(
        _event(command=CommandDTO(matched=True, head="say", pieces=(CommandFlag.HELP,)))
    )
    assert asyncio.run(match(ctx)) is True
    assert asyncio.run(match(help_ctx)) is False


def test_command_match_ignores_unmatched() -> None:
    """没命中的命令一律不算"""
    match = CommandMatch("say")
    ctx, _ = _context(_event(command=CommandDTO(matched=False, head="say", pieces=())))
    assert asyncio.run(match(ctx)) is False


def test_role_of_reads_three_levels() -> None:
    """主人、管理员与成员三档分明"""
    bind_access(lambda: "456", lambda: _repo_of(_FakeGrants(("789",))))
    owner = PrincipalDTO(PlatformCode("demo"), ContainerCode("g100"), UserId("456"))
    admin = PrincipalDTO(PlatformCode("demo"), ContainerCode("g100"), UserId("789"))
    member = PrincipalDTO(PlatformCode("demo"), ContainerCode("g100"), UserId("999"))
    assert asyncio.run(role_of(owner)) is CommandRole.OWNER
    assert asyncio.run(role_of(admin)) is CommandRole.ADMIN
    assert asyncio.run(role_of(member)) is CommandRole.MEMBER


def test_require_role_blocks_member_with_denied_text() -> None:
    """档位不够回统一文案，不进处理函数"""
    bind_access(lambda: "456", lambda: _repo_of(_FakeGrants()))
    bind_logger(lambda *_: None)
    called: list[HandlerContext] = []

    async def handler(platform_raw: object, ctx: HandlerContext) -> None:
        called.append(ctx)

    guarded = require_role(CommandRole.OWNER)(handler)
    ctx, port = _context(_event(user="999"))
    asyncio.run(_drive(guarded(None, ctx=ctx)))
    assert called == []
    assert port.sent == ["没有权限使用该命令"]


def test_require_role_passes_owner_and_marks_role() -> None:
    """够档放行，处理函数挂上权限档记号"""
    bind_access(lambda: "456", lambda: _repo_of(_FakeGrants()))
    called: list[HandlerContext] = []

    async def handler(platform_raw: object, ctx: HandlerContext) -> None:
        called.append(ctx)

    guarded = require_role(CommandRole.OWNER)(handler)
    ctx, port = _context(_event(user="456"))
    asyncio.run(_drive(guarded(None, ctx=ctx)))
    assert called == [ctx]
    assert port.sent == []
    assert getattr(guarded, PluginMark.COMMAND_ROLE) == CommandRole.OWNER


class _MinimalPlugin(BasePlugin):
    """交空契约的最小入口"""

    def contract(self) -> PluginContract:
        return PluginContract(source=SourceDeclaration(title="", sections=()))


def test_base_plugin_accepts_injected_declaration() -> None:
    """插件实例可读宿主注入的声明"""
    plugin = _MinimalPlugin()
    declaration = _declaration()
    plugin.declaration = declaration
    assert plugin.declaration is declaration
