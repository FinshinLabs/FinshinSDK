"""已存消息数据传输对象

- 定义宿主消息库里一条消息的读取快照
"""

from dataclasses import dataclass

from ..domain import ContentKind
from ..domain.ids import UserId
from ._content import MediaEntryDTO
from ._identity import MessageRefDTO


@dataclass(frozen=True, slots=True)
class StoredMessageDTO:
    """已存消息

    - 媒体条目按事件顺序，位置即同消息内第几张
    - 被引五项只在有被引消息时有值
    """

    ref: MessageRefDTO
    sender_id: UserId = UserId("")
    sender_name: str = ""
    created_at: float = 0.0
    text: str = ""
    media: tuple[MediaEntryDTO, ...] = ()
    reply_sender_id: UserId = UserId("")
    reply_sender_name: str = ""
    reply_text: str = ""
    reply_kind: ContentKind = ContentKind.TEXT
    reply_to_bot: bool = False
