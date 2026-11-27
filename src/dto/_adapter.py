"""适配器数据传输对象

- 定义外部适配器自描述清单
- 字段与声明文件的段键对应
"""

from dataclasses import dataclass

from ..domain.ids import PlatformCode


@dataclass(frozen=True, slots=True)
class AdapterManifestDTO:
    """外部适配器自描述清单

    - 入口模块名取自声明里的入口点
    - sdk_requires 是声明要求的接口包版本区间，没写即不设限
    - 装进环境的适配器带不出这一项，那一路读到的是不设限
    """

    platform: PlatformCode
    deps: tuple[str, ...]
    sdk_requires: str
    entry: str
