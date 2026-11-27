"""平台装配结果

- 定义宿主收拢适配器与插件运行件的数据形状
"""

from collections.abc import Sequence
from dataclasses import dataclass

from .contracts import BackgroundLoop, BaseAdapter, PluginManifestDTO, QueuedAction


@dataclass(frozen=True, slots=True)
class PlatformAssembly:
    """一个平台装配出来的件

    - 适配器交运行时托管，运行件与报告交装配层登记
    - 报告行每项是 (插件清单, 失败异常)，成功那项异常记 None
    """

    adapter: BaseAdapter
    report: Sequence[tuple[PluginManifestDTO, Exception | None]]
    background_loops: tuple[BackgroundLoop, ...]
    queued_actions: tuple[QueuedAction, ...]
