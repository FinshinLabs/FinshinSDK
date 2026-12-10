"""插件与适配器契约门面

- 代发插件入口、配置来源、探测与时机订阅
- 代发适配器入口、交互端口与处理上下文
- 代发路由、动作、帮助与连通检查形状
- 代发网络请求客户端基类
- 代发授权名单仓储协议
- 代发宿主消息库读取协议
- 代发随包插件专用注入件
- 代发任务排队项与宿主队列协议
"""

from ._access import GrantAdmin as GrantAdmin, GrantRepository as GrantRepository
from ._adapter import (
    BaseAdapter as BaseAdapter,
    InteractionPort as InteractionPort,
    RouteSink as RouteSink,
    RouterBuilder as RouterBuilder,
)
from ._assembly import (
    AdapterParts as AdapterParts,
    CredentialField as CredentialField,
    CredentialSpec as CredentialSpec,
)
from ._bundled import BundledTools as BundledTools
from ._capability import CapabilityCall as CapabilityCall
from ._config import (
    ConnectionPlanSpec as ConnectionPlanSpec,
    EFFECTIVE_PROXY_ITEM as EFFECTIVE_PROXY_ITEM,
    FieldCondition as FieldCondition,
    FieldSpec as FieldSpec,
    SectionSpec as SectionSpec,
    SourceConfig as SourceConfig,
    SourceDeclaration as SourceDeclaration,
    covers_hit as covers_hit,
)
from ._context import HandlerContext as HandlerContext
from ._manifest import PluginManifestDTO as PluginManifestDTO
from ._message import MessageStore as MessageStore
from ._network import BaseClient as BaseClient
from ._plan import (
    ConfigValues as ConfigValues,
    ConnectionPlan as ConnectionPlan,
    FieldErrors as FieldErrors,
    PlanContext as PlanContext,
    PlanRow as PlanRow,
    PlanVerdict as PlanVerdict,
    ProbeChannel as ProbeChannel,
    ProbeOutcome as ProbeOutcome,
    ProbeResult as ProbeResult,
    RowStatus as RowStatus,
)
from ._plugin import (
    ActionRun as ActionRun,
    BackgroundLoop as BackgroundLoop,
    BasePlugin as BasePlugin,
    CommandHelp as CommandHelp,
    EventSubscription as EventSubscription,
    FlagHelp as FlagHelp,
    MessageRoute as MessageRoute,
    Moment as Moment,
    MomentEvent as MomentEvent,
    MomentRun as MomentRun,
    PluginContract as PluginContract,
    PluginDeclaration as PluginDeclaration,
    QueuedAction as QueuedAction,
    RouteMatcher as RouteMatcher,
    SectionHelp as SectionHelp,
)
from ._task import TaskItem as TaskItem, TaskQueue as TaskQueue
from ._tool import ToolSpec as ToolSpec
