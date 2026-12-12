"""随包插件专用注入件

- 只交给本体随包插件，外部插件拿不到
- 授权名单操作经此下发，不进插件公开能力
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from ._access import GrantAdmin


@dataclass(frozen=True, slots=True)
class BundledTools:
    """随包插件可用的宿主件

    - 由宿主装配时绑定，插件只读不实现
    - 目前只收授权名单仓储，给一支异步取值函数，连库后才建仓储
    """

    grants: Callable[[], Awaitable[GrantAdmin]]
