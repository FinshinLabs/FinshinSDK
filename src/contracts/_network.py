"""网络请求客户端基类

- 定义插件与适配器注入使用的请求形状
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from typing import Any, Literal

# 请求默认超时与宿主客户端同值，读、写与连接池三档共用
_DEFAULT_TIMEOUT = 90.0
_CONNECT_TIMEOUT = 10.0


class BaseClient(ABC):
    """网络请求客户端基类

    - 由宿主装配时注入，插件与适配器只调不实现
    - 请求方法按类方法声明，宿主实现与调用方都不得吃实例状态
    """

    @classmethod
    @abstractmethod
    async def post_json(
        cls,
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        payload: Any = None,
        timeout: float = _DEFAULT_TIMEOUT,
        connect_timeout: float = _CONNECT_TIMEOUT,
    ) -> Any:
        """发一次非流式 POST 并取回 JSON

        - 超时、连接失败、状态码与正文异常按网络异常族抛出
        """
        ...

    @classmethod
    @abstractmethod
    def stream_post(
        cls,
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        payload: Any = None,
        timeout: float = _DEFAULT_TIMEOUT,
    ) -> AsyncGenerator[str, None]:
        """发一次流式 POST 并逐行交出正文

        - 超时、连接失败与状态码异常按网络异常族抛出
        """
        ...

    @classmethod
    @abstractmethod
    async def get_content(
        cls,
        method: Literal["json", "text", "bytes"],
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        timeout: float = _DEFAULT_TIMEOUT,
        connect_timeout: float = _CONNECT_TIMEOUT,
    ) -> dict[str, Any] | str | bytes | None:
        """发一次 GET 并按种类交出正文

        - 超时、连接失败、状态码与正文异常按网络异常族抛出
        """
        ...
