"""消息库契约

- 定义宿主已存消息的读取口
"""

from typing import Protocol

from ..dto import MessageRefDTO, StoredMessageDTO


class MessageStore(Protocol):
    """宿主消息库

    - 由宿主装配时注入，插件只调不实现
    """

    def fetch_message(self, ref: MessageRefDTO) -> StoredMessageDTO | None:
        """按定位取已存消息

        - 消息不在场回 None
        """
        ...
