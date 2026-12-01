"""接口包异常出口

- 代发本体会认的异常类，文案表留本体侧
"""

from ._contracts import (
    BotError as BotError,
    ConfigAttrError as ConfigAttrError,
    ConfigError as ConfigError,
    ConfigPathMissingError as ConfigPathMissingError,
    ConnectivityError as ConnectivityError,
    ConnectionFailedError as ConnectionFailedError,
    DomainError as DomainError,
    HTTPBodyError as HTTPBodyError,
    HTTPStatusError as HTTPStatusError,
    MessageVanishedError as MessageVanishedError,
    NetworkError as NetworkError,
    PluginError as PluginError,
    ProbeCrashedError as ProbeCrashedError,
    ProbeTimeoutError as ProbeTimeoutError,
    RequestTimeoutError as RequestTimeoutError,
    ServerUnreachableError as ServerUnreachableError,
)
