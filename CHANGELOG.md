# Changelog

本项目的所有重要更改都将记录在此文件中。
格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

---

## [0.4.0] - 2026-12-15

### ⚠️ Breaking Changes

- **公开面改名与契约入口**：
  - `AdapterManifestDTO.requires_sdk` 改 `sdk_requires`。
  - `CommandTaken.owner` 改 `claimant`。
  - `CredentialSpec.identity` 改 `instance_code`。
  - `ProbeRow` 改 `PlanRow`。
  - 插件与适配器改从 `finshin_sdk.contracts` 取契约，`PluginManifestDTO` 与 `RouterBuilder` 同迁。
  - `finshin_sdk`、`finshin_sdk.domain`、`finshin_sdk.domain.config` 与 `finshin_sdk.dto` 撤掉同名代发。
- **插件入口与能力契约**：
  - `BasePlugin.contract()` 返回 `PluginContract`，配置来源、路由、常驻循环、动作与订阅一次交齐，五个分方法删除。
  - `BasePlugin` 改为抽象类，入口必须实现 `contract()`。
  - 装载只认 `[project].name` 与包内固定 `entry.py`（类 `Plugin`）、`declaration.py`（常量 `DECLARATION`）。
  - 入口模块名改由 `PLUGIN_ENTRY_MODULE` 交出。
  - `PLUGIN_ENTRY_GROUP`、`PLUGIN_DECLARATION_GROUP`、`PLUGIN_ENTRY_ATTR`、`AdapterManifestKeys`、`ADAPTER_MANIFEST_TABLE`、`PLUGIN_NAME_PREFIX` 与 `PluginFileName` 从公开面删除。
- **探测计划支持多条**：
  - `SourceDeclaration` 删除 `probe` 与 `probe_label`，改为 `plan_specs` 按顺序保存多条 `ConnectionPlanSpec(run, covers)`。
  - 宿主保存配置时只跑 `covers` 命中项，覆盖项须属于来源声明字段。
  - `PlanContext` 收 `data`、`source`、`credential`、`system_proxy`，适配器不新增探测方法。
- **时机事件统一形状**：
  - `Moment` 提供 `ENGINE_STARTING`、`ENGINE_STOPPING` 与 `CONFIG_APPLIED`，启动在轮询前触发，停机在引擎退出前触发，配置应用后当场触发。
  - 插件来源保存后当场触发，适配器来源重启后触发。
  - `MomentEvent` 只带时机与平台能力，`EventSubscription(moment, covers, run)` 按配置项交集接收变化。
  - 启停两时机无条件运行且覆盖项为空元组，插件构造时校验覆盖项属于来源声明字段。
  - `PlatformAssembly.platform_moments` 删除，时机订阅改由插件交。
- **适配器装配与凭证面收口**：
  - `AdapterParts` 只留 `source`、`assemble`、`engine_preload` 与 `credential`，`title`、`sections`、`plan_for` 删除。
  - `assemble(view, platform, media_dir)` 改吃配置视图，宿主不再手塞 token 与代理。
  - `CredentialSpec` 由单 `item` 改为 `section` 与 `fields: tuple[CredentialField, ...]`，每格交 `CredentialField(key, label, desc, invalid)`。
  - `instance_code` 改收「键名→值」表。
- **外发方法合一**：
  - `reply` 与 `answer` 删除，改由 `send(content, *, quote=False)` 按 `quote` 决定是否引用。
  - `respond(content)` 在群聊自动引用，其余直接发。
  - `HandlerContext.mention_fragment`、`InteractionPort.mention_fragment` 与 `send_message` 的 `mention` 参数删除，入站 `is_mention_bot` 保留。
- **媒体取回改按需**：
  - `MediaEntryDTO` 删除 `file_id` 与 `slot`，只留种类、缓存路径、字节数、所在消息 id 与附文，位置由条目次序表达。
  - `InteractionPort.fetch_media(ref)` 为抽象方法，外部适配器要补实现。
  - 入站不下载，调用时取该消息的全部媒体。
- **宿主注入面收口**：
  - `HostServices` 新增 `message_store`，`bind_host_services` 一次绑齐日志、主人、授权、清单、网络、任务队列、消息库、报错、断链与字体路径。
  - `HostServices.grants` 与 `BundledTools.grants` 由实例改为 `Callable[[], Awaitable[...]]`，`bind_access` 第二参收取值函数。
  - `GrantRepository` 只留 `finshin_sdk.contracts` 一个协议。
- **入站事件时间字段删除**：`InboundEventDTO.created_at` 删除，适配器的构造与读取要跟着改。
- **迁移契约独立成包**：
  - 迁移契约从 `finshin_sdk.contracts` 移到 `finshin_sdk.migration`，`contracts` 不再代发，旧名不留别名。
  - `FillConfig`、`MoveConfig`、`DropConfig` 删除，改由 `ConfigChange(before, after, value, requires_present, requires_absent)` 表达。
  - `ConfigAddress.section` 与 `key` 改可空，新增 `PathChange`、`DbTarget`、`DbChange`、`DbPlan` 与 `MigrationPlan`。
  - 插件配置与库结构改交计划，不收实例与连接。
  - 新包交出 `MigrationInstance` 协议（`read_profile`、`write_profile`、`write_plugin_state`）与 `load_version_modules(package, versions)`。
  - 版本按 `VERSIONS` 登记顺序加载并检查安全字符与路径。
- **下载件声明收成三项**：
  - `ToolSpec` 删除 `url`、`sha256`、`archive` 与 `exe`，只留 `name`、`path` 与 `member`。
  - `path` 是 GitHub 仓内相对路径，末段后缀定解包方式，落位名取 `name`。
  - `PluginDeclaration` 新增 `tools`，供无模块安装器的独立工具在启动结算时下载落位。

### ✨ Added

- **公开工具与日志器**：
  - 根门面新增 `BaseLogger`，按来源名转调 `log`，未绑实现时与 `log` 同样抛错。
  - 新增发言帧 `speaker_mark`、`quote_block`、`bot_quote_block`、`clean_name`、`media_mark`、`link_mark` 与 `KIND_LABELS`。
  - 新增文本原子写 `write_text_atomic`。
- **插件接收配置视图**：
  - `BasePlugin.bind_config(view)` 让插件在取契约与重绑时接收当前来源 `SourceConfig(source, owner_id, data_dir)`。
  - `SourceConfig` 按 `ConfigRef(section, key)` 读配置值与文件正文。
  - `FieldSpec.template` 非空即文件型项，支持读当前正文、读上次生效正文（`read_applied`）、读模板与写正文。
  - 新增只读项 `EFFECTIVE_PROXY_ITEM`，空串即直连。
- **覆盖项判定**：新增 `covers_hit(covers, changed)` 按配置项交集判命中，`ConnectionPlanSpec.covers` 用 `ConfigRef` 指回配置项。
- **插件身份、声明与加载记录**：
  - 根门面新增 `PROJECT_NAME_PATTERN` 与 `BUNDLED_KIND`，认 `finshin-bundled-*`，宿主按 `project.name` 解析出种类与短名。
  - `BasePlugin` 公开 `declaration` 类上注解，宿主实例化后注入。
  - `PluginDeclaration` 新增 `priority`（默认 `PluginPriority.NORMAL`），`PluginClaim` 新增 `bundled`（默认 `False`）。
  - 领域词表新增 `is_priority_allowed`，非内置件只许常规档。
  - `PluginManifestDTO` 新增 `version`（已装插件的发行版本，源码插件留空）、`entry` 与 `bundled`，后两项有默认值，旧调用不改也能构造。
- **网络插座与异常族**：
  - 根门面新增 `bind_network` 与 `network_client`，`contracts` 新增 `BaseClient`（`post_json`、`stream_post`、`get_content`）。
  - `exceptions` 新增 `NetworkError` 及 `RequestTimeoutError`、`ConnectionFailedError`、`HTTPStatusError`、`HTTPBodyError` 四子类。
  - `HTTPStatusError` 的原因文案由抛出方经 `cause` 注入。
  - 另新增 `ConfigError`、`ConfigPathMissingError` 与 `ConfigAttrError`。
- **授权名单注入插座**：
  - 根门面新增 `bind_access`、`owner_id` 与 `is_admin`。
  - `contracts` 新增 `GrantAdmin` 与 `GrantRepository` 协议，实现由宿主装配时注入。
  - 写操作随 `BundledTools` 只下发给本体随包插件。
- **任务队列注入插座**：
  - 根门面新增 `bind_task_queue` 与 `task_queue`，`contracts` 新增 `TaskItem` 与 `TaskQueue` 协议（入队、查长度、释放、未完成清单与判死）。
  - `TaskItem` 去 `container_key`，串行键按 `f"{principal_key}.{kind}"` 现拼，`TaskQueue.size` 收串行键。
- **其余注入插座**：
  - 根门面新增 `bind_describe`、`describe_error`、`font_file`、`bind_plugin_catalog` 与 `plugin_catalog`。
  - 新增 `OWNER_PLACEHOLDER` 与 `inject_owner`，主人为空时正文原样交出。
- **插件读宿主消息**：根门面新增 `message_store` 与 `bind_message_store`，`contracts` 新增 `MessageStore.fetch_message`，`dto` 新增 `StoredMessageDTO`。
- **媒体缓存与引用媒体**：
  - 根门面新增 `write_media_cache`，按内容摘要前 16 位命名，同一份字节只落一次。
  - `InboundEventDTO` 新增 `reply_media`，按被引消息的媒体条目给元组。
- **命令匹配与权限守卫**：根门面新增 `CommandMatch`、`role_of` 与 `require_role`，守卫只收档位，拒绝文案统一由接口包提供。
- **分步输入**：
  - 根门面新增 `StepFlow` 与 `handle_command`，按命令声明绑定输入。
  - 卡表随实例自带，按主体身份存卡，构造不再收流程名。

### 🔧 Changed

- **发行名单**：`SDK_DISTRIBUTION` 由包名派生，与 `pyproject.toml` 的 `[project].name` 同值。

---

## [0.3.0] - 2026-11-26

### ⚠️ Breaking Changes

- **插件声明与装载面收口**：
  - `plugin.toml` 撤销，插件名与依赖取项目声明的 `pyproject.toml`。
  - 标题、说明、资源与帮助改由插件目录的 `_declaration.py` 交出。
  - `PluginFileName.MANIFEST`、`ManifestKey`、`HelpKey`、`MANIFEST_FIELDS`、`HelpFlagDTO`、`HelpCommandDTO`、`HelpSectionDTO` 删除，`ADAPTER_DECLARATION_FILE` 改名 `PROJECT_MANIFEST_FILE`。
  - `ADAPTERS_PKG`、`PLUGINS_PKG`、`INSTALLED_PLUGINS_NAME`、`INSTALLED_PLUGINS_PKG` 与 `PluginFileName.STATE` 删除，随包插件树名、外部插件挂载点与适配器装载根归本体。
- **门面导出范围收窄**：
  - `BasePlugin`、`MessageRoute`、`BackgroundLoop`、`QueuedAction`、`PlatformMoment` 与 `MomentSubscription` 不再由 `finshin_sdk` 根代发，改从 `finshin_sdk.domain` 取。
  - 配置结构（`ConfigPath`、`ConfigPathKey`、`ConfigValue`、`FieldCondition`、`FieldSpec`、`SectionSpec`、`SourceDeclaration`）改从 `finshin_sdk.domain.config` 取。
  - 标识类型（`ChatId`、`ContainerCode`、`MessageId`、`PlatformCode`、`PrincipalKey`、`ProfileKey`、`SessionKey`、`SourceCode`、`TaskKey` 与 `UserId`）改从 `finshin_sdk.domain.ids` 取。
  - `finshin_sdk` 根门面、`domain`、`domain.config`、`dto` 与 `exceptions` 不再声明 `__all__`，导入即出口，`import *` 取到模块内全部公开名。
- **平台与标识面收口**：
  - `Platform` 删除，适配器与插件改自交 `PlatformCode` 与 `SourceCode`。
  - 实例身份码改用 `ProfileKey`，`make_profile_code` / `platform_of_profile` 换成 `make_profile_key` / `platform_of_key`。
  - `ConfigPath` 的串出口只留 `dotted`（来源、段、键三段，返回 `ConfigPathKey`），删 `__str__`、`KEY_SEP` 与 `FieldKey`。
  - `PrincipalDTO`、`MessageRefDTO`、`SessionDTO`、`TaskDTO` 的联合键属性统一叫 `dotted`，`TaskRequestDTO` 补同名出口。
  - `TaskId`、`ContainerKey` 改名 `TaskKey`、`ContainerCode`，`MsgReferenceDTO` 改名 `MessageRefDTO`。
- **配置词表撤出接口包**：
  - `ConfigKey`、`ConfigSection`、`SECTIONS_BY_PLATFORM` 与 `ProxyMode` 删除，段名与键名改由本体与插件自持。
  - `ConfigSnapshot` 改名 `ConfigValues`。
- **随包名单、档位与状态键撤出**：
  - `BUNDLED_PLUGIN_PRIORITY`、`is_enabled`、`resolve_claims` 与 `StateKey` 删除，随包名单、加载档位、在场判定、命令名抢占与实例状态键归本体。
  - `CommandPriority` 改名 `PluginPriority`，`AdapterManifestKey` 改名 `AdapterManifestKeys`，`ADAPTER_MANIFEST_FIELDS` 改名 `ADAPTER_MANIFEST_TABLE`。
  - `ArgsValue` 改名 `FlagValue`，`AdapterFieldSpec` 与 `ManifestFieldSpec` 撤出公开名。
- **适配器入口件六件**：
  - 新增 `sections`、`plan_for` 与 `credential`，`plan_for` 改关键字可调用，`credential` 新增 `item`。
  - 旧单通道探测交口撤销，进度行状态收成 `RowStatus`。
- **会话快照撤掉摘要字段**：`SessionDTO` 与 `SessionPatchDTO` 不再带 `summary`，读写会话的件按新形状构造。
- **异常族收窄**：`TelegramServerError` 改名 `ServerUnreachableError`，`DirectTimeoutError`、`TokenError`、`TokenFormatError` 与代理异常族搬回平台适配器。
- **平台专属名回适配器**：`MediaGroupId` 从接口包移到 Telegram 适配器，`MessageKey` 暂不对外。

### ✨ Added

- **插件声明形状**：新增 `PluginDeclaration`、`SectionHelp`、`CommandHelp` 与 `FlagHelp`，插件在 `_declaration.py` 里交出标题、说明、资源与帮助菜单。
- **插件运行期异常基类**：新增 `PluginError`，外部插件的运行期错误统一挂它下面。
- **配置保存连通检查**：
  - `SourceDeclaration` 新增可选 `probe` 与 `probe_label`，`probe` 吃 `ConfigValues` 回一份 `ConnectionPlan`，保存配置时随平台那轮并进进度表。
  - 新增 `ConnectionPlan`、`ProbeChannel`、`ProbeRow`、`ProbeResult`、`ProbeOutcome` 与 `PlanVerdict`。
  - 进度行、每路预算、收尾裁决与提示话术都由适配器决定，`PlanVerdict` 新增 `fatal` 旗。
- **字段显隐**：新增 `FieldCondition` 与 `FieldSpec.visible_when`，按同段另一字段取值决定一行是否显示。

### 🔧 Changed

- **门面再导出显式标注**：根门面、`domain`、`domain.config`、`dto` 与 `exceptions` 的代发名改为显式再导出，类型检查器从门面取名字不再报未导出。

---

## [0.2.0] - 2026-11-19

### ⚠️ Breaking Changes

- **适配器入口件多交平台显示名**：
  - `AdapterParts` 改为四件一起交，新增 `title` 为本平台显示名，供配置窗左列使用。
  - 只交三件的旧形状在装载时直接报错。
- **配置声明收紧**：
  - `SectionSpec` 必带 `title`，`FieldSpec` 必带 `label` 与 `desc`，按旧形状构造会因缺必填参数报错。
  - `ConfigGroup` 与 `SectionSpec.group` 撤销，大类改由配置来源身份定，仍交 `group=` 的旧写法构造即报错。
- **模型段成员名跟着段名改**：`ConfigSection.AI = "ai"` 换成 `ConfigSection.MODEL = "model"`，配置文件的段表名也从 `ai` 变成 `model`。
- **配置项身份换成带来源的对象**：`ConfigPath` 由点分字符串改为装来源、段、键三段的冻结对象，`ConfigKey.path` 多收一个来源参数，`FieldSpec.path` 撤销，按点分原串判身份的代码要改成取对象。

### ✨ Added

- **插件入口可交配置来源声明**：`BasePlugin.source_declaration` 交出带标题与段组的 `SourceDeclaration`，段组为空即不配置，配置窗左列用它的标题。

---

## [0.1.0] - 2026-11-15

### ✨ Added

- **接口包**：`finshin-sdk` 交出插件与适配器共用的契约基类、领域词表、数据形状、异常族与命令绑定。
- **插件声明字段分两处**：清单文件放名字、显示名、说明、资源与命令段，本插件独有的库取同目录 `pyproject.toml` 的 `[project].dependencies`。
- **版本号单源**：版本号写在 `pyproject.toml`，门面从包元数据取它。
