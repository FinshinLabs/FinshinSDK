# 接口包

[![主仓 FinshinImpact](https://img.shields.io/badge/主仓-FinshinImpact-blue.svg)](https://github.com/FinshinLabs/FinshinImpact)

插件与适配器共用的那一包：契约、领域词表、数据形状、异常族与公共件。本体与外部件同时读这一份，依赖与区间见仓根的 `pyproject.toml`。

## 从哪取

- 契约：`finshin_sdk.contracts` 的 `BasePlugin`、`PluginContract`、`MessageRoute`、`TaskItem` 一类。
- 配置与身份：配置值类型取 `finshin_sdk.domain.config`，身份码取 `finshin_sdk.domain.ids`。
- 迁移计划：`finshin_sdk.migration` 的 `ConfigChange` 与 `PathChange`。
- 日志、断链上报、授权名单、网络、任务队列等取用口：`finshin_sdk` 门面。

各接口怎么用、哪些由宿主注入，见 [插件开发](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/development-plugin.md)。对外放什么、不放什么见 [分层职责](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/coding-style.md#分层职责)。

## 开发

接口包位于主仓的 `finshin/sdk/`，源码在 `src/`。

| 分发名 | 导入包名 |
| --- | --- |
| `finshin-sdk` | `finshin_sdk` |

修改源码后，在主仓根目录重装接口包并运行测例：

```powershell
.venv\Scripts\uv.exe sync --all-packages --reinstall-package finshin-sdk
.venv\Scripts\python.exe -m pytest finshin/sdk/tests -q

# 主仓和帮助插件已适配该版本时，再验证两边的调用
.venv\Scripts\python.exe -m pytest devtools/tests/test_core_public_pieces.py finshin/bundled/help/tests/test_command_bind.py
```

本仓自带用例，门面代发由主仓用例覆盖，命令绑定由帮助插件用例覆盖，全量口径见 [测试](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/testing.md)。

[挂载与更新子仓](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/development.md#挂载子仓) · [分层职责](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/coding-style.md#分层职责) · [插件开发](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/development-plugin.md) · [代码规范](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/coding-style.md) · [规范扫描器](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/style-checker.md)
