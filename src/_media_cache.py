"""媒体缓存落盘

- 边写边算 sha256，先写同目录临时件再改名
- 缓存名取 sha256 前 16 位，同内容跨消息跨平台同名
- 写不进抛 OSError，临时件当场清掉
"""

import hashlib
import os
import tempfile
from collections.abc import Iterable
from pathlib import Path

from ._atomic_write import discard_temp

_NAME_LENGTH = 16  # 取 sha256 十六进制前 16 位


def write_media_cache(media_dir: Path, chunks: Iterable[bytes]) -> str:
    """把字节流写进媒体缓存目录

    - 回缓存文件名，同内容已在场不重写
    - 缓存名取 sha256 前 16 位十六进制，同内容跨消息跨平台同名
    """
    media_dir.mkdir(parents=True, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(dir=media_dir, prefix=".media.", suffix=".tmp")
    try:
        digest = hashlib.sha256()
        with os.fdopen(fd, "wb") as handle:
            for chunk in chunks:
                digest.update(chunk)
                handle.write(chunk)
            handle.flush()

            # 先落到盘再改名，断电也不留半截
            os.fsync(handle.fileno())
        name = digest.hexdigest()[:_NAME_LENGTH]
        target = media_dir / name
        if target.exists():
            discard_temp(temp_name)
        else:
            os.replace(temp_name, target)
    except OSError:
        discard_temp(temp_name)
        raise
    return name
