"""插件契约

- 定义插件入口、路由、动作、循环与时机订阅
- 定义插件声明与帮助形状
"""

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import Any

from ..domain import CommandRole, FlagValue, PluginPriority
from ..domain.config import ConfigRef
from ._bundled import BundledTools
from ._capability import CapabilityCall
from ._config import SourceConfig, SourceDeclaration
from ._tool import ToolSpec

BackgroundLoop = Callable[[], Coroutine[Any, Any, None]]
RouteMatcher = Callable[..., Awaitable[bool]]


class Moment(StrEnum):
    """宿主召唤插件的时机

    - 启动：轮询开跑前在服务线程的事件循环上召
    - 停机：引擎退出点在停常驻循环与关平台连接前召
    - 配置已应用即召。插件来源保存后当场召，适配器来源重启后召
    """

    ENGINE_STARTING = auto()
    ENGINE_STOPPING = auto()
    CONFIG_APPLIED = auto()


@dataclass(frozen=True, slots=True)
class MomentEvent:
    """一次时机召唤"""

    moment: Moment
    capability: CapabilityCall


MomentRun = Callable[[MomentEvent], Awaitable[None]]
ActionRun = Callable[..., Awaitable[None]]


@dataclass(frozen=True, slots=True)
class QueuedAction:
    """一条动作声明

    - 同一动作名只认最先交出来的那个
    """

    kind: str
    run: ActionRun


_PluginHandler = ActionRun


@dataclass(frozen=True, slots=True)
class MessageRoute:
    """一条路由声明

    - 谓词判真才进处理函数
    """

    predicate: RouteMatcher
    handler: _PluginHandler


@dataclass(frozen=True, slots=True)
class EventSubscription:
    """一条时机订阅

    - 启动与停机时机交空元组、不看 covers
    - 应用时机只接收 covers 命中的变化
    - 同一时机交多条即按交出的顺序跑
    """

    moment: Moment
    covers: tuple[ConfigRef, ...]
    run: MomentRun

    def __post_init__(self) -> None:
        if not all(isinstance(item, ConfigRef) for item in self.covers):
            raise ValueError("订阅 covers 必须逐项为 ConfigRef")
        if self.moment == Moment.ENGINE_STARTING and self.covers:
            raise ValueError("启动时机订阅的 covers 必须为空元组")
        if self.moment == Moment.ENGINE_STOPPING and self.covers:
            raise ValueError("停机时机订阅的 covers 必须为空元组")
        if self.moment == Moment.CONFIG_APPLIED and not self.covers:
            raise ValueError("应用时机订阅的 covers 必须为非空元组")


@dataclass(frozen=True, slots=True)
class PluginContract:
    """插件交出的一份契约"""

    source: SourceDeclaration
    routes: tuple[MessageRoute, ...] = ()
    loops: tuple[BackgroundLoop, ...] = ()
    actions: tuple[QueuedAction, ...] = ()
    subscriptions: tuple[EventSubscription, ...] = ()

    def __post_init__(self) -> None:
        declared = {
            ConfigRef(field.section, field.key)
            for section in self.source.sections
            for field in section.fields
        }
        for subscription in self.subscriptions:
            if any(item not in declared for item in subscription.covers):
                raise ValueError("订阅 covers 必须逐项出现在来源声明的字段里")


_BUNDLED_UNBOUND = "随包注入件还没绑上，外部插件拿不到"


class BasePlugin(ABC):
    """插件入口基类

    - declaration 由宿主实例化后注入
    - 入口必须自己交 contract()
    - 随包注入件只对本体随包插件在装配前绑定
    """

    declaration: "PluginDeclaration"
    _bundled_tools: BundledTools | None = None

    def bind_config(self, view: SourceConfig) -> None:
        """接收当前来源的配置视图"""
        return None

    def bind_bundled_tools(self, tools: BundledTools) -> None:
        """接收宿主交给随包插件的注入件"""
        self._bundled_tools = tools

    def bundled_tools(self) -> BundledTools:
        """取随包注入件，没绑上即抛错"""
        if self._bundled_tools is None:
            raise RuntimeError(_BUNDLED_UNBOUND)
        return self._bundled_tools

    @abstractmethod
    def contract(self) -> PluginContract:
        """插件能力与配置来源声明"""


@dataclass(frozen=True, slots=True)
class FlagHelp:
    """命令的一只开关声明

    - name 带短横，如 `-n`
    - desc 是帮助里那行说明
    - default 为空即纯开关
    - default 非空即带值开关，值按默认值的类型收，只认 FlagValue
    """

    name: str
    desc: str
    default: FlagValue | None = None


@dataclass(frozen=True, slots=True)
class CommandHelp:
    """插件交出的一条命令声明

    - cmd 与路由谓词上登记的命令名逐字相同，不带前缀斜杠
    - desc 是帮助里那行说明
    - flags 是本命令的开关声明
    - args 是用法的位置参数说明，非空即本命令收位置参数
    - role 与处理函数上的权限档相同，不符注册即报错
    """

    cmd: str
    desc: str
    flags: tuple[FlagHelp, ...] = ()
    args: str = ""
    role: CommandRole = CommandRole.MEMBER


@dataclass(frozen=True, slots=True)
class SectionHelp:
    """插件交到帮助菜单的一段

    - 段名是分组抬头，命令按段分组，段内顺序原样
    """

    section: str = ""
    note: str = ""
    commands: tuple[CommandHelp, ...] = ()


@dataclass(frozen=True, slots=True)
class PluginDeclaration:
    """插件标题、说明、资源、下载件、帮助与加载档位

    - tools 是启动结算时要下载落位的独立工具件，与 assets 的两段式模块资源并列
    """

    title: str
    summary: str
    assets: tuple[str, ...] = ()
    tools: tuple[ToolSpec, ...] = ()
    help: tuple[SectionHelp, ...] = ()
    priority: PluginPriority = PluginPriority.NORMAL
