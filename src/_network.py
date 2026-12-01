"""网络请求客户端公开件

- 由宿主绑定，没绑上就调用当场抛错
"""

from .contracts import NetworkClient

_UNBOUND = "网络件还没绑上实现"

_client: NetworkClient | None = None


def bind_network(client: NetworkClient) -> None:
    """登记宿主交来的网络客户端，重复登记以最后一次为准"""
    global _client
    _client = client


def network_client() -> NetworkClient:
    """取宿主注入的网络客户端"""
    if _client is None:
        raise RuntimeError(_UNBOUND)
    return _client
