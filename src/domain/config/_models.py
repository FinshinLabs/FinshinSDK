"""配置值对象

- 定义配置值类型别名
- 定义配置项身份与探测覆盖项
"""

from dataclasses import dataclass
from typing import NewType

from ..ids import SourceCode

ConfigValue = str | float | list[str] | None

ConfigPathKey = NewType("ConfigPathKey", str)


@dataclass(frozen=True, slots=True)
class ConfigPath:
    """一个配置项的完整身份

    - 来源码、段名与键名都是交出者写的原串
    """

    source: SourceCode
    section: str
    key: str

    @property
    def dotted(self) -> ConfigPathKey:
        """交配置项身份串"""
        return ConfigPathKey(f"{self.source}.{self.section}.{self.key}")


@dataclass(frozen=True, slots=True)
class ConfigRef:
    """探测覆盖的一个配置项"""

    section: str
    key: str
