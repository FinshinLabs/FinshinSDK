"""配置项身份、DTO 身份串与契约形状用例

- 覆盖配置项身份、实例身份码与各 DTO 的身份串
- 覆盖项目来源名的种类与短名
- 覆盖进度行状态与探测输入
- 覆盖插件契约、时机事件与来源订阅
- 覆盖处理上下文的引用规则
- 覆盖探测覆盖项与配置读取视图
- 覆盖适配器入口件
- 覆盖插件运行期异常基类
- 覆盖插件声明与帮助形状
- 覆盖插件声明下载件形状
- 覆盖插件声明档位与分发字段默认值
- 覆盖授权名单注入插座
- 覆盖宿主成品路径与启用插件清单注入插座
- 覆盖网络、任务队列、消息库与报错文案注入插座
- 覆盖任务排队项、队列协议与主人占位填充
- 覆盖被引媒体与已存消息形状
- 迁移声明形状、加载顺序与计划类型固定
"""

import asyncio
import inspect
import sys
import tempfile
from dataclasses import fields
from pathlib import Path
from types import ModuleType
from typing import Any, TypeVar, cast

import pytest

from finshin_sdk import (
    ADAPTER_KIND,
    BUNDLED_KIND,
    OWNER_PLACEHOLDER,
    PLUGIN_KIND,
    PROJECT_NAME_PATTERN,
    BaseLogger,
    HostServices,
    LogLevel,
    bind_access,
    bind_describe,
    bind_host_services,
    bind_message_store,
    bind_network,
    bind_task_queue,
    describe_error,
    font_file,
    inject_owner,
    is_admin,
    message_store,
    network_client,
    owner_id,
    plugin_catalog,
    task_queue,
)
from finshin_sdk.contracts import (
    AdapterParts,
    BaseAdapter,
    BaseClient,
    BasePlugin,
    CapabilityCall,
    CommandHelp,
    ConnectionPlan,
    ConnectionPlanSpec,
    CredentialField,
    CredentialSpec,
    EventSubscription,
    FieldSpec,
    FlagHelp,
    HandlerContext,
    InteractionPort,
    MessageRoute,
    MessageStore,
    Moment,
    MomentEvent,
    PlanContext,
    PlanRow,
    PlanVerdict,
    PluginContract,
    PluginDeclaration,
    PluginManifestDTO,
    QueuedAction,
    RowStatus,
    SectionHelp,
    SectionSpec,
    SourceConfig,
    SourceDeclaration,
    TaskItem,
    TaskQueue,
    ToolSpec,
    covers_hit,
)
from finshin_sdk.domain import (
    PLUGIN_DECLARATION_FILE,
    PLUGIN_ENTRY_MODULE,
    ChatScope,
    ContentKind,
    PluginClaim,
    PluginPriority,
    TaskStatus,
    is_priority_allowed,
    make_profile_key,
    platform_of_key,
)
from finshin_sdk.domain.config import ConfigPath, ConfigRef
from finshin_sdk.domain.ids import (
    ContainerCode,
    MessageId,
    PlatformCode,
    PrincipalKey,
    ProfileKey,
    SourceCode,
    UserId,
)
from finshin_sdk.dto import (
    ContentDTO,
    InboundEventDTO,
    MediaEntryDTO,
    MessageRefDTO,
    OutboundPayloadDTO,
    PrincipalDTO,
    SessionDTO,
    StoredMessageDTO,
    TaskDTO,
    TaskRequestDTO,
)
from finshin_sdk.exceptions import BotError, PluginError
from finshin_sdk.migration import (
    ConfigAddress,
    ConfigChange,
    DbChange,
    DbPlan,
    DbTarget,
    MigrationInstance,
    MigrationPlan,
    PathChange,
    load_version_modules,
)

_T = TypeVar("_T")


class _ConfigView:
    """一份固定配置视图"""

    def __init__(self) -> None:
        self.values: dict[str, dict[str, Any]] = {
            "demo": {"model": "demo-model", "temperature": 0.7}
        }
        self.texts = {ConfigRef("demo", "persona"): "当前正文"}
        self.applied = {
            ConfigRef("demo", "persona"): "上次生效",
            ConfigRef("demo", "empty"): "",
        }
        self.templates = {ConfigRef("demo", "persona"): "模板正文"}
        self.written: dict[ConfigRef, str] = {}

    @property
    def source(self) -> SourceCode:
        return SourceCode("demo")

    @property
    def owner_id(self) -> str:
        return "456"

    @property
    def data_dir(self) -> Path:
        return Path("data") / "demo"

    def get(self, item: ConfigRef, expected: type[_T]) -> _T:
        assert expected in (str, float)
        return cast(_T, self.values[item.section][item.key])

    def read_text(self, item: ConfigRef) -> str:
        return self.texts.get(item, "")

    def read_applied(self, item: ConfigRef) -> str | None:
        return self.applied.get(item)

    def template_text(self, item: ConfigRef) -> str:
        return self.templates.get(item, "")

    def write_text(self, item: ConfigRef, text: str) -> bool:
        self.written[item] = text
        self.applied[item] = text
        return True


class _RecordingPort(InteractionPort):
    """记录外发引用锚的交互端口"""

    def __init__(self) -> None:
        self.reply_refs: list[MessageRefDTO | None] = []

    async def send_message(
        self,
        principal: PrincipalDTO,
        content: OutboundPayloadDTO,
        *,
        reply_ref: MessageRefDTO | None = None,
    ) -> MessageRefDTO | None:
        self.reply_refs.append(reply_ref)
        return None

    async def probe_existence(self, target: MessageRefDTO) -> bool:
        return True

    async def fetch_media(self, ref: MessageRefDTO) -> tuple[str, ...]:
        return ()


def _principal() -> PrincipalDTO:
    """一只固定主体"""
    return PrincipalDTO(PlatformCode("demo"), ContainerCode("g100"), UserId("456"))


def _event(scope: ChatScope) -> InboundEventDTO:
    """一只固定入站事件"""
    return InboundEventDTO(
        ref=MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("1")),
        principal=_principal(),
        content=ContentDTO(text="hi"),
        scope=scope,
    )


def _field(section: str, key: str, *, template: str = "") -> FieldSpec:
    return FieldSpec(
        section=section,
        key=key,
        value_type=str,
        default="",
        label=key,
        desc="",
        template=template,
    )


def _declared_source(
    plan_specs: tuple[ConnectionPlanSpec, ...] = (),
) -> SourceDeclaration:
    return SourceDeclaration(
        title="示例",
        sections=(
            SectionSpec(
                section="model",
                title="模型",
                fields=(_field("model", "api_key"), _field("model", "base_url")),
            ),
            SectionSpec(
                section="persona",
                title="人设",
                fields=(_field("persona", "text", template="persona.md"),),
            ),
        ),
        plan_specs=plan_specs,
    )


def test_project_name_pattern_extracts_kind_and_short() -> None:
    """来源名取出种类与短名，非法名字不匹配"""
    assert (ADAPTER_KIND, PLUGIN_KIND, BUNDLED_KIND) == (
        "adapter",
        "plugin",
        "bundled",
    )
    for name, expected in (
        ("finshin-adapter-tg", ("adapter", "tg")),
        ("finshin-plugin-ai", ("plugin", "ai")),
        ("finshin-bundled-help", ("bundled", "help")),
    ):
        match = PROJECT_NAME_PATTERN.fullmatch(name)
        assert match is not None
        assert (match.group("kind"), match.group("short")) == expected

    for name in ("finshin-plugin-AI", "finshin-Core", "tg", "finshin-adapter-"):
        assert PROJECT_NAME_PATTERN.fullmatch(name) is None


def test_config_path_dotted_keeps_three_segments() -> None:
    """配置项身份串带来源码、段名与键名"""
    path = ConfigPath(source=SourceCode("plugin.AI"), section="ai", key="model")
    assert path.dotted == "plugin.AI.ai.model"


def test_field_spec_template_marks_file_backed_item() -> None:
    """模板默认空串，非空即文件型配置项"""
    assert _field("persona", "text").template == ""
    assert _field("persona", "text", template="persona.md").template == "persona.md"


def test_make_profile_key_joins_platform_and_account() -> None:
    """身份码由平台码与账号 id 拼成"""
    assert make_profile_key(PlatformCode("demo"), "12345") == "demo.12345"


def test_platform_of_key_splits_first_dot_only() -> None:
    """身份码只按第一个点号取平台码，缺前缀回 None"""
    assert platform_of_key(ProfileKey("demo.12345")) == "demo"
    assert platform_of_key(ProfileKey("custom.a.b")) == "custom"
    assert platform_of_key(ProfileKey("demo12345")) is None
    assert platform_of_key(ProfileKey(".12345")) is None


def test_principal_and_message_ref_dotted() -> None:
    """主体与消息定位各交身份串"""
    principal = _principal()
    ref = MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("9"))
    assert principal.dotted == "demo.g100.456"
    assert ref.dotted == "demo.g100.9"


def test_session_dotted_has_two_segments() -> None:
    """会话快照交会话身份串"""
    session = SessionDTO(PlatformCode("demo"), ContainerCode("g100"))
    assert session.dotted == "demo.g100"


def test_task_dotted_matches_request() -> None:
    """任务视图与创建请求交同一串"""
    principal = _principal()
    ref = MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("9"))
    task = TaskDTO(principal, "say", TaskStatus.PENDING, source_ref=ref)
    request = TaskRequestDTO(principal=principal, kind="say", source_ref=ref)
    assert task.dotted == "demo.g100.456.say"
    assert request.dotted == task.dotted


def test_media_entry_defaults_to_empty_cache_fields() -> None:
    """媒体索引只交种类即可构造，缓存路径与字节数可显式给出"""
    empty = MediaEntryDTO(kind=ContentKind.TEXT)
    assert empty.local_path == ""
    assert empty.size_bytes == 0
    assert [field.name for field in fields(empty)] == [
        "kind",
        "local_path",
        "size_bytes",
        "message_id",
        "caption",
    ]
    cached = MediaEntryDTO(kind=ContentKind.TEXT, local_path="abc123", size_bytes=42)
    assert cached.local_path == "abc123"
    assert cached.size_bytes == 42


def test_inbound_event_reply_media_defaults_empty() -> None:
    """被引媒体默认空元组，可按事件顺序交条目"""
    group = _event(ChatScope.GROUP)
    assert group.reply_media == ()
    media = (MediaEntryDTO(kind=ContentKind.PHOTO, local_path="abc"),)
    event = InboundEventDTO(
        ref=group.ref,
        principal=group.principal,
        content=group.content,
        scope=group.scope,
        reply_media=media,
    )
    assert event.reply_media == media


def test_stored_message_defaults_and_media_order() -> None:
    """已存消息交定位与媒体条目，被引五项默认空"""
    ref = MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("1"))
    empty = StoredMessageDTO(ref)
    assert [field.name for field in fields(empty)] == [
        "ref",
        "sender_id",
        "sender_name",
        "created_at",
        "text",
        "media",
        "reply_sender_id",
        "reply_sender_name",
        "reply_text",
        "reply_kind",
        "reply_to_bot",
    ]
    assert empty.sender_id == UserId("")
    assert empty.media == ()
    assert empty.reply_sender_id == UserId("")
    assert empty.reply_kind is ContentKind.TEXT
    assert empty.reply_to_bot is False
    media = (MediaEntryDTO(kind=ContentKind.PHOTO, local_path="abc"),)
    stored = StoredMessageDTO(ref, text="hi", media=media)
    assert stored.media == media


def test_row_status_has_four_values() -> None:
    """进度行状态四值齐备，新行默认待跑"""
    assert {item.value for item in RowStatus} == {"pending", "ok", "fail", "skip"}
    assert PlanRow(row_id="r1", title="直连").status is RowStatus.PENDING


def test_plugin_error_subclasses_bot_error() -> None:
    """插件运行期异常挂在自定义异常基类下面"""
    assert issubclass(PluginError, BotError)


def test_plugin_declaration_composes_assets_and_help() -> None:
    """插件声明可交资源与帮助，默认元组为空"""
    empty = PluginDeclaration(title="示例", summary="说明")
    assert empty.assets == ()
    assert empty.help == ()
    command = CommandHelp("demo", "示例命令", (FlagHelp("-n", "次数"),))
    section = SectionHelp(section="示例", commands=(command,))
    declaration = PluginDeclaration(
        title="示例", summary="说明", assets=("样例资源",), help=(section,)
    )
    assert declaration.assets == ("样例资源",)
    assert declaration.help == (section,)
    assert declaration.priority == PluginPriority.NORMAL


def test_plugin_declaration_carries_tool_specs() -> None:
    """插件声明可交下载件，默认元组为空"""
    empty = PluginDeclaration(title="示例", summary="说明")
    assert empty.tools == ()

    spec = ToolSpec(
        name="ffmpeg",
        url="https://example.com/ffmpeg.zip",
        sha256="3f9a2c1e4b7d6a5c8e0f1b2d3c4a5e6f7b8c9d0a1e2f3b4c5d6e7f8a9b0c1d2e",
        archive="zip",
        member="bin/ffmpeg",
        exe="ffmpeg",
    )
    declaration = PluginDeclaration(title="示例", summary="说明", tools=(spec,))
    assert declaration.tools == (spec,)


def test_plugin_declaration_file_points_to_declaration_module() -> None:
    """插件声明文件名指向代码文件"""
    assert PLUGIN_DECLARATION_FILE == "declaration.py"


def test_plugin_entry_module_points_to_entry_module() -> None:
    """插件入口模块名指向入口代码文件"""
    assert PLUGIN_ENTRY_MODULE == "entry"


def test_base_logger_forwards_to_log_sink(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """模块级日志器按来源名转调日志调用面，未绑实现时同一抛错"""
    monkeypatch.setattr("finshin_sdk._log._sink", None)
    logger = BaseLogger("Adapter")
    with pytest.raises(RuntimeError, match="日志件还没绑上实现"):
        logger.debug("调试")

    rows: list[tuple[str, LogLevel, str, BaseException | None]] = []
    monkeypatch.setattr(
        "finshin_sdk._log._sink",
        lambda source, level, msg, exc: rows.append((source, level, msg, exc)),
    )
    error = ValueError("坏了")
    logger.debug("调试")
    logger.info("信息")
    logger.error("错误", error)
    assert rows == [
        ("Adapter", LogLevel.DEBUG, "调试", None),
        ("Adapter", LogLevel.INFO, "信息", None),
        ("Adapter", LogLevel.ERROR, "错误", error),
    ]


def test_plugin_claim_defaults_to_external() -> None:
    """抢占记录未标内置即按外部件"""
    assert PluginClaim("demo").bundled is False


def test_plugin_manifest_holds_declaration() -> None:
    """插件加载记录收代码声明"""
    declaration = PluginDeclaration(title="示例", summary="说明")
    manifest = PluginManifestDTO("demo", (), declaration)
    assert manifest.declaration is declaration
    assert manifest.deps == ()


def test_plugin_manifest_defaults_entry_and_bundled() -> None:
    """加载记录的导入路径与内置标记都有空默认"""
    declaration = PluginDeclaration(title="示例", summary="说明")
    manifest = PluginManifestDTO("demo", (), declaration)
    assert manifest.entry == ""
    assert manifest.bundled is False


def test_is_priority_allowed_only_bundled_may_skip_normal() -> None:
    """外部件只许常规档，内置件非常规档也放行"""
    assert is_priority_allowed(PluginPriority.NORMAL, bundled=False) is True
    for priority in (PluginPriority.FIRST, PluginPriority.LAST):
        assert is_priority_allowed(priority, bundled=False) is False
        assert is_priority_allowed(priority, bundled=True) is True


def test_plan_context_is_plain_data_with_source_and_proxy() -> None:
    """检查输入收来源当前值、身份码、凭证与系统代理"""
    values = {"model": {"api_key": "sk-1"}}
    source = SourceCode("adapter.tg")
    context = PlanContext(
        values,
        source,
        credential="token",
        system_proxy="http://127.0.0.1:7890",
    )
    names = ",".join(item.name for item in fields(context))
    assert names == "data,source,credential,system_proxy"
    assert context.data is values
    assert context.source is source
    assert context.credential == "token"
    assert context.system_proxy == "http://127.0.0.1:7890"


def test_handler_context_send_and_respond_quote_rules() -> None:
    """send 按 quote 引用，respond 只在群聊引用"""

    async def run() -> None:
        group_event = _event(ChatScope.GROUP)
        group_port = _RecordingPort()
        group_context = HandlerContext(group_event, group_port)

        await group_context.send("hi")
        assert group_port.reply_refs == [None]

        await group_context.send("hi", quote=True)
        assert group_port.reply_refs == [None, group_event.ref]

        await group_context.respond("hi")
        assert group_port.reply_refs == [None, group_event.ref, group_event.ref]

        private_port = _RecordingPort()
        private_context = HandlerContext(_event(ChatScope.PRIVATE), private_port)
        await private_context.respond("hi")
        assert private_port.reply_refs == [None]

    asyncio.run(run())


class _EmptyPlugin(BasePlugin):
    """交空契约的最小入口"""

    def contract(self) -> PluginContract:
        return PluginContract(source=SourceDeclaration(title="", sections=()))


def test_base_plugin_binds_config() -> None:
    """基类默认不接收配置，子类可保存宿主视图"""
    view = _ConfigView()
    plugin = _EmptyPlugin()
    plugin.bind_config(view)
    assert vars(plugin) == {}

    class ConfigPlugin(_EmptyPlugin):
        def __init__(self) -> None:
            self.view: SourceConfig | None = None

        def bind_config(self, view: SourceConfig) -> None:
            self.view = view

    bound = ConfigPlugin()
    bound.bind_config(view)
    assert bound.view is view


def test_plugin_contract_carries_all_capabilities() -> None:
    """插件契约可一并交路由、循环、动作与订阅，默认为空"""
    default = _EmptyPlugin().contract()
    assert default == PluginContract(source=SourceDeclaration(title="", sections=()))

    async def handler(*_args: object) -> None:
        return None

    async def predicate(*_args: object) -> bool:
        return True

    async def loop() -> None:
        return None

    async def moment_run(event: MomentEvent) -> None:
        assert event.moment is Moment.CONFIG_APPLIED

    route = MessageRoute(predicate=predicate, handler=handler)
    action = QueuedAction(kind="demo", run=handler)
    subscription = EventSubscription(
        Moment.CONFIG_APPLIED,
        (ConfigRef(section="model", key="api_key"),),
        moment_run,
    )
    contract = PluginContract(
        source=_declared_source(),
        routes=(route,),
        loops=(loop,),
        actions=(action,),
        subscriptions=(subscription,),
    )
    assert contract.routes == (route,)
    assert contract.loops == (loop,)
    assert contract.actions == (action,)
    assert contract.subscriptions == (subscription,)


def test_moment_event_and_subscription_shapes() -> None:
    """时机事件只交时机与能力，订阅按覆盖项路由"""

    async def say(_principal: object, _content: str) -> None:
        return None

    async def run(event: MomentEvent) -> None:
        assert event.moment is Moment.CONFIG_APPLIED

    capability = CapabilityCall(say=say)
    event = MomentEvent(Moment.ENGINE_STARTING, capability)
    assert [item.name for item in fields(event)] == ["moment", "capability"]
    assert event.moment is Moment.ENGINE_STARTING
    assert event.capability is capability
    assert {item.value for item in Moment} == {
        "engine_starting",
        "engine_stopping",
        "config_applied",
    }
    covers = (ConfigRef(section="model", key="api_key"),)
    applied = EventSubscription(Moment.CONFIG_APPLIED, covers, run)
    starting = EventSubscription(Moment.ENGINE_STARTING, (), run)
    stopping = EventSubscription(Moment.ENGINE_STOPPING, (), run)
    names = ",".join(item.name for item in fields(applied))
    assert names == "moment,covers,run"
    assert applied.covers == covers
    assert starting.covers == ()
    assert stopping.covers == ()


def test_probe_spec_requires_covers_and_source_declaration_keeps_order() -> None:
    """探测件必交覆盖项，来源声明按给出顺序保存多条探测件"""

    def run(_context: PlanContext) -> ConnectionPlan:
        return ConnectionPlan(
            rows=(),
            channels=(),
            reuse_key=None,
            finish=lambda _outcome: PlanVerdict(),
        )

    covers = (ConfigRef(section="model", key="api_key"),)
    probe = ConnectionPlanSpec(run=run, covers=covers)
    source = _declared_source((probe,))
    assert source.plan_specs == (probe,)
    assert probe.covers == covers
    with pytest.raises(TypeError):
        ConnectionPlanSpec(run=run)  # type: ignore[call-arg]
    second = ConnectionPlanSpec(run=run, covers=())
    ordered = _declared_source((probe, second))
    assert ordered.plan_specs == (probe, second)
    assert _declared_source().plan_specs == ()


def test_source_config_reads_values_and_file_text() -> None:
    """配置视图按身份读值与文件正文，写成功回真"""
    config = _ConfigView()
    view: SourceConfig = config
    model = ConfigRef(section="demo", key="model")
    temperature = ConfigRef(section="demo", key="temperature")
    persona = ConfigRef(section="demo", key="persona")
    empty = ConfigRef(section="demo", key="empty")
    missing = ConfigRef(section="demo", key="missing")
    assert view.source == SourceCode("demo")
    assert view.owner_id == "456"
    assert view.data_dir == Path("data") / "demo"
    assert view.get(model, str) == "demo-model"
    assert view.get(temperature, float) == 0.7
    assert view.read_text(persona) == "当前正文"
    assert view.read_text(missing) == ""
    assert view.read_applied(persona) == "上次生效"
    assert view.read_applied(empty) == ""
    assert view.read_applied(missing) is None
    assert view.template_text(persona) == "模板正文"
    assert view.template_text(missing) == ""
    assert view.write_text(persona, "新正文") is True
    assert config.written[persona] == "新正文"
    assert view.read_applied(persona) == "新正文"


def test_event_subscription_rejects_invalid_covers() -> None:
    """启动与应用时机按覆盖项规则校验"""

    async def run(_event: MomentEvent) -> None:
        return None

    cover = ConfigRef(section="model", key="api_key")
    with pytest.raises(ValueError, match="应用时机订阅的 covers 必须为非空元组"):
        EventSubscription(Moment.CONFIG_APPLIED, (), run)
    with pytest.raises(ValueError, match="启动时机订阅的 covers 必须为空元组"):
        EventSubscription(Moment.ENGINE_STARTING, (cover,), run)
    with pytest.raises(ValueError, match="停机时机订阅的 covers 必须为空元组"):
        EventSubscription(Moment.ENGINE_STOPPING, (cover,), run)
    with pytest.raises(ValueError, match="订阅 covers 必须逐项为 ConfigRef"):
        EventSubscription(
            Moment.CONFIG_APPLIED,
            (cover, "model.base_url"),  # type: ignore[arg-type]
            run,
        )


def test_plugin_contract_rejects_undeclared_subscription_cover() -> None:
    """订阅覆盖项必须出现在插件来源声明里"""

    async def run(_event: MomentEvent) -> None:
        return None

    subscription = EventSubscription(
        Moment.CONFIG_APPLIED,
        (ConfigRef(section="model", key="missing"),),
        run,
    )
    with pytest.raises(ValueError, match="订阅 covers 必须逐项出现在来源声明的字段里"):
        PluginContract(source=_declared_source(), subscriptions=(subscription,))


def test_source_declaration_rejects_undeclared_probe_cover() -> None:
    """探针覆盖项必须出现在自身来源声明里"""

    def run(_context: PlanContext) -> ConnectionPlan:
        return ConnectionPlan(
            rows=(),
            channels=(),
            reuse_key=None,
            finish=lambda _outcome: PlanVerdict(),
        )

    probe = ConnectionPlanSpec(
        run=run,
        covers=(ConfigRef(section="model", key="missing"),),
    )
    with pytest.raises(ValueError, match="探针 covers 必须逐项出现在来源声明的字段里"):
        _declared_source((probe,))


def test_covers_hit_uses_config_ref_intersection() -> None:
    """覆盖项与改动项有交集才命中，空覆盖项恒不命中"""
    cover = ConfigRef(section="model", key="api_key")
    assert covers_hit((cover,), {cover}) is True
    assert covers_hit((cover,), frozenset({ConfigRef("model", "base_url")})) is False
    assert covers_hit((), {cover}) is False


def test_adapter_parts_holds_source_and_runtime_factory() -> None:
    """适配器入口件只交来源、装配、预热与凭证"""

    def assemble(
        _view: object, _platform: PlatformCode, _media_dir: object
    ) -> BaseAdapter:
        return cast(BaseAdapter, None)

    source = SourceDeclaration(title="示例平台", sections=())
    credential = CredentialSpec(
        section="credential",
        fields=(CredentialField(key="token", label="凭证", desc="", invalid="认不出"),),
        instance_code=lambda values, _platform: values.get("token", ""),
    )
    parts = AdapterParts(
        source=source,
        assemble=assemble,
        engine_preload=lambda: None,
        credential=credential,
    )
    names = ",".join(item.name for item in fields(parts))
    assert names == "source,assemble,engine_preload,credential"
    assert parts.source is source
    assert parts.assemble is assemble
    assert parts.credential is credential


class _FakeGrants:
    """内存授权名单"""

    def __init__(self) -> None:
        self.rows: dict[str, str] = {}

    async def grant(
        self,
        user: UserId,
        granted_by: PrincipalKey,
        expires_at: float | None = None,
    ) -> bool:
        """授予权限"""
        if user in self.rows:
            return False
        self.rows[user] = granted_by
        return True

    async def revoke(self, user: UserId) -> bool:
        """撤销权限"""
        return self.rows.pop(user, None) is not None

    async def list_active(self) -> tuple[UserId, ...]:
        """列出未到期的授权"""
        return tuple(UserId(key) for key in self.rows)

    async def contains(self, user: UserId) -> bool:
        """判断用户是否持有未过期授权"""
        return user in self.rows


async def _repo_of(repo: _FakeGrants) -> _FakeGrants:
    """授权仓储的异步取值替身"""
    return repo


def test_access_raises_until_host_binds(monkeypatch: pytest.MonkeyPatch) -> None:
    """没绑实现就调用当场抛"""
    monkeypatch.setattr("finshin_sdk._access._owner_of", None)
    monkeypatch.setattr("finshin_sdk._access._grants", None)

    with pytest.raises(RuntimeError, match="授权件还没绑上实现"):
        owner_id()
    with pytest.raises(RuntimeError, match="授权件还没绑上实现"):
        asyncio.run(is_admin(UserId("1")))


def test_access_bound_runs_owner_and_admin_calls() -> None:
    """绑上假主人与假仓储后判定走通"""
    repo = _FakeGrants()
    bind_access(lambda: "456", lambda: _repo_of(repo))

    assert owner_id() == "456"
    assert asyncio.run(is_admin(UserId("1"))) is False
    asyncio.run(repo.grant(UserId("1"), PrincipalKey("tg.9.456")))
    assert asyncio.run(is_admin(UserId("1"))) is True


def test_font_file_and_catalog_raise_until_host_binds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """没绑字体路径与启用插件清单就调用当场抛"""
    monkeypatch.setattr("finshin_sdk._font._font", None)
    monkeypatch.setattr("finshin_sdk._catalog._fetch", None)

    with pytest.raises(RuntimeError, match="字体路径还没绑上实现"):
        font_file()
    with pytest.raises(RuntimeError, match="清单件还没绑上实现"):
        plugin_catalog()


def test_host_services_bind_every_socket(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """整包注入件一次绑齐，字体与清单各取回绑进去的值与函数结果"""
    monkeypatch.setattr("finshin_sdk._font._font", None)
    monkeypatch.setattr("finshin_sdk._catalog._fetch", None)
    manifest = PluginManifestDTO("demo", (), PluginDeclaration("示例", "说明"))
    store = _FakeStore()
    services = HostServices(
        logger=lambda *_: None,
        owner_of=lambda: "456",
        grants=lambda: _repo_of(_FakeGrants()),
        catalog=lambda: [manifest],
        network=cast(BaseClient, _FakeNetwork()),
        task_queue=_FakeQueue(),
        message_store=store,
        describe=lambda exc: f"文案:{type(exc).__name__}",
        on_link_failure=lambda *_: None,
        on_link_recovery=lambda: None,
        font_file=Path("font.ttf"),
    )

    bind_host_services(services)

    assert font_file() == Path("font.ttf")
    assert plugin_catalog() == [manifest]
    assert owner_id() == "456"
    assert message_store() is store
    assert describe_error(RuntimeError("x")) == "文案:RuntimeError"


class _FakeNetwork:
    """两发一取的网络替身"""

    async def post_json(
        self,
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        payload: Any = None,
        timeout: float = 90.0,
        connect_timeout: float = 10.0,
    ) -> Any:
        return {"ok": True}

    async def get_content(
        self,
        method: str,
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        timeout: float = 90.0,
        connect_timeout: float = 10.0,
    ) -> Any:
        return "ok"

    async def stream_post(
        self,
        base_url: str = "",
        request_path: str = "",
        headers: dict[str, Any] | None = None,
        payload: Any = None,
        timeout: float = 90.0,
    ) -> Any:
        yield "data"


class _FakeStore:
    """只认一条消息的消息库替身"""

    def __init__(self) -> None:
        self.stored = StoredMessageDTO(
            MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("1")),
            sender_id=UserId("456"),
            text="hi",
        )

    def fetch_message(self, ref: MessageRefDTO) -> StoredMessageDTO | None:
        return self.stored if ref == self.stored.ref else None


class _FakeQueue:
    """入队与释放留痕，其余给定值的队列替身"""

    def __init__(self) -> None:
        self.items: list[TaskItem] = []
        self.released = False

    async def enqueue(self, item: TaskItem) -> None:
        self.items.append(item)

    def size(self, serial_key: str) -> int:
        return len(self.items)

    async def release(self) -> None:
        self.released = True

    async def pending_items(self, short: str) -> tuple[TaskDTO, ...]:
        return ()

    async def fail_dead(self, short: str) -> int:
        return 3


def test_public_sockets_raise_until_host_binds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """没绑网络、任务队列与报错文案就调用当场抛"""
    monkeypatch.setattr("finshin_sdk._network._client", None)
    monkeypatch.setattr("finshin_sdk._task_queue._queue", None)
    monkeypatch.setattr("finshin_sdk._describe._describe", None)

    with pytest.raises(RuntimeError, match="网络件还没绑上实现"):
        network_client()
    with pytest.raises(RuntimeError, match="任务队列件还没绑上实现"):
        task_queue()
    with pytest.raises(RuntimeError, match="报错文案还没绑上实现"):
        describe_error(RuntimeError("x"))


def test_public_sockets_return_bound_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """绑上假实现后取回并调通"""
    monkeypatch.setattr("finshin_sdk._network._client", None)
    monkeypatch.setattr("finshin_sdk._task_queue._queue", None)
    monkeypatch.setattr("finshin_sdk._describe._describe", None)
    network = _FakeNetwork()
    queue = _FakeQueue()
    bind_network(cast(BaseClient, network))
    bind_task_queue(queue)
    bind_describe(lambda exc: f"文案:{type(exc).__name__}")

    assert network_client() is network
    assert asyncio.run(network_client().post_json()) == {"ok": True}
    assert task_queue() is queue
    assert asyncio.run(task_queue().enqueue(_task_item())) is None
    assert task_queue().size("tg.g1.demo.chat") == 1
    assert asyncio.run(task_queue().pending_items("demo")) == ()
    assert asyncio.run(task_queue().fail_dead("demo")) == 3
    assert asyncio.run(task_queue().release()) is None
    assert queue.released is True
    assert describe_error(ValueError("x")) == "文案:ValueError"


def test_message_store_raises_until_host_binds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """没绑消息库就调用当场抛"""
    monkeypatch.setattr("finshin_sdk._message_store._store", None)

    with pytest.raises(RuntimeError, match="消息库件还没绑上实现"):
        message_store()


def test_message_store_returns_bound_store() -> None:
    """绑上假消息库后取回同一只并按定位读消息"""
    store: MessageStore = _FakeStore()
    bind_message_store(store)
    assert message_store() is store

    missing = MessageRefDTO(PlatformCode("demo"), ContainerCode("g100"), MessageId("9"))
    assert message_store().fetch_message(store.stored.ref) is store.stored
    assert message_store().fetch_message(missing) is None


def _task_item() -> TaskItem:
    """一条固定排队项"""
    return TaskItem(
        principal_key=PrincipalKey("tg.g1.456"),
        kind="demo.chat",
        ctx=cast(HandlerContext, object()),
    )


def test_task_item_fields() -> None:
    """排队项三字段齐备"""
    item = _task_item()
    assert [field.name for field in fields(item)] == [
        "principal_key",
        "kind",
        "ctx",
    ]


def test_task_queue_exposes_five_methods() -> None:
    """队列协议五法齐备，只有查长度是同步法"""
    assert inspect.iscoroutinefunction(TaskQueue.enqueue)
    assert not inspect.iscoroutinefunction(TaskQueue.size)
    assert inspect.iscoroutinefunction(TaskQueue.release)
    assert inspect.iscoroutinefunction(TaskQueue.pending_items)
    assert inspect.iscoroutinefunction(TaskQueue.fail_dead)
    assert list(inspect.signature(TaskQueue.enqueue).parameters) == ["self", "item"]
    assert list(inspect.signature(TaskQueue.size).parameters) == [
        "self",
        "serial_key",
    ]
    assert list(inspect.signature(TaskQueue.pending_items).parameters) == [
        "self",
        "short",
    ]
    assert list(inspect.signature(TaskQueue.fail_dead).parameters) == ["self", "short"]


def test_inject_owner_replaces_only_with_owner() -> None:
    """主人占位符按主人 id 替换，主人为空或正文没有占位即原样交出"""
    assert OWNER_PLACEHOLDER == "{OWNER_ID}"
    text = f"主人是{OWNER_PLACEHOLDER}"
    assert inject_owner(text, "456") == "主人是456"
    assert inject_owner(text, "  ") == text
    assert inject_owner("没有占位", "456") == "没有占位"


def test_migration_instance_protocol_methods() -> None:
    """迁移实例协议交出读写自描述文件三法"""
    assert not inspect.iscoroutinefunction(MigrationInstance.read_profile)
    assert not inspect.iscoroutinefunction(MigrationInstance.write_profile)
    assert not inspect.iscoroutinefunction(MigrationInstance.write_plugin_state)
    assert list(inspect.signature(MigrationInstance.write_profile).parameters) == [
        "self",
        "fields",
    ]
    assert list(inspect.signature(MigrationInstance.write_plugin_state).parameters) == [
        "self",
        "enabled",
        "catalog",
    ]


def test_config_change_shapes() -> None:
    """迁移声明字段名、顺序、默认值与计划成员类型固定"""
    address = ConfigAddress("plugin.ai")
    assert address.section is None
    assert address.key is None
    assert [field.name for field in fields(ConfigAddress)] == [
        "source",
        "section",
        "key",
    ]

    change = ConfigChange(address, None)
    assert change.value is None
    assert change.requires_present == ()
    assert change.requires_absent == ()
    assert [field.name for field in fields(ConfigChange)] == [
        "before",
        "after",
        "value",
        "requires_present",
        "requires_absent",
    ]

    path = PathChange("persona", None)
    assert [field.name for field in fields(PathChange)] == ["before", "after"]

    assert DbTarget("column", "temperature", "chat").table == "chat"
    assert [field.name for field in fields(DbTarget)] == ["kind", "name", "table"]
    assert DbTarget("table", "session").table is None
    assert [field.name for field in fields(DbChange)] == ["target"]

    plan: MigrationPlan = (change, path)
    assert isinstance(plan[0], ConfigChange)
    assert isinstance(plan[1], PathChange)

    db_plan: DbPlan = (DbChange(DbTarget("table", "session")),)
    assert isinstance(db_plan[0], DbChange)
    assert MigrationPlan == tuple[ConfigChange | PathChange, ...]
    assert DbPlan == tuple[DbChange, ...]


def _package(name: str, root: Path) -> ModuleType:
    """把一只目录接成可用的包对象"""
    package = ModuleType(name)
    package.__path__ = [str(root)]  # type: ignore[attr-defined]
    return package


def test_load_version_modules_keeps_given_order() -> None:
    """版本按交入顺序加载，门面相对导入可用"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for version, value in (("0.2.0", 2), ("0.1.0", 1)):
            folder = root / version
            folder.mkdir()
            (folder / "_step.py").write_text(f"VALUE = {value}\n", encoding="utf-8")
            (folder / "__init__.py").write_text(
                "from . import _step\n\nVALUE = _step.VALUE\n", encoding="utf-8"
            )
        package = _package(f"demo_{id(root)}", root)
        try:
            modules = load_version_modules(package, ("0.2.0", "0.1.0"))
            assert [module.VALUE for module in modules] == [2, 1]
        finally:
            for key in list(sys.modules):
                if key.split(".", 1)[0] == package.__name__:
                    sys.modules.pop(key, None)


def test_load_version_modules_rejects_unsafe_version() -> None:
    """版本串带路径分隔、上跳段或单点双点即抛"""
    with tempfile.TemporaryDirectory() as tmp:
        package = _package("demo_unsafe", Path(tmp))
        with pytest.raises(ValueError, match="含不安全字符"):
            load_version_modules(package, ("../evil",))
        with pytest.raises(ValueError, match="含不安全字符"):
            load_version_modules(package, ("",))
        with pytest.raises(ValueError, match="单点或双点"):
            load_version_modules(package, (".",))
        with pytest.raises(ValueError, match="单点或双点"):
            load_version_modules(package, ("..",))
        sys.modules.pop(package.__name__, None)


def test_load_version_modules_rejects_missing_folder() -> None:
    """登记了但目录或门面缺失即抛"""
    with tempfile.TemporaryDirectory() as tmp:
        package = _package("demo_missing", Path(tmp))
        with pytest.raises(ImportError, match="迁移版本目录读不出"):
            load_version_modules(package, ("0.1.0",))
        sys.modules.pop(package.__name__, None)
