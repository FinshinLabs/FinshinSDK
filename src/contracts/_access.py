"""授权名单仓储协议

- 定义宿主写入与查询命令授权名单的形状
"""

from typing import Protocol

from ..domain.ids import PrincipalKey, UserId


class GrantAdmin(Protocol):
    """授权名单写操作

    - 只归随包 grant 插件经宿主注入取用，外部插件拿不到
    - 键为用户在本平台的 id
    """

    async def grant(
        self,
        user: UserId,
        granted_by: PrincipalKey,
        expires_at: float | None = None,
    ) -> bool:
        """授予权限

        - 返回是否新增
        - 到期时间留空即永久
        """
        ...

    async def revoke(self, user: UserId) -> bool:
        """撤销权限

        - 返回是否存在
        """
        ...

    async def list_active(self) -> tuple[UserId, ...]:
        """列出未到期的授权

        - 按授权先后升序
        """
        ...


class GrantRepository(GrantAdmin, Protocol):
    """命令授权仓储

    - 由宿主装配时注入，插件只调不实现
    - 在写操作之外多一条名单查询
    - 键为用户在本平台的 id
    """

    async def contains(self, user: UserId) -> bool:
        """判断用户是否持有未过期授权"""
        ...
