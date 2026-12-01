"""任务队列公开件

- 由宿主绑定，没绑上就调用当场抛错
"""

from .contracts import TaskQueue

_UNBOUND = "任务队列件还没绑上实现"

_queue: TaskQueue | None = None


def bind_task_queue(queue: TaskQueue) -> None:
    """登记宿主交来的任务队列，重复登记以最后一次为准"""
    global _queue
    _queue = queue


def task_queue() -> TaskQueue:
    """取宿主注入的任务队列"""
    if _queue is None:
        raise RuntimeError(_UNBOUND)
    return _queue
