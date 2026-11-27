"""处理上下文"""

from dataclasses import dataclass

from ..domain import ChatScope, ContentKind
from ..dto import InboundEventDTO, MessageRefDTO, OutboundPayloadDTO
from ._adapter import InteractionPort


@dataclass(frozen=True, slots=True)
class HandlerContext:
    """处理上下文

    - handler 经此取入站事件与外发端口
    """

    event: InboundEventDTO
    interaction: InteractionPort

    async def send(
        self, content: str | OutboundPayloadDTO, *, quote: bool = False
    ) -> MessageRefDTO | None:
        """外发消息

        - quote 为真时引用当前事件，其余直接发
        """
        return await self.interaction.send_message(
            self.event.principal,
            _to_payload(content),
            reply_ref=self.event.ref if quote else None,
        )

    async def respond(self, content: str | OutboundPayloadDTO) -> MessageRefDTO | None:
        """按场合回话

        - 群里引用当前事件，其余直接发
        """
        quote = self.event.scope == ChatScope.GROUP
        return await self.send(content, quote=quote)


def _to_payload(content: str | OutboundPayloadDTO) -> OutboundPayloadDTO:
    """文字归一为外发负载"""
    if isinstance(content, OutboundPayloadDTO):
        return content
    return OutboundPayloadDTO(kind=ContentKind.TEXT, text=content)
