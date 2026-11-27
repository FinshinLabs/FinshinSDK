"""接口包门面

- 代发宿主装配件
- 代发日志与断链上报两只公开件
- 接口版本、项目声明文件名与来源名形状
"""

import re
from importlib.metadata import version as _version

from ._assembly import PlatformAssembly as PlatformAssembly
from ._link import (
    bind_link_report as bind_link_report,
    link_down as link_down,
    link_up as link_up,
)
from ._log import (
    LogLevel as LogLevel,
    bind_logger as bind_logger,
    log as log,
)
from .contracts import FieldErrors as FieldErrors

# 项目声明文件名，本体、适配器与插件各带一份同格式的它
PROJECT_MANIFEST_FILE = "pyproject.toml"

ADAPTER_KIND = "adapter"
PLUGIN_KIND = "plugin"

# pyproject.toml 里 project.name 的形状，宿主用它取 kind 与 short
PROJECT_NAME_PATTERN = re.compile(
    rf"^finshin-(?P<kind>{ADAPTER_KIND}|{PLUGIN_KIND})-(?P<short>[a-z][a-z0-9_]*)$"
)

# 接口包自己的发行件名，插件与适配器在依赖里写它
SDK_DISTRIBUTION = "finshin-sdk"

# 接口包自身的版本号，装载前比对适配器清单的接口要求时取它
SDK_VERSION = _version(SDK_DISTRIBUTION)
