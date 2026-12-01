"""发言帧、异常兜底、指纹与原子写用例

- 覆盖发言帧拼装与显示名遮名
- 覆盖文本与行清单指纹
- 覆盖原子写落盘与覆盖
- 覆盖异常兜底的同步、协程与重抛
"""

import asyncio
import hashlib
from pathlib import Path
from typing import Any, cast

import pytest

from finshin_sdk import (
    bot_quote_block,
    clean_name,
    guard,
    lines_digest,
    link_mark,
    media_mark,
    quote_block,
    speaker_mark,
    text_digest,
    write_bytes_atomic,
    write_text_atomic,
)
from finshin_sdk.domain import ContentKind
from finshin_sdk.domain.ids import UserId
from finshin_sdk.exceptions import PluginError


def test_speaker_and_quote_frames_share_one_shape() -> None:
    """标注与引用同形，没有引用文字即整块省略"""
    assert speaker_mark(UserId("123"), "小明") == "[小明|123]"
    assert speaker_mark(UserId("123"), "") == "[123]"

    assert quote_block(UserId("123"), "小明", "原话") == "（引用 [小明|123]：原话）"
    assert quote_block(UserId("123"), "小明", "") == ""
    assert bot_quote_block("上句") == "（引用 [assistant]：上句）"
    assert bot_quote_block("") == ""


def test_clean_name_keeps_letters_and_masks_mark_words() -> None:
    """名称留字母数字与间隔符，命中标记词即遮成星号"""
    assert clean_name("小 明\n二") == "小 明 二"
    assert clean_name("a·b-c'd") == "a·b-c'd"
    assert clean_name("甲!乙") == "甲乙"
    assert clean_name("助手图片") == "助手*"
    assert clean_name("图片media") == "*media"
    assert clean_name("引用") == ""
    assert clean_name("引 用") == ""


def test_media_and_link_marks_use_known_labels() -> None:
    """媒体按种类取标签，词表外的种类与网址各有占位"""
    assert media_mark(ContentKind.PHOTO) == "[图片]"
    assert media_mark(ContentKind.VIDEO) == "[视频]"
    assert media_mark(ContentKind.TEXT) == "[媒体]"
    assert media_mark(ContentKind.UNKNOWN) == "[媒体]"
    assert link_mark() == "[链接]"


def test_digest_takes_sha256_of_utf8_text() -> None:
    """文本按 UTF-8 取指纹，行清单按换行符连接后取指纹"""
    assert text_digest("") == hashlib.sha256(b"").hexdigest()
    assert text_digest("鱼神") == hashlib.sha256("鱼神".encode()).hexdigest()
    assert lines_digest(["甲", "乙"]) == text_digest("甲\n乙")
    assert lines_digest([]) == text_digest("")


def test_atomic_write_replaces_existing_text(tmp_path: Path) -> None:
    """原子写建好父目录，覆盖后不留临时件"""
    target = tmp_path / "nested" / "note.txt"
    write_text_atomic(target, "旧")
    write_text_atomic(target, "新")
    assert target.read_text(encoding="utf-8") == "新"
    assert sorted(item.name for item in target.parent.iterdir()) == ["note.txt"]


def test_atomic_write_keeps_bytes_payload(tmp_path: Path) -> None:
    """原子写字节原样落盘"""
    target = tmp_path / "blob.bin"
    write_bytes_atomic(target, b"\x00\x01")
    assert target.read_bytes() == b"\x00\x01"


def test_guard_reports_and_swallows_family_errors() -> None:
    """本族异常接住后交代一次即完，返回值退回空"""
    seen: list[tuple[str, str]] = []

    @guard("读配置", lambda exc, stage: seen.append((stage, type(exc).__name__)))
    def read() -> None:
        raise PluginError()

    assert read() is None
    assert seen == [("读配置", "PluginError")]


def test_guard_stage_can_follow_arguments() -> None:
    """步骤名可按本次实参现算"""
    seen: list[str] = []

    @guard(lambda name: f"读{name}", lambda exc, stage: seen.append(stage))
    def read(name: str) -> None:
        raise PluginError()

    read("配置")
    assert seen == ["读配置"]


def test_guard_keeps_foreign_errors_by_default() -> None:
    """表外异常默认不接住，反馈也不触发"""
    seen: list[str] = []

    @guard("写盘", lambda exc, stage: seen.append(stage))
    def write() -> None:
        raise ValueError("表外")

    with pytest.raises(ValueError, match="表外"):
        write()
    assert seen == []


def test_guard_can_catch_all_and_reraise() -> None:
    """表外异常按点名接住，交代完仍继续上抛"""
    seen: list[str] = []

    @guard("写盘", lambda exc, stage: seen.append(stage), catch_all=True, reraise=True)
    def write() -> None:
        raise ValueError("满了")

    with pytest.raises(ValueError, match="满了"):
        write()
    assert seen == ["写盘"]


def test_guard_wraps_coroutines() -> None:
    """协程函数同样被兜住，接住后交回空"""
    seen: list[str] = []

    @guard("查询", lambda exc, stage: seen.append(stage))
    async def query() -> None:
        raise PluginError()

    assert asyncio.run(cast(Any, query())) is None
    assert seen == ["查询"]
