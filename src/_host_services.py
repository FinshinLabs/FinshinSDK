"""宿主注入件整包

- 宿主一次交齐日志、授权、清单、网络、任务队列、消息库、报错文案、断链与字体路径
- 整包由装配侧交齐，各公开件由此摊开绑上，重复绑定以最后一次为准，插件只走公开件
- 断链两路只供宿主自用，插件拿不到
"""

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ._access import bind_access
from ._catalog import bind_plugin_catalog
from ._describe import bind_describe
from ._font import bind_font_file
from ._link import bind_link_report
from ._log import LogLevel, bind_logger
from ._message_store import bind_message_store
from ._network import bind_network
from ._task_queue import bind_task_queue
from .contracts import (
    BaseClient,
    GrantRepository,
    MessageStore,
    PluginManifestDTO,
    TaskQueue,
)


@dataclass(frozen=True, slots=True)
class HostServices:
    """宿主交给接口包的整包注入件

    - 日志是一路回调，断链失败与恢复各一路，只归宿主
    - 清单是一支现值函数，每次调用由宿主决定读盘还是取内存
    - 授权是一支异步取值函数，连库后才建仓储
    - 字体路径只有一只，别的成品路径插件按自己的运行数据目录拼
    """

    logger: Callable[[str, LogLevel, str, BaseException | None], None]
    owner_of: Callable[[], str]
    grants: Callable[[], Awaitable[GrantRepository]]
    catalog: Callable[[], Sequence[PluginManifestDTO]]
    network: BaseClient
    task_queue: TaskQueue
    message_store: MessageStore
    describe: Callable[[BaseException], str]
    on_link_failure: Callable[[str, BaseException, str | None], None]
    on_link_recovery: Callable[[], None]
    font_file: Path


def bind_host_services(services: HostServices) -> None:
    """把整包注入件摊到各公开件上，重复绑定以最后一次为准"""
    bind_logger(services.logger)
    bind_access(services.owner_of, services.grants)
    bind_plugin_catalog(services.catalog)
    bind_network(services.network)
    bind_task_queue(services.task_queue)
    bind_message_store(services.message_store)
    bind_describe(services.describe)
    bind_link_report(services.on_link_failure, services.on_link_recovery)
    bind_font_file(services.font_file)
