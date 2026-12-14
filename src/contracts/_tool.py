"""下载件声明

- 独立可执行工具（ffmpeg、wkhtmltopdf 等）没有 python 模块安装器，改走下载-解包-落位
- 这里只定声明形状，怎么下载落位由宿主执行
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """一件要从 GitHub 取回并落位的工具

    - name 是工具名与落位文件名，Windows 由宿主补 `.exe`
    - path 是 Release 下载路径，形状为「owner/repo/releases/download/tag/file」
    - path 末段后缀是 `.zip`、`.tar.gz`、`.tgz` 或 `.tar` 即压缩包，此时 member 必填
    - member 是压缩包内要取的路径，单文件时留空
    """

    name: str
    path: str
    member: str = ""
