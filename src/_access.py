"""授权件

- 主人身份与授权名单判定的实现由宿主绑定，没绑上就调用当场抛错
- 门面只代发判定与绑定，授权写操作经随包注入件下发，不进插件公开能力
"""

from collections.abc import Awaitable, Callable

from .contracts import GrantRepository
from .domain.ids import UserId

_UNBOUND = "授权件还没绑上实现"

_owner_of: Callable[[], str] | None = None
_grants: Callable[[], Awaitable[GrantRepository]] | None = None


def bind_access(
    owner_of: Callable[[], str], grants: Callable[[], Awaitable[GrantRepository]]
) -> None:
    """把宿主实现绑到调用面上，由宿主装配平台时绑定，重复绑定以最后一次为准

    - 授权件收异步取值函数，连库后才建仓储
    """
    global _owner_of, _grants
    _owner_of = owner_of
    _grants = grants


def owner_id() -> str:
    """取实例主人 id"""
    if _owner_of is None:
        raise RuntimeError(_UNBOUND)
    return _owner_of()


async def is_admin(user: UserId) -> bool:
    """判定用户是否在管理员名单里"""
    if _grants is None:
        raise RuntimeError(_UNBOUND)
    return await (await _grants()).contains(user)
