# Changelog

本项目的所有重要更改都将记录在此文件中。
格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### ⚠️ Breaking Changes

- **会话快照撤掉摘要字段**：`SessionDTO` 与 `SessionPatchDTO` 不再带 `summary`，读写会话的件按新形状构造。

### ✨ Added

- **配置保存连通检查**：
  - `SourceDeclaration` 新增可选 `probe` 与 `probe_label`，`probe` 吃 `ConfigValues` 回一份 `ConnectionPlan`，保存配置时随平台那轮并进进度表。
  - 新增 `ConnectionPlan`、`ProbeChannel`、`ProbeRow`、`ProbeResult`、`ProbeOutcome` 与 `PlanVerdict`。
  - 进度行、每路预算、收尾裁决与提示话术都由适配器决定，`PlanVerdict` 新增 `fatal` 旗。
- **字段显隐**：新增 `FieldCondition` 与 `FieldSpec.visible_when`，按同段另一字段取值决定一行是否显示。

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
