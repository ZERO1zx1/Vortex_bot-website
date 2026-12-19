import hashlib
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import discord
import pytest

import config
from ui.games.combat_media import show_move


@pytest.mark.parametrize("group", ["duel", "boss"])
@pytest.mark.parametrize("move", ["attack", "defend", "skill"])
async def test_move_replaces_previous_clip(group: str, move: str) -> None:
    async def check_upload(*, embed, attachments, view):
        (clip,) = attachments
        assert clip.fp.read(3) == b"GIF"
        assert f"/{group}/{move}/{group}-{move}-" in str(clip.fp.name)
        assert embed.image.url == f"attachment://{clip.filename}"

    interaction = SimpleNamespace(
        message=SimpleNamespace(attachments=[SimpleNamespace(filename="previous.gif")]),
        app_permissions=discord.Permissions(attach_files=True),
        edit_original_response=AsyncMock(side_effect=check_upload),
    )
    await show_move(
        cast(discord.Interaction, interaction),
        group,
        move,
        discord.Embed(),
        discord.ui.View(),
    )
    interaction.edit_original_response.assert_awaited_once()


@pytest.mark.parametrize("group", ["boss", "duel"])
@pytest.mark.parametrize("move", ["attack", "defend", "skill"])
def test_full_cycle_before_repeat(group, move, monkeypatch):
    from ui.games import combat_media

    monkeypatch.setattr(combat_media, "_remaining", {})
    monkeypatch.setattr(combat_media, "_last", {})
    count = 20
    clips = [combat_media.next_clip(group, move, set()) for _ in range(2 * count)]
    assert len(set(clips[:count])) == len(set(clips[count:])) == count
    assert clips[count - 1] != clips[count]


def test_combat_library_is_unique():
    root = config.BASE_DIR / "assets" / "combat"
    clips = list(root.rglob("*.gif"))
    assert len(clips) == 120
    assert len({hashlib.sha256(path.read_bytes()).digest() for path in clips}) == 120


async def test_missing_queued_clip_still_updates_panel(monkeypatch, tmp_path):
    from ui.games import combat_media

    monkeypatch.setattr(combat_media, "next_clip", lambda *_: tmp_path / "gone.gif")
    interaction = SimpleNamespace(
        message=None,
        app_permissions=discord.Permissions(attach_files=True),
        edit_original_response=AsyncMock(),
    )
    embed, view = discord.Embed(), discord.ui.View()
    await show_move(
        cast(discord.Interaction, interaction), "boss", "attack", embed, view
    )
    interaction.edit_original_response.assert_awaited_once_with(
        embed=embed, view=view, attachments=[]
    )
    assert embed.image.url is None
