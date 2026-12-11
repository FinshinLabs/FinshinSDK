"""迁移契约

- 定义迁移实例协议与配置、文件、库结构变更形状
- 按登记表交入的顺序加载版本包
- 版本串先过安全字符与路径检查再拼路径，不合规即抛
"""

from __future__ import annotations

import importlib.util
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Literal, Protocol

# 版本串只许字母数字、点、下划线与连字符，拦截路径分隔与控制字符
_VERSION_CHARS = re.compile(r"[0-9A-Za-z._-]+")

# 点号目录不能按包名导入，非标识符字符一律换成下划线
_MODULE_UNSAFE = re.compile(r"[^0-9A-Za-z_]")


class MigrationInstance(Protocol):
    """一份实例上迁移脚本可动的东西

    - 只交宿主版本脚本，经本实例读写文档与自描述文件
    - 插件配置与库结构只交计划条目（MigrationPlan／DbPlan），不收实例，也不收连接
    """

    root: Path
    document: dict[str, Any]

    def read_profile(self) -> dict[str, Any]:
        """读自描述文件

        - 文件不在或读不出都交空表
        """
        ...

    def write_profile(self, fields: Mapping[str, Any]) -> None:
        """合并顶层字段写回自描述文件

        - 写前留 `.bak`，已有则保留首次那份
        """
        ...

    def write_plugin_state(self, enabled: Sequence[str], catalog: str) -> None:
        """写自描述文件的插件状态块

        - 块已在时保持原样
        """
        ...


@dataclass(frozen=True, slots=True)
class ConfigAddress:
    """来源块里的段与键位置"""

    source: str
    section: str | None = None
    key: str | None = None


@dataclass(frozen=True, slots=True)
class ConfigChange:
    """配置项的改名、删除与增补声明"""

    before: ConfigAddress | None
    after: ConfigAddress | None
    value: Any = None
    requires_present: tuple[str, ...] = ()
    requires_absent: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PathChange:
    """文件或空目录的搬移与删除声明"""

    before: str | None
    after: str | None


MigrationPlan = tuple[ConfigChange | PathChange, ...]


@dataclass(frozen=True, slots=True)
class DbTarget:
    """库里的表、列或索引地址

    - 表名只在 kind 为 column 时填
    """

    kind: Literal["table", "column", "index"]
    name: str
    table: str | None = None


@dataclass(frozen=True, slots=True)
class DbChange:
    """一条删除库结构对象的声明"""

    target: DbTarget


DbPlan = tuple[DbChange, ...]


def load_version_modules(
    package: ModuleType,
    versions: Sequence[str],
) -> tuple[ModuleType, ...]:
    """按交入顺序把版本目录接成包并执行门面

    - `versions` 的次序就是加载次序
    - 版本串先过安全字符与路径检查，不合规即抛
    - 目录缺失或缺版本门面 `__init__.py` 即抛
    """
    roots = list(getattr(package, "__path__", ()))
    if not roots:
        raise ValueError("迁移包没有目录")
    sys.modules.setdefault(package.__name__, package)
    base = Path(roots[0]).resolve()
    loaded: list[ModuleType] = []
    for version in versions:
        folder = _version_folder(base, version)
        loaded.append(_load_package(package.__name__, version, folder))
    return tuple(loaded)


def _version_folder(base: Path, version: object) -> Path:
    """校验版本串与路径后交出版本目录"""
    # 类型与字符先拦，后面拼路径才安全
    if not isinstance(version, str) or not _VERSION_CHARS.fullmatch(version):
        raise ValueError(f"迁移版本串含不安全字符：{version!r}")

    # 点号版本目录里单点与双点会指向上级目录
    if version in (".", ".."):
        raise ValueError(f"迁移版本串不能是单点或双点：{version!r}")
    folder = base / version

    # 字符已净，解析后仍需落在迁移根这一层
    if folder.resolve().parent != base:
        raise ValueError(f"迁移版本串越出迁移根：{version!r}")
    if not folder.is_dir() or not (folder / "__init__.py").is_file():
        raise ImportError(f"迁移版本目录读不出：{version}")
    return folder


def _load_package(package_name: str, version: str, folder: Path) -> ModuleType:
    """把点号版本目录接成包并执行门面"""
    module_name = f"{package_name}._v{_MODULE_UNSAFE.sub('_', version)}"
    cached = sys.modules.get(module_name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(
        module_name,
        folder / "__init__.py",
        submodule_search_locations=[str(folder)],
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"迁移目录无法加载：{version}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    return module
