"""交互数据传输对象

- 定义外发负载与入站事件
"""

from dataclasses import dataclass, field

from ..domain import ChatScope, ContentKind
from ..domain.ids import UserId
from ._content import ContentDTO, MediaEntryDTO
from ._identity import MessageRefDTO, PrincipalDTO


@dataclass(frozen=True, slots=True)
class OutboundPayloadDTO:
    """外发负载

    - 种类分派文字与媒体两种形态
    """

    kind: ContentKind
    text: str = ""  # 负载文字时为正文，媒体时为附言
    local_path: str = ""  # 仅媒体种类使用
    file_name: str = ""  # 对外展示文件名，缺省取 local_path 末段


@dataclass(frozen=True, slots=True)
class CommandDTO:
    """命令片段

    - 命中为真时命令头与片段才有效
    - 片段是命令头之后的内容，顺序原样保留
    - 哪一段是开关、哪一段是参数要按插件清单才判得出，绑定交给读清单的那一步
    - 短横开头的片段只校验形状，支持哪些开关由插件清单声明
    - 形态标记位记下以命令前缀开头但形态非法的消息
    """

    matched: bool = False
    head: str = ""
    pieces: tuple[str, ...] = ()
    format_error: bool = False


@dataclass(frozen=True, slots=True)
class InboundEventDTO:
    """入站事件"""

    ref: MessageRefDTO
    principal: PrincipalDTO
    content: ContentDTO
    scope: ChatScope
    container_name: str = ""
    display_name: str = ""  # 落消息记录的 sender_name

    command: CommandDTO = field(default_factory=CommandDTO)
    reply_ref: MessageRefDTO | None = None
    reply_text: str = ""  # 只取被引用消息的一层文字
    reply_sender_id: UserId = UserId("")  # 被引用消息发言人 id，判身份用
    reply_sender_name: str = ""  # 被引用消息发言人当时显示名
    reply_to_bot: bool = False  # 被引用消息由本 bot 发出
    reply_kind: ContentKind = ContentKind.TEXT  # 被引用消息的种类，文本即 TEXT
    reply_media: tuple[MediaEntryDTO, ...] = ()  # 被引用消息的媒体条目，按事件顺序
    is_mention_bot: bool = False  # 正文点名本机器人
