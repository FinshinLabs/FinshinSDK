"""随包插件专用注入件

- 只交给本体随包插件，外部插件拿不到
- 授权名单操作经此下发，不进插件公开能力
"""

from dataclasses import dataclass

from ._access import GrantAdmin


@dataclass(frozen=True, slots=True)
class BundledTools:
    """随包插件可用的宿主件

    - 由宿主装配时绑定，插件只读不实现
    - 目前只收授权名单仓储（增删与列举）
    """

    grants: GrantAdmin
