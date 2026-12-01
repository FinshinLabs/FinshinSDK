"""指纹计算

- 文本与行清单两种口径各一个出口
- 行清单按换行符连接后取指纹
"""

import hashlib
from collections.abc import Sequence

# 行清单指纹的行连接符，改它等于换一份账
_LINES_JOIN = "\n"


def text_digest(text: str) -> str:
    """算一段文本的指纹"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def lines_digest(lines: Sequence[str]) -> str:
    """算行清单的指纹

    - 行序参与取值
    """
    return text_digest(_LINES_JOIN.join(lines))
