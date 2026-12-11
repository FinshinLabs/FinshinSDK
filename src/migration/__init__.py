"""迁移契约门面

- 代发迁移实例协议
- 代发配置地址与配置、文件、库结构的变更形状
- 代发迁移计划类型与版本加载入口
"""

from ._migration import (
    ConfigAddress as ConfigAddress,
    ConfigChange as ConfigChange,
    DbChange as DbChange,
    DbPlan as DbPlan,
    DbTarget as DbTarget,
    MigrationInstance as MigrationInstance,
    MigrationPlan as MigrationPlan,
    PathChange as PathChange,
    load_version_modules as load_version_modules,
)
