"""任务排队契约

- 定义排队项与宿主队列协议
"""

from dataclasses import dataclass
from typing import Protocol

from ..domain.ids import PrincipalKey
from ..dto import TaskDTO
from ._context import HandlerContext


@dataclass(frozen=True, slots=True)
class TaskItem:
    """排队中的一条任务"""

    principal_key: PrincipalKey
    kind: str
    ctx: HandlerContext


class TaskQueue(Protocol):
    """宿主任务队列

    - 由宿主装配时注入
    - 队列是宿主全局的：release() 停全部串的在途消费
    - 串行键取 `f"{principal_key}.{kind}"`，同一串按到达先后消费
    - 查未完成与判死只结自己插件名下的账，按 kind 首段认领
    """

    async def enqueue(self, item: TaskItem) -> None:
        """排入任务"""
        ...

    def size(self, serial_key: str) -> int:
        """该串当前排队条数"""
        ...

    async def release(self) -> None:
        """作废全部排队与在途任务"""
        ...

    async def pending_items(self, short: str) -> tuple[TaskDTO, ...]:
        """列出该插件名下的未完成任务

        - short 即插件短名，与动作名前段相同
        """
        ...

    async def fail_dead(self, short: str) -> int:
        """把该插件名下未完成与半途的任务判为失败

        - 返回本次触及条数
        """
        ...
