"""接口包门面

- 代发宿主装配件
- 代发日志、断链上报、授权、成品路径、启用清单、网络、任务队列与报错文案八只宿主注入件
- 代发发言帧、异常兜底、指纹、原子写与主人填充
- 代发命令匹配、权限守卫与分步输入
- 接口版本、项目声明文件名与来源名形状
"""

import re
from importlib.metadata import version as _version

from ._access import (
    add_admin as add_admin,
    bind_access as bind_access,
    is_admin as is_admin,
    list_admins as list_admins,
    owner_id as owner_id,
    remove_admin as remove_admin,
)
from ._assembly import PlatformAssembly as PlatformAssembly
from ._atomic_write import (
    write_bytes_atomic as write_bytes_atomic,
    write_text_atomic as write_text_atomic,
)
from ._catalog import (
    bind_plugin_catalog as bind_plugin_catalog,
    plugin_catalog as plugin_catalog,
)
from ._commands import (
    CommandMatch as CommandMatch,
    require_role as require_role,
    role_of as role_of,
)
from ._describe import (
    bind_describe as bind_describe,
    describe_error as describe_error,
)
from ._digest import lines_digest as lines_digest, text_digest as text_digest
from ._error_guard import guard as guard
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
from ._network import (
    bind_network as bind_network,
    network_client as network_client,
)
from ._owner import (
    OWNER_PLACEHOLDER as OWNER_PLACEHOLDER,
    inject_owner as inject_owner,
)
from ._paths import (
    HostPaths as HostPaths,
    bind_paths as bind_paths,
    host_paths as host_paths,
)
from ._speaker import (
    KIND_LABELS as KIND_LABELS,
    bot_quote_block as bot_quote_block,
    clean_name as clean_name,
    link_mark as link_mark,
    media_mark as media_mark,
    quote_block as quote_block,
    speaker_mark as speaker_mark,
)
from ._steps import (
    StepFlow as StepFlow,
    handle_command as handle_command,
)
from ._task_queue import (
    bind_task_queue as bind_task_queue,
    task_queue as task_queue,
)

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
