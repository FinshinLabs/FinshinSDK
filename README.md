# 接口包

[![主仓 FinshinImpact](https://img.shields.io/badge/主仓-FinshinImpact-blue.svg)](https://github.com/FinshinLabs/FinshinImpact)

插件与适配器共用的那一包：契约基类与网络客户端协议、领域词表、数据形状、异常族、命令绑定、命令匹配、权限守卫与分步输入、插件声明档位，外加发言帧、异常兜底、指纹、原子写与主人占位填充。日志、断链上报、授权名单、宿主成品路径、启用插件清单、网络、任务队列与报错文案由宿主装配时注入。本体与外部件同时读这一份，依赖与区间见仓根的 `pyproject.toml`。

## 放在哪儿

本仓不单独开发：clone 进主仓的 `finshin/sdk`，改动在那棵目录里做，代码在 `src` 那一层。挂载与更新的步骤见 [挂载子仓](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/development.md#挂载子仓)。

## 跑法

改过 `src/` 后先按 [挂载子仓](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/development.md#挂载子仓) 重装接口包，再跑下面的命令。不重装会读到 `.venv` 里的旧包。第二条命令要求主仓已按同一版接口包改接。

```powershell
# 在主仓根执行
python -m pytest finshin/sdk/tests -q
python -m pytest devtools/tests/test_public_pieces.py finshin/bundled/help/tests/test_command_bind.py
```

本仓自带用例，门面代发由主仓用例覆盖，命令绑定由帮助插件用例覆盖，全量口径见 [测试](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/testing.md)。

## 对外边界与规范

插件与适配器从 `finshin_sdk.contracts` 取契约。配置值类型与身份码仍从 `finshin_sdk.domain.config`、`finshin_sdk.domain.ids` 取。`PlanContext` 收来源当前值、来源身份码、凭证与宿主交来的系统代理。适配器按来源自己的代理配置项与宿主交来的系统代理排路，不新增探测方法。

```python
from finshin_sdk.contracts import BasePlugin, PluginContract, SourceDeclaration


class DemoPlugin(BasePlugin):
    def contract(self) -> PluginContract:
        return PluginContract(source=SourceDeclaration(title="示例", sections=()))
```

- 对外放什么、不放什么见 [分层职责](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/coding-style.md#分层职责)。
- 构建、tag 与 release 附件见 [子仓供件](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/release-workflow.md#子仓供件)。
- 写法与检查见 [代码规范](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/coding-style.md) 与 [规范扫描器](https://github.com/FinshinLabs/FinshinImpact/blob/main/docs/style-checker.md)，本仓不另立一套规范。
