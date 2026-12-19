"""Replace the fight panel's attachment with a local clip for the resolved move."""

import random
from contextlib import closing
from pathlib import Path

import discord

import config

_remaining: dict[tuple[str, str], list[Path]] = {}
_last: dict[tuple[str, str], Path] = {}


def next_clip(group: str, move: str, visible: set[str]) -> Path | None:
    key = (group, move)
    queue = _remaining.setdefault(key, [])
    if not queue:
        folder = config.BASE_DIR / "assets" / "combat" / group / move
        queue.extend(sorted(folder.glob(f"{group}-{move}-*.gif")))
        random.shuffle(queue)
        if len(queue) > 1 and queue[-1] == _last.get(key):
            queue[-1], queue[0] = queue[0], queue[-1]
    if not queue:
        return None
    index = next(
        (
            i
            for i in reversed(range(len(queue)))
            if queue[i].name not in visible and queue[i] != _last.get(key)
        ),
        -1,
    )
    path = queue.pop(index)
    _last[key] = path
    return path


async def show_move(
    interaction: discord.Interaction,
    group: str,
    move: str,
    embed: discord.Embed,
    view: discord.ui.View,
) -> None:
    message = interaction.message
    previous = {item.filename for item in message.attachments} if message else set()
    path = (
        next_clip(group, move, previous)
        if interaction.app_permissions.attach_files
        else None
    )
    if path is not None:
        try:
            upload = discord.File(path)
        except OSError:
            # A queued clip may have disappeared since the last shuffle.
            await interaction.edit_original_response(
                embed=embed, view=view, attachments=[]
            )
            return
        embed.set_image(url=f"attachment://{path.name}")
        with closing(upload) as clip:
            try:
                await interaction.edit_original_response(
                    embed=embed, view=view, attachments=[clip]
                )
                return
            except discord.HTTPException:
                embed.set_image(url=None)
    await interaction.edit_original_response(embed=embed, view=view, attachments=[])
