"""消息库公开件

- 由宿主绑定，没绑上就调用当场抛错
"""

from .contracts import MessageStore

_UNBOUND = "消息库件还没绑上实现"

_store: MessageStore | None = None


def bind_message_store(store: MessageStore) -> None:
    """登记宿主交来的消息库，重复登记以最后一次为准"""
    global _store
    _store = store


def message_store() -> MessageStore:
    """取宿主注入的消息库"""
    if _store is None:
        raise RuntimeError(_UNBOUND)
    return _store
