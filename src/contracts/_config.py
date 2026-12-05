"""定义字段、段、来源声明、按项读取协议与探测件"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TypeVar

from ..domain.config import ConfigRef, ConfigValue
from ..domain.ids import SourceCode
from ._plan import ConnectionPlan, ProbeContext

_T = TypeVar("_T")

# 宿主解析出的生效代理项，凭证段与本项由宿主视图特判，不在来源段表里
EFFECTIVE_PROXY_ITEM = ConfigRef("runtime", "effective_proxy")


def covers_hit(
    covers: tuple[ConfigRef, ...], changed: frozenset[ConfigRef] | set[ConfigRef]
) -> bool:
    """覆盖项与改动项有交集即命中"""
    return bool(set(covers) & changed)


@dataclass(frozen=True, slots=True)
class FieldCondition:
    """一个字段的显隐条件

    - key 是同段内另一个字段的键名
    - values 命中其中任一值即可见
    """

    key: str
    values: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """单个配置项的结构定义

    - 选项元组非空即枚举字段，取值为合法值元组
    - option_labels 与 options 逐位配对，长度必须相等
    - 上下界为闭区间，仅 float 字段生效
    - 显隐条件全部命中才显示，空元组即恒显
    - tags 由交出者自定，宿主不解读
    - template 非空即文件型配置项，值是插件包内模板文件名
    """

    section: str
    key: str
    value_type: type
    default: ConfigValue
    label: str
    desc: str
    required: bool = False
    options: tuple[str, ...] = ()
    option_labels: tuple[str, ...] = ()
    bounds: tuple[float, float] | None = None
    visible_when: tuple[FieldCondition, ...] = ()
    tags: tuple[str, ...] = ()
    template: str = ""


@dataclass(frozen=True, slots=True)
class SectionSpec:
    """一个配置段的结构定义

    - 字段元组顺序即面板该页字段顺序
    """

    section: str
    title: str
    fields: tuple[FieldSpec, ...]


class SourceConfig(Protocol):
    """按项读取来源配置与文件正文

    - 段名与键名从 ConfigRef 取
    - 缺键取字段默认值，空值报错
    - expected 是期望类型，实现方按它校验并转换
    - 正文方法只对文件型项有效
    - 来源身份码、主人 id 与运行数据目录由宿主随视图交出
    """

    @property
    def source(self) -> SourceCode:
        """本视图所属的来源身份码"""
        ...

    @property
    def owner_id(self) -> str:
        """本实例当前的主人 id"""
        ...

    @property
    def data_dir(self) -> Path:
        """本来源的运行数据目录"""
        ...

    def get(self, item: ConfigRef, expected: type[_T]) -> _T:
        """按配置项身份读取一个值"""
        ...

    def read_text(self, item: ConfigRef) -> str:
        """读当前正文，读不到回空串"""
        ...

    def read_applied(self, item: ConfigRef) -> str | None:
        """读上次生效正文，空文件回空串，缺失或读不懂时回 None"""
        ...

    def template_text(self, item: ConfigRef) -> str:
        """读插件包内模板，无模板回空串"""
        ...

    def write_text(self, item: ConfigRef, text: str) -> bool:
        """正文与生效存档成对写入，都写成才回真"""
        ...


@dataclass(frozen=True, slots=True)
class ProbeSpec:
    """来源交出的一轮探测计划

    - run 收 ProbeContext 造出 ConnectionPlan，不直接打网络
    - covers 是本轮计划覆盖的配置项
    """

    run: Callable[[ProbeContext], ConnectionPlan]
    covers: tuple[ConfigRef, ...]


@dataclass(frozen=True, slots=True)
class SourceDeclaration:
    """一份配置来源声明

    - 标题定面板左列那一行，段组顺序即该来源的页签顺序
    - 来源归属哪一类、身份码是什么由本体定，声明本身不写
    - 探针从 ProbeContext.source 取这个身份码
    - probes 空元组即不探测，多条按声明顺序保存
    - 宿主只跑 covers 命中的计划
    """

    title: str
    sections: tuple[SectionSpec, ...]
    probes: tuple[ProbeSpec, ...] = ()

    def __post_init__(self) -> None:
        declared = {
            ConfigRef(field.section, field.key)
            for section in self.sections
            for field in section.fields
        }
        for probe in self.probes:
            if any(item not in declared for item in probe.covers):
                raise ValueError("探针 covers 必须逐项出现在来源声明的字段里")
