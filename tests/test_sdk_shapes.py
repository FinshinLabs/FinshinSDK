"""宿主绑定、覆盖规则与版本加载契约用例

- 覆盖处理上下文的引用规则
- 覆盖订阅与探测覆盖项的声明校验
- 覆盖宿主成品路径、授权、网络、任务队列与消息库注入插座
- 覆盖主人占位替换
- 覆盖迁移版本模块加载顺序与非法版本拒绝
"""

import asyncio
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any, TypeVar, cast

import pytest

from finshin_sdk import (
    OWNER_PLACEHOLDER,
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
    BaseClient,
    BasePlugin,
    ConnectionPlan,
    ConnectionPlanSpec,
    EventSubscription,
    FieldSpec,
    HandlerContext,
    InteractionPort,
    MessageStore,
    Moment,
    MomentEvent,
    PlanContext,
    PlanVerdict,
    PluginContract,
    PluginDeclaration,
    PluginManifestDTO,
    SectionSpec,
    SourceConfig,
    SourceDeclaration,
    TaskItem,
    covers_hit,
)
from finshin_sdk.domain import ChatScope
from finshin_sdk.domain.config import ConfigRef
from finshin_sdk.domain.ids import (
    ContainerCode,
    MessageId,
    PlatformCode,
    PrincipalKey,
    SourceCode,
    UserId,
)
from finshin_sdk.dto import (
    ContentDTO,
    InboundEventDTO,
    MessageRefDTO,
    OutboundPayloadDTO,
    PrincipalDTO,
    StoredMessageDTO,
    TaskDTO,
)
from finshin_sdk.migration import load_version_modules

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


def test_source_declaration_keeps_plan_spec_order() -> None:
    """来源声明按给出顺序保存多条探测件"""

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
    second = ConnectionPlanSpec(run=run, covers=())
    ordered = _declared_source((probe, second))
    assert ordered.plan_specs == (probe, second)
    assert _declared_source().plan_specs == ()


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


def test_inject_owner_replaces_only_with_owner() -> None:
    """主人占位符按主人 id 替换，主人为空或正文没有占位即原样交出"""
    assert OWNER_PLACEHOLDER == "{OWNER_ID}"
    text = f"主人是{OWNER_PLACEHOLDER}"
    assert inject_owner(text, "456") == "主人是456"
    assert inject_owner(text, "  ") == text
    assert inject_owner("没有占位", "456") == "没有占位"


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
