"""任务排队契约

- 定义排队项与宿主队列协议
"""

from dataclasses import dataclass
from typing import Protocol

from ..domain.ids import PrincipalKey, SessionKey
from ..dto import TaskDTO
from ._context import HandlerContext


@dataclass(frozen=True, slots=True)
class TaskItem:
    """排队中的一条任务

    - 到达序号由队列在入队时按容器顺序补齐
    """

    container_key: SessionKey
    principal_key: PrincipalKey
    kind: str
    ctx: HandlerContext
    sequence: int = 0


class TaskQueue(Protocol):
    """宿主任务队列

    - 由宿主装配时注入
    - 队列是宿主全局的：release() 停全部容器的在途消费，fail_dead() 把整表未完成判死
    """

    async def enqueue(self, item: TaskItem) -> None:
        """排入任务"""
        ...

    def size(self, container_key: SessionKey) -> int:
        """该容器当前排队条数"""
        ...

    async def release(self) -> None:
        """作废全部排队与在途任务"""
        ...

    async def pending_items(self) -> tuple[TaskDTO, ...]:
        """列出全部未完成任务"""
        ...

    async def fail_dead(self) -> int:
        """把未完成与半途的任务判为失败

        - 返回本次触及条数
        """
        ...
