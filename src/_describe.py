"""报错文案公开件

- 由宿主绑定，没绑上就调用当场抛错
"""

from collections.abc import Callable

_UNBOUND = "报错文案还没绑上实现"

_describe: Callable[[BaseException], str] | None = None


def bind_describe(describe: Callable[[BaseException], str]) -> None:
    """登记宿主交来的报错文案函数，重复登记以最后一次为准"""
    global _describe
    _describe = describe


def describe_error(exc: BaseException) -> str:
    """取异常那句给人看的话"""
    if _describe is None:
        raise RuntimeError(_UNBOUND)
    return _describe(exc)
