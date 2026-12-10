"""领域类型门面

- 业务类型与跨平台归一的原始类型
"""

from ._adapter import (
    ADAPTER_ENTRY_ATTR as ADAPTER_ENTRY_ATTR,
    ADAPTER_ENTRY_GROUP as ADAPTER_ENTRY_GROUP,
)
from ._command import (
    BindFailure as BindFailure,
    BoundCommand as BoundCommand,
    CommandFlag as CommandFlag,
    FlagValue as FlagValue,
    StepInput as StepInput,
    bind_command as bind_command,
    is_flag_name as is_flag_name,
)
from ._container import make_container as make_container
from ._content import ContentKind as ContentKind
from ._platform import (
    ChatScope as ChatScope,
    make_profile_key as make_profile_key,
    platform_of_key as platform_of_key,
)
from ._plugin import (
    PLUGIN_DECLARATION_FILE as PLUGIN_DECLARATION_FILE,
    PLUGIN_ENTRY_MODULE as PLUGIN_ENTRY_MODULE,
    CommandTaken as CommandTaken,
    PluginClaim as PluginClaim,
    PluginMark as PluginMark,
    PluginPriority as PluginPriority,
    is_priority_allowed as is_priority_allowed,
)
from ._role import (
    ChatRole as ChatRole,
    CommandRole as CommandRole,
)
from ._task import (
    TaskPayload as TaskPayload,
    TaskStatus as TaskStatus,
    is_own_action as is_own_action,
)
