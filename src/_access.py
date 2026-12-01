"""授权公开件

- 主人身份与授权名单的实现由宿主绑定，没绑上就调用当场抛错
"""

from collections.abc import Callable

from .contracts import GrantRepository
from .domain.ids import PrincipalKey, UserId

_UNBOUND = "授权件还没绑上实现"

_owner_of: Callable[[], str] | None = None
_grants: GrantRepository | None = None


def bind_access(owner_of: Callable[[], str], grants: GrantRepository) -> None:
    """把宿主实现绑到调用面上，由宿主装配平台时绑定，重复绑定以最后一次为准"""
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
    return await _grants.contains(user)


async def add_admin(user: UserId, granted_by: PrincipalKey) -> bool:
    """授权用户

    - 返回是否新增，已在名单里保持原值
    """
    if _grants is None:
        raise RuntimeError(_UNBOUND)
    return await _grants.grant(user, granted_by)


async def remove_admin(user: UserId) -> bool:
    """撤销授权

    - 返回撤销前名单里有没有
    """
    if _grants is None:
        raise RuntimeError(_UNBOUND)
    return await _grants.revoke(user)


async def list_admins() -> tuple[UserId, ...]:
    """列出未到期的授权"""
    if _grants is None:
        raise RuntimeError(_UNBOUND)
    return await _grants.list_active()
