"""插件装载词表

- 定义声明文件名、入口模块名与对象记号
- 定义命令名抢占判定的记录与结果形状
- 定义声明档位的准入判定
"""

from dataclasses import dataclass
from enum import IntEnum, StrEnum


class PluginPriority(IntEnum):
    """插件加载优先级

    - 数值越小越优先，同值按名字典序
    """

    FIRST = 0  # 最先档
    NORMAL = 10  # 常规档
    LAST = 50  # 最后档


def is_priority_allowed(priority: PluginPriority, *, bundled: bool) -> bool:
    """非内置件只许常规档，内置件三档皆可"""
    return bundled or priority == PluginPriority.NORMAL


@dataclass(frozen=True, slots=True)
class PluginClaim:
    """命令名抢占判定的一条插件记录

    - 命令名项是本插件帮助声明的，没声明即空
    - bundled 标记内置件，未给即按外部件
    """

    name: str
    commands: tuple[str, ...] = ()
    bundled: bool = False


@dataclass(frozen=True, slots=True)
class CommandTaken:
    """一条被抢走的命令名与抢走它的插件

    - claimant 是抢走命令的插件名
    """

    cmd: str
    claimant: str


PLUGIN_DECLARATION_FILE = "declaration.py"
PLUGIN_ENTRY_MODULE = "entry"


class PluginMark(StrEnum):
    """插件交来的对象上挂的记号

    - 命令名挂在路由谓词上，权限档挂在处理函数上
    """

    COMMAND_NAME = "command_name"
    COMMAND_ROLE = "command_role"
