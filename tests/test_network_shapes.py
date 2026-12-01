"""网络契约与下沉异常用例

- 覆盖网络客户端协议三法的形状与默认超时
- 覆盖网络异常族与配置异常的槽位与继承
"""

import inspect

from finshin_sdk.contracts import NetworkClient
from finshin_sdk.domain.config import ConfigPath
from finshin_sdk.domain.ids import SourceCode
from finshin_sdk.exceptions import (
    BotError,
    ConfigAttrError,
    ConfigError,
    ConfigPathMissingError,
    ConnectionFailedError,
    HTTPBodyError,
    HTTPStatusError,
    NetworkError,
    RequestTimeoutError,
)


def _config_path() -> ConfigPath:
    """一只固定配置项身份"""
    return ConfigPath(SourceCode("demo"), "model", "api_key")


def test_network_client_exposes_three_requests() -> None:
    """协议三法齐备，流式法交异步生成器，另两法交协程"""
    assert inspect.iscoroutinefunction(NetworkClient.post_json)
    assert not inspect.iscoroutinefunction(NetworkClient.stream_post)
    assert inspect.iscoroutinefunction(NetworkClient.get_content)


def test_network_client_request_shapes() -> None:
    """三法参数齐备，默认超时两档一致"""
    post = inspect.signature(NetworkClient.post_json).parameters
    assert list(post) == [
        "self",
        "base_url",
        "request_path",
        "headers",
        "payload",
        "timeout",
        "connect_timeout",
    ]
    assert (post["timeout"].default, post["connect_timeout"].default) == (90.0, 10.0)

    stream = inspect.signature(NetworkClient.stream_post).parameters
    assert list(stream) == [
        "self",
        "base_url",
        "request_path",
        "headers",
        "payload",
        "timeout",
    ]
    assert stream["timeout"].default == 90.0

    content = inspect.signature(NetworkClient.get_content).parameters
    assert list(content) == [
        "self",
        "method",
        "base_url",
        "request_path",
        "headers",
        "timeout",
        "connect_timeout",
    ]
    assert content["method"].default is inspect.Parameter.empty
    assert (content["timeout"].default, content["connect_timeout"].default) == (
        90.0,
        10.0,
    )


def test_network_exception_family_hangs_under_bot_error() -> None:
    """网络异常四子类挂在网络基类下，基类挂自定义异常基类"""
    assert issubclass(NetworkError, BotError)
    for cls in (
        RequestTimeoutError,
        ConnectionFailedError,
        HTTPStatusError,
        HTTPBodyError,
    ):
        assert issubclass(cls, NetworkError)


def test_http_status_and_body_keep_their_slots() -> None:
    """状态码异常留状态码、正文与原因，正文异常留原样"""
    status = HTTPStatusError(429, "too many", cause="（次数用完）")
    assert status.status_code == 429
    assert status.msg == "too many"
    assert status.cause == "（次数用完）"
    assert HTTPStatusError(404, "missing").cause == ""

    body = HTTPBodyError("<html>")
    assert body.body == "<html>"


def test_config_exception_family_keeps_its_slots() -> None:
    """配置异常挂配置基类，路径缺失与取值不符各留自己的槽"""
    assert issubclass(ConfigError, BotError)
    path = _config_path()

    missing = ConfigPathMissingError(path, "api_key")
    assert missing.key_path is path
    assert missing.missing_key == "api_key"

    attr = ConfigAttrError(path, str, 3)
    assert attr.key_path is path
    assert attr.expected_type == "str"
    assert attr.actual_type == "int"
    assert attr.actual_value == 3
