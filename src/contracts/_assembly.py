"""适配器入口件

- 定义凭证声明与适配器装配件
"""

from collections.abc import Callable
from dataclasses import dataclass

from ..domain.config import ConfigRef
from ..domain.ids import PlatformCode
from ._adapter import BaseAdapter
from ._config import SourceDeclaration


@dataclass(frozen=True, slots=True)
class CredentialSpec:
    """本平台凭证的声明

    - label 是凭证输入框的名字
    - desc 是输入框下那行提示
    - invalid 是认不出凭证时给人看的一句
    - item 是凭证那一项在配置里的段名与键名，来源码由宿主在边界补
    - instance_code 收凭证串与宿主给的平台码，回实例身份码，认不出返回空串
    """

    label: str
    desc: str
    invalid: str
    item: ConfigRef
    instance_code: Callable[[str, PlatformCode], str]


@dataclass(frozen=True, slots=True)
class AdapterParts:
    """适配器入口模块交出的件

    - source 为本平台的配置来源声明
    - assemble 收 token、代理与宿主给的平台码，回这个平台的运行时
    - engine_preload 只做导入，不建运行时
    - credential 交代本平台凭证的名字与身份推导
    """

    source: SourceDeclaration
    assemble: Callable[[str, str | None, PlatformCode], BaseAdapter]
    engine_preload: Callable[[], None]
    credential: CredentialSpec
