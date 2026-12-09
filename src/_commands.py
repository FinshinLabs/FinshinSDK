"""命令匹配与权限守卫

- 按归一事件的命令头匹配路由
- 主人档认实例身份，管理员档认授权名单
- 装饰器按档位拦住无权限的命令
"""

from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, cast

from ._access import is_admin, owner_id
from ._command_text import NO_PERMISSION
from ._log import LogLevel, log
from .contracts import HandlerContext
from .domain import CommandFlag, CommandRole, PluginMark
from .dto import CommandDTO, PrincipalDTO

_P = ParamSpec("_P")


def _has_help_flag(command: CommandDTO) -> bool:
    """判定命令带 -h"""
    return CommandFlag.HELP in command.pieces


class CommandMatch:
    """命令头匹配

    - 只比命令头
    - 带 -h 一律不命中
    """

    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def command_name(self) -> str:
        """宿主按命令名记号读这一条的命令头"""
        return self._name

    async def __call__(self, ctx: HandlerContext) -> bool:
        """判定命令是否命中"""
        command = ctx.event.command
        if not command.matched or command.head != self._name:
            return False
        return not _has_help_flag(command)


async def role_of(principal: PrincipalDTO) -> CommandRole:
    """判定用户权限档

    - 命中实例主人即主人档
    - 命中授权名单算管理员，其余为用户
    """
    if owner_id() == principal.user:
        return CommandRole.OWNER
    if await is_admin(principal.user):
        return CommandRole.ADMIN
    return CommandRole.MEMBER


def require_role(
    limit: CommandRole,
) -> Callable[[Callable[_P, Awaitable[None]]], Callable[_P, Awaitable[None]]]:
    """权限守卫装饰器

    - 档位低于要求的直接答接口包统一文案，不进处理函数
    - 档位记在守卫函数上
    """

    def decorator(
        func: Callable[_P, Awaitable[None]],
    ) -> Callable[_P, Awaitable[None]]:
        @wraps(func)
        async def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> None:
            ctx = cast(HandlerContext, kwargs["ctx"])
            if await role_of(ctx.event.principal) > limit:
                log(
                    "Plg.Access",
                    LogLevel.INFO,
                    f"{ctx.event.principal.dotted} 无权执行命令",
                )
                await ctx.respond(NO_PERMISSION)
                return
            await func(*args, **kwargs)

        setattr(wrapper, PluginMark.COMMAND_ROLE, limit)
        return wrapper

    return decorator
