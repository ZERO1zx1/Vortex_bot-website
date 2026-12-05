"""Lighthearted anime reaction commands."""

from __future__ import annotations

import random
from contextlib import closing
from pathlib import Path

import discord
from discord.ext import commands

import config


class Fun(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._queue: list[Path] = []
        self._last: Path | None = None

    def next_kill_clip(self) -> Path:
        if not self._queue:
            self._queue = sorted((config.BASE_DIR / "assets" / "fun" / "kill").glob("*.gif"))
            random.shuffle(self._queue)
            if len(self._queue) > 1 and self._queue[-1] == self._last:
                self._queue[0], self._queue[-1] = self._queue[-1], self._queue[0]
        clip = self._queue.pop()
        self._last = clip
        return clip

    @commands.command(name="kill")
    async def kill(self, ctx: commands.Context, member: discord.Member | None = None) -> None:
        if member is None:
            await ctx.reply(f"✦ Ингэж бичээрэй: `{ctx.clean_prefix}kill @хүн`", mention_author=False)
            return
        if member.id == ctx.author.id:
            await ctx.reply("✦ Өөрийгөө ониллоо!", mention_author=False)
            return
        clip = self.next_kill_clip()
        embed = discord.Embed(
            title="⚔️ Анимэ тулаан",
            description=f"{ctx.author.mention} · Саран зүсэлт → {member.mention}!",
            color=0xE74C3C,
        )
        embed.set_image(url=f"attachment://{clip.name}")
        with closing(discord.File(clip)) as file:
            await ctx.reply(embed=embed, file=file, mention_author=False,
                            allowed_mentions=discord.AllowedMentions(users=False))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
