"""适配器契约

- 定义路由挂载口、交互端口与适配器基类
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from typing import Any, Protocol

from ..domain.ids import PlatformCode
from ..dto import MessageRefDTO, OutboundPayloadDTO, PrincipalDTO
from ._plugin import MessageRoute


class RouteSink(Protocol):
    """平台引擎的路由挂载口"""

    def include_router(self, router: Any) -> Any:
        """挂上一份路由"""


RouterBuilder = Callable[[Sequence[MessageRoute]], Any]


class InteractionPort(ABC):
    """交互端口

    - 统一各平台的消息收发差异
    """

    @abstractmethod
    async def send_message(
        self,
        principal: PrincipalDTO,
        content: OutboundPayloadDTO,
        *,
        reply_ref: MessageRefDTO | None = None,
    ) -> MessageRefDTO | None:
        """发送消息

        - 引用锚非空时引用该消息
        """

    @abstractmethod
    async def probe_existence(self, target: MessageRefDTO) -> bool:
        """探测消息是否仍存在"""

    @abstractmethod
    async def fetch_media(self, ref: MessageRefDTO) -> tuple[str, ...]:
        """取这条消息全部媒体的本地缓存路径

        - 顺序同入站条目的 media
        - 某张取不回在该位给空串，单张失败不抛错
        - 入站零下载，只有调用时才取
        - 路径末段是内容摘要（sha256 前 16 位十六进制），同一份字节跨消息、跨平台同名
        """


class BaseAdapter(ABC):
    """平台适配器基类

    - 一个平台一个实例，生命周期归装载侧托管
    """

    @property
    @abstractmethod
    def platform(self) -> PlatformCode:
        """平台标识"""

    @property
    @abstractmethod
    def interaction(self) -> InteractionPort:
        """交互端口"""

    @property
    @abstractmethod
    def route_sink(self) -> RouteSink:
        """插件路由的挂载口"""

    @property
    @abstractmethod
    def router_builder(self) -> RouterBuilder:
        """把路由清单编译成本平台路由"""

    @abstractmethod
    def attach_middleware(self, middleware: Any) -> None:
        """把宿主交来的中间件挂到本平台的更新链

        - 中间件实例由装载侧交来，挂载点各平台自己认
        """

    @abstractmethod
    async def start(self) -> None:
        """启动事件接收"""

    @abstractmethod
    async def stop(self) -> None:
        """停止事件接收"""

    @abstractmethod
    async def close(self) -> None:
        """释放连接资源

        - 轮询收尾必调，进程退出兜底再调一次
        """

    @abstractmethod
    def is_link_failure(self, exc: BaseException) -> bool:
        """判定异常属不属于链路故障

        - 链路故障按退避重试，其余异常直接上抛
        """
