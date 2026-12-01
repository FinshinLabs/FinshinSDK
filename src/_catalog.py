"""启用插件清单

- 由宿主装配时绑定，没绑上就调用当场抛错
"""

from collections.abc import Callable, Sequence

from .contracts import PluginManifestDTO

_UNBOUND = "清单件还没绑上实现"

_fetch: Callable[[], Sequence[PluginManifestDTO]] | None = None


def bind_plugin_catalog(
    fetch: Callable[[], Sequence[PluginManifestDTO]],
) -> None:
    """把宿主取清单的函数绑到调用面上，由宿主装配平台时绑定，重复绑定以最后一次为准"""
    global _fetch
    _fetch = fetch


def plugin_catalog() -> Sequence[PluginManifestDTO]:
    """取当前启用的插件清单

    - 每次调用都执行绑进来的取值函数
    - 是否现读盘由宿主实现决定
    """
    if _fetch is None:
        raise RuntimeError(_UNBOUND)
    return _fetch()
