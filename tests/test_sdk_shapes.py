"""接口包纯函数用例

- 覆盖配置项身份、实例身份码与各 DTO 的身份串
- 覆盖项目来源名的种类与短名
- 覆盖进度行状态与探测输入
- 覆盖插件契约、时机事件与来源订阅
- 覆盖处理上下文的引用规则
- 覆盖探测覆盖项与配置读取视图
- 覆盖适配器入口件
- 覆盖插件运行期异常基类
- 覆盖插件声明与帮助形状
"""

import asyncio
from dataclasses import fields
from typing import Any, TypeVar, cast

import pytest

from finshin_sdk import ADAPTER_KIND, PLUGIN_KIND, PROJECT_NAME_PATTERN
from finshin_sdk.contracts import (
    AdapterParts,
    BaseAdapter,
    BasePlugin,
    CapabilityCall,
    CommandHelp,
    ConnectionPlan,
    CredentialSpec,
    EventSubscription,
    FieldSpec,
    FlagHelp,
    HandlerContext,
    InteractionPort,
    MessageRoute,
    Moment,
    MomentEvent,
    PlanVerdict,
    PluginContract,
    PluginDeclaration,
    PluginManifestDTO,
    ProbeContext,
    ProbeRow,
    ProbeSpec,
    QueuedAction,
    RowStatus,
    SectionHelp,
    SectionSpec,
    SourceConfig,
    SourceDeclaration,
    covers_hit,
)
from finshin_sdk.domain import (
    PLUGIN_DECLARATION_FILE,
    ChatScope,
    ContentKind,
    TaskStatus,
    make_profile_key,
    platform_of_key,
)
from finshin_sdk.domain.config import ConfigPath, ConfigRef
from finshin_sdk.domain.ids import (
    ContainerCode,
    MessageId,
    PlatformCode,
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
    TaskDTO,
    TaskRequestDTO,
)
from finshin_sdk.exceptions import BotError, PluginError

_T = TypeVar("_T")


class _ConfigView:
    """一份固定配置视图"""

    def __init__(self) -> None:
        self.values: dict[str, dict[str, Any]] = {
            "demo": {"model": "demo-model", "temperature": 0.7}
        }
        self.texts = {ConfigRef("demo", "persona"): "当前正文"}
        self.templates = {ConfigRef("demo", "persona"): "模板正文"}
        self.written: dict[ConfigRef, str] = {}

    @property
    def source(self) -> SourceCode:
        return SourceCode("demo")

    @property
    def owner_id(self) -> str:
        return "456"

    def get(self, item: ConfigRef, expected: type[_T]) -> _T:
        assert expected in (str, float)
        return cast(_T, self.values[item.section][item.key])

    def read_text(self, item: ConfigRef) -> str:
        return self.texts.get(item, "")

    def template_text(self, item: ConfigRef) -> str:
        return self.templates.get(item, "")

    def write_text(self, item: ConfigRef, text: str) -> bool:
        self.written[item] = text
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


def _declared_source(probes: tuple[ProbeSpec, ...] = ()) -> SourceDeclaration:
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
        probes=probes,
    )


def test_project_name_pattern_extracts_kind_and_short() -> None:
    """来源名取出种类与短名，非法名字不匹配"""
    assert (ADAPTER_KIND, PLUGIN_KIND) == ("adapter", "plugin")
    for name, expected in (
        ("finshin-adapter-tg", ("adapter", "tg")),
        ("finshin-plugin-ai", ("plugin", "ai")),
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


def test_media_entry_defaults_to_empty_references() -> None:
    """媒体索引只交种类即可构造，远端引用可显式给出"""
    empty = MediaEntryDTO(kind=ContentKind.TEXT)
    assert empty.file_id == ""
    assert empty.local_path == ""
    remote = MediaEntryDTO(kind=ContentKind.TEXT, file_id="remote-1")
    assert remote.file_id == "remote-1"


def test_row_status_has_four_values() -> None:
    """进度行状态四值齐备，新行默认待跑"""
    assert {item.value for item in RowStatus} == {"pending", "ok", "fail", "skip"}
    assert ProbeRow(row_id="r1", title="直连").status is RowStatus.PENDING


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
    declaration = PluginDeclaration("示例", "说明", ("样例资源",), (section,))
    assert declaration.assets == ("样例资源",)
    assert declaration.help == (section,)


def test_plugin_declaration_file_points_to_declaration_module() -> None:
    """插件声明文件名指向代码文件"""
    assert PLUGIN_DECLARATION_FILE == "declaration.py"


def test_plugin_manifest_holds_declaration() -> None:
    """插件加载记录收代码声明"""
    declaration = PluginDeclaration(title="示例", summary="说明")
    manifest = PluginManifestDTO("demo", "demo", (), declaration)
    assert manifest.declaration is declaration
    assert manifest.deps == ()


def test_probe_context_is_plain_data_with_source_and_proxy() -> None:
    """探测输入收来源当前值、身份码、凭证与系统代理"""
    values = {"model": {"api_key": "sk-1"}}
    source = SourceCode("adapter.tg")
    context = ProbeContext(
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


def test_base_plugin_binds_config() -> None:
    """基类默认不接收配置，子类可保存宿主视图"""
    view = _ConfigView()
    plugin = BasePlugin()
    plugin.bind_config(view)
    assert vars(plugin) == {}

    class ConfigPlugin(BasePlugin):
        def __init__(self) -> None:
            self.view: SourceConfig | None = None

        def bind_config(self, view: SourceConfig) -> None:
            self.view = view

    bound = ConfigPlugin()
    bound.bind_config(view)
    assert bound.view is view


def test_plugin_contract_carries_all_capabilities() -> None:
    """插件契约可一并交路由、循环、动作与订阅，默认为空"""
    default = BasePlugin().contract()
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
    assert {item.value for item in Moment} == {"engine_starting", "config_applied"}
    covers = (ConfigRef(section="model", key="api_key"),)
    applied = EventSubscription(Moment.CONFIG_APPLIED, covers, run)
    starting = EventSubscription(Moment.ENGINE_STARTING, (), run)
    names = ",".join(item.name for item in fields(applied))
    assert names == "moment,covers,run"
    assert applied.covers == covers
    assert starting.covers == ()


def test_probe_spec_requires_covers_and_source_declaration_keeps_order() -> None:
    """探测件必交覆盖项，来源声明按给出顺序保存多条探测件"""

    def run(_context: ProbeContext) -> ConnectionPlan:
        return ConnectionPlan(
            rows=(),
            channels=(),
            reuse_key=None,
            finish=lambda _outcome: PlanVerdict(),
        )

    covers = (ConfigRef(section="model", key="api_key"),)
    probe = ProbeSpec(run=run, covers=covers)
    source = _declared_source((probe,))
    assert source.probes == (probe,)
    assert probe.covers == covers
    with pytest.raises(TypeError):
        ProbeSpec(run=run)  # type: ignore[call-arg]
    second = ProbeSpec(run=run, covers=())
    ordered = _declared_source((probe, second))
    assert ordered.probes == (probe, second)
    assert _declared_source().probes == ()


def test_source_config_reads_values_and_file_text() -> None:
    """配置视图按身份读值与文件正文，写成功回真"""
    config = _ConfigView()
    view: SourceConfig = config
    model = ConfigRef(section="demo", key="model")
    temperature = ConfigRef(section="demo", key="temperature")
    persona = ConfigRef(section="demo", key="persona")
    missing = ConfigRef(section="demo", key="missing")
    assert view.get(model, str) == "demo-model"
    assert view.get(temperature, float) == 0.7
    assert view.read_text(persona) == "当前正文"
    assert view.read_text(missing) == ""
    assert view.template_text(persona) == "模板正文"
    assert view.template_text(missing) == ""
    assert view.write_text(persona, "新正文") is True
    assert config.written[persona] == "新正文"


def test_event_subscription_rejects_invalid_covers() -> None:
    """启动与应用时机按覆盖项规则校验"""

    async def run(_event: MomentEvent) -> None:
        return None

    cover = ConfigRef(section="model", key="api_key")
    with pytest.raises(ValueError, match="应用时机订阅的 covers 必须为非空元组"):
        EventSubscription(Moment.CONFIG_APPLIED, (), run)
    with pytest.raises(ValueError, match="启动时机订阅的 covers 必须为空元组"):
        EventSubscription(Moment.ENGINE_STARTING, (cover,), run)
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

    def run(_context: ProbeContext) -> ConnectionPlan:
        return ConnectionPlan(
            rows=(),
            channels=(),
            reuse_key=None,
            finish=lambda _outcome: PlanVerdict(),
        )

    probe = ProbeSpec(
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
        _token: str, _proxy: str | None, _platform: PlatformCode
    ) -> BaseAdapter:
        return cast(BaseAdapter, None)

    source = SourceDeclaration(title="示例平台", sections=())
    credential = CredentialSpec(
        label="凭证",
        desc="",
        invalid="认不出",
        item=ConfigRef(section="credential", key="token"),
        instance_code=lambda text, _platform: text,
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
