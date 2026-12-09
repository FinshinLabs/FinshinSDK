"""下载件声明

- 独立可执行工具（ffmpeg、wkhtmltopdf 等）没有 python 模块安装器，改走下载-解包-落位
- 这里只定声明形状，怎么下载落位由宿主执行
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """一件要从网络取回并落位的工具

    - archive 为空即单文件直下，非空即压缩包扩展名
    - member 是压缩包内要取的那份路径，单文件时留空
    - exe 是落位后的可执行文件名，平台后缀由宿主补
    """

    name: str
    url: str
    sha256: str
    archive: str = ""
    member: str = ""
    exe: str = ""
