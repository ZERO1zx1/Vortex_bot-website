from __future__ import annotations

import hashlib
from unittest.mock import Mock

import config
from cogs.system.fun import REACTION_TEXT, Fun


def test_every_reaction_has_20_distinct_local_gifs() -> None:
    assert len(REACTION_TEXT) == 20
    for action in REACTION_TEXT:
        clips = sorted((config.BASE_DIR / "assets" / "fun" / action).glob("*.gif"))
        assert len(clips) == 20, action
        assert all(path.stat().st_size < 8 * 1024 * 1024 for path in clips)


def test_asset_gifs_have_header_trailer_and_unique_content() -> None:
    seen: set[bytes] = set()
    for path in (config.BASE_DIR / "assets").rglob("*.gif"):
        data = path.read_bytes()
        assert data[:6] in (b"GIF87a", b"GIF89a"), path
        assert data.endswith(b";"), f"Missing GIF trailer: {path}"
        digest = hashlib.sha256(data).digest()
        assert digest not in seen, path
        seen.add(digest)


def test_each_reaction_plays_each_clip_once_per_cycle() -> None:
    fun = Fun(Mock())
    for action in REACTION_TEXT:
        first = [fun.next_clip(action) for _ in range(20)]
        second = [fun.next_clip(action) for _ in range(20)]
        assert len(set(first)) == len(set(second)) == 20
        assert first[-1] != second[0]
        assert set(first) == set(second)


def test_reaction_commands_do_not_parse_context_as_user_argument() -> None:
    for action in REACTION_TEXT:
        command = getattr(Fun, action)
        assert list(command.params) == ["member"]
