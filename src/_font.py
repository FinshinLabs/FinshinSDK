"""全局字体路径

- 字体是全局资源，由宿主装配时绑定，没绑上就调用当场抛错
- 别的成品路径由插件按自己的运行数据目录拼，不走宿主注入
"""

from pathlib import Path

_UNBOUND = "字体路径还没绑上实现"

_font: Path | None = None


def bind_font_file(path: Path) -> None:
    """登记宿主算好的字体路径，重复绑定以最后一次为准"""
    global _font
    _font = path


def font_file() -> Path:
    """取宿主注入的字体路径"""
    if _font is None:
        raise RuntimeError(_UNBOUND)
    return _font
