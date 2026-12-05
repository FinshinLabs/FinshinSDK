"""适配器入口件

- 定义凭证声明与适配器装配件
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from ..domain.ids import PlatformCode
from ._adapter import BaseAdapter
from ._config import SourceConfig, SourceDeclaration


@dataclass(frozen=True, slots=True)
class CredentialField:
    """凭证里的一格

    - label 是这一格输入框的名字
    - desc 是输入框下那行提示
    - invalid 是这一格认不出时给人看的一句
    """

    key: str
    label: str
    desc: str
    invalid: str


@dataclass(frozen=True, slots=True)
class CredentialSpec:
    """本平台凭证的声明

    - section 是凭证那一组在配置里的段名，来源码由宿主在边界补
    - fields 是逐格声明，顺序即输入框顺序
    - instance_code 收「键名→值」表与宿主给的平台码，回实例身份码，认不出返回空串
    """

    section: str
    fields: tuple[CredentialField, ...]
    instance_code: Callable[[Mapping[str, str], PlatformCode], str]


@dataclass(frozen=True, slots=True)
class AdapterParts:
    """适配器入口模块交出的件

    - source 为本平台的配置来源声明
    - assemble 收本平台配置视图、平台码与媒体目录，回这个平台的运行时
    - engine_preload 只做导入，不建运行时
    - credential 交代本平台凭证的格子与身份推导
    """

    source: SourceDeclaration
    assemble: Callable[[SourceConfig, PlatformCode, Path | None], BaseAdapter]
    engine_preload: Callable[[], None]
    credential: CredentialSpec
