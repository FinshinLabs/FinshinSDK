"""宿主成品路径

- 由宿主装配时绑定，没绑上就调用当场抛错
"""

from dataclasses import dataclass
from pathlib import Path

_UNBOUND = "路径件还没绑上实现"


@dataclass(frozen=True, slots=True)
class HostPaths:
    """宿主算好的成品路径"""

    help_image: Path
    help_digest: Path
    font_file: Path


_bound: HostPaths | None = None


def bind_paths(paths: HostPaths) -> None:
    """把宿主算好的成品路径绑到调用面上，由宿主装配平台时绑定，重复绑定以最后一次为准"""
    global _bound
    _bound = paths


def host_paths() -> HostPaths:
    """取宿主注入的成品路径"""
    if _bound is None:
        raise RuntimeError(_UNBOUND)
    return _bound
