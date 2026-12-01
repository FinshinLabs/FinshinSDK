"""异常契约

- 定义所有自定义异常的基类与致命等级
- 定义插件运行期异常基类
- 定义连接性异常与探测超时
- 定义网络请求异常族
- 定义领域异常基类与消息消失错
- 定义配置取值与路径缺失异常
"""

from typing import Any, ClassVar

from ..domain.config import ConfigPath
from ..dto import MessageRefDTO


class BotError(Exception):
    """自定义异常基类

    - fatal 定致命等级，兜底那侧按它决定弹窗还是回落向导
    """

    fatal: ClassVar[bool] = False


class PluginError(BotError):
    """插件运行期异常基类"""


class ConnectivityError(BotError):
    """连接性异常基类"""


class ServerUnreachableError(ConnectivityError):
    """走通代理仍连不上平台服务器"""


class ProbeTimeoutError(ConnectivityError):
    """这一轮探测没在预算内回来"""


class ProbeCrashedError(ConnectivityError):
    """探测自己抛了表外的错"""


class NetworkError(BotError):
    """网络请求异常基类"""


class RequestTimeoutError(NetworkError):
    """请求超时异常"""


class ConnectionFailedError(NetworkError):
    """连接失败异常"""


class HTTPStatusError(NetworkError):
    """HTTP 状态码异常

    - cause 由抛出方给出，空串即没有归类出原因
    """

    def __init__(self, status_code: int, msg: str, *, cause: str = "") -> None:
        self.status_code = status_code
        self.msg = msg
        self.cause = cause
        super().__init__()


class HTTPBodyError(NetworkError):
    """响应正文不是 JSON

    - body 留原样，由调用方决定怎么展示
    """

    def __init__(self, body: str) -> None:
        self.body = body
        super().__init__()


class DomainError(BotError):
    """领域异常基类"""


class MessageVanishedError(DomainError):
    """消息不存在

    - 被撤回或删除
    """

    def __init__(self, ref: MessageRefDTO) -> None:
        self.platform = ref.platform
        self.message_id = ref.message_id
        super().__init__()


class ConfigError(BotError):
    """配置异常基类"""


class ConfigPathMissingError(ConfigError):
    """指定键的配置路径缺失异常"""

    def __init__(self, key_path: ConfigPath, missing_key: str) -> None:
        self.key_path = key_path
        self.missing_key = missing_key
        super().__init__()


class ConfigAttrError(ConfigError):
    """配置取值异常

    - 取值类型与期望类型不符
    """

    def __init__(
        self, key_path: ConfigPath, expected_type: type, actual_value: Any = None
    ) -> None:
        self.key_path = key_path
        self.expected_type = expected_type.__name__
        self.actual_type = type(actual_value).__name__
        self.actual_value = actual_value
        super().__init__()
