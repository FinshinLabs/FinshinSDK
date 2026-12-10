"""发言帧、文本原子写与媒体缓存用例

- 覆盖发言帧拼装与显示名遮名
- 覆盖文本原子写落盘与覆盖
- 覆盖媒体缓存分段落盘、同名只落一次与临时件清理
"""

from pathlib import Path

from finshin_sdk import (
    bot_quote_block,
    clean_name,
    link_mark,
    media_mark,
    quote_block,
    speaker_mark,
    write_media_cache,
    write_text_atomic,
)
from finshin_sdk.domain import ContentKind
from finshin_sdk.domain.ids import UserId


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


def test_atomic_write_replaces_existing_text(tmp_path: Path) -> None:
    """原子写建好父目录，覆盖后不留临时件"""
    target = tmp_path / "nested" / "note.txt"
    write_text_atomic(target, "旧")
    write_text_atomic(target, "新")
    assert target.read_text(encoding="utf-8") == "新"
    assert sorted(item.name for item in target.parent.iterdir()) == ["note.txt"]


def test_write_media_cache_streams_digest_and_reuses_name(tmp_path: Path) -> None:
    """分段喂字节落成内容哈希名，同内容再写回同一个名字"""
    media_dir = tmp_path / "media"
    name = write_media_cache(media_dir, [b"ab", b"cd"])
    assert len(name) == 16
    assert all(char in "0123456789abcdef" for char in name)
    assert (media_dir / name).read_bytes() == b"abcd"
    assert sorted(item.name for item in media_dir.iterdir()) == [name]

    again = write_media_cache(media_dir, [b"abcd"])
    assert again == name
    assert sorted(item.name for item in media_dir.iterdir()) == [name]
