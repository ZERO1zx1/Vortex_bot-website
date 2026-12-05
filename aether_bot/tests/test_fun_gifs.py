from __future__ import annotations

import hashlib
from unittest.mock import Mock

import config
from cogs.system.fun import Fun


def test_kill_has_20_distinct_local_gifs() -> None:
    clips = sorted((config.BASE_DIR / "assets" / "fun" / "kill").glob("*.gif"))
    assert len(clips) == 20
    all_gifs = list((config.BASE_DIR / "assets").rglob("*.gif"))
    assert len({hashlib.sha256(path.read_bytes()).digest() for path in all_gifs}) == len(all_gifs)
    assert all(path.stat().st_size < 8 * 1024 * 1024 for path in clips)


def test_kill_plays_each_clip_once_per_cycle() -> None:
    fun = Fun(Mock())
    first = [fun.next_kill_clip() for _ in range(20)]
    second = [fun.next_kill_clip() for _ in range(20)]
    assert len(set(first)) == len(set(second)) == 20
    assert first[-1] != second[0]
    assert set(first) == set(second)
