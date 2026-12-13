"""Local anime reaction commands with a separate GIF rotation per action."""

from __future__ import annotations

import random
from contextlib import closing
from pathlib import Path

import discord
from discord.ext import commands

import config

REACTION_TEXT = {
    "kill": "⚔️ тулаанд дуудав",
    "hug": "🤗 тэврэв",
    "pat": "🌸 толгойг нь илэв",
    "slap": "💥 алгадав",
    "punch": "👊 цохив",
    "kiss": "💋 үнсэв",
    "cuddle": "💞 эрхлүүлэв",
    "blush": "😊 ичингүйрэв",
    "cry": "😢 уйлав",
    "dance": "💃 бүжиглэв",
    "smile": "🙂 инээмсэглэв",
    "smug": "😏 маадгар харав",
    "wave": "👋 даллав",
    "scared": "😱 айв",
    "sleep": "😴 унтав",
    "stare": "👀 ширтэв",
    "bite": "🦷 хазав",
    "mad": "😠 уурлав",
    "pout": "😤 цорвойв",
    "wink": "😉 нүдээ ирмэв",
}
TARGET_ACTIONS = {
    "kill",
    "hug",
    "pat",
    "slap",
    "punch",
    "kiss",
    "cuddle",
    "wave",
    "stare",
    "bite",
    "wink",
}


def reaction(action: str) -> commands.Command:
    async def invoke(
        self: Fun, ctx: commands.Context, member: discord.Member | None = None
    ) -> None:
        await self._react(ctx, action, member)

    # discord.py detects Cog methods from __qualname__. Factory-created callbacks
    # otherwise leave ctx in the parsed user arguments and reject bare commands.
    invoke.__name__ = action
    invoke.__qualname__ = f"Fun.{action}"
    return commands.command(name=action)(invoke)


class Fun(commands.Cog):
    kill = reaction("kill")
    hug = reaction("hug")
    pat = reaction("pat")
    slap = reaction("slap")
    punch = reaction("punch")
    kiss = reaction("kiss")
    cuddle = reaction("cuddle")
    blush = reaction("blush")
    cry = reaction("cry")
    dance = reaction("dance")
    smile = reaction("smile")
    smug = reaction("smug")
    wave = reaction("wave")
    scared = reaction("scared")
    sleep = reaction("sleep")
    stare = reaction("stare")
    bite = reaction("bite")
    mad = reaction("mad")
    pout = reaction("pout")
    wink = reaction("wink")

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._queues: dict[str, list[Path]] = {}
        self._last: dict[str, Path] = {}

    def next_clip(self, action: str) -> Path:
        if action not in REACTION_TEXT:
            raise ValueError(f"Unknown reaction: {action}")
        queue = self._queues.setdefault(action, [])
        if not queue:
            queue.extend(
                sorted((config.BASE_DIR / "assets" / "fun" / action).glob("*.gif"))
            )
            if not queue:
                raise FileNotFoundError(f"No GIFs for {action}")
            random.shuffle(queue)
            if len(queue) > 1 and queue[-1] == self._last.get(action):
                queue[0], queue[-1] = queue[-1], queue[0]
        clip = queue.pop()
        self._last[action] = clip
        return clip

    def next_kill_clip(self) -> Path:
        return self.next_clip("kill")

    async def _react(
        self, ctx: commands.Context, action: str, member: discord.Member | None
    ) -> None:
        if action in TARGET_ACTIONS and member is None:
            await ctx.reply(
                f"✦ Ингэж бичээрэй: `{ctx.clean_prefix}{action} @хүн`",
                mention_author=False,
            )
            return
        if (
            member is not None
            and member.id == ctx.author.id
            and action in TARGET_ACTIONS
        ):
            await ctx.reply("✦ Өөрийгөө ониллоо!", mention_author=False)
            return
        try:
            clip = self.next_clip(action)
        except FileNotFoundError:
            await ctx.reply("✦ Энэ үйлдлийн GIF түр олдсонгүй.", mention_author=False)
            return
        target = f" → {member.mention}" if member else ""
        embed = discord.Embed(
            title="✦ Анимэ reaction",
            description=f"{ctx.author.mention}{target} · {REACTION_TEXT[action]}!",
            color=0xBA8CE8,
        )
        embed.set_image(url=f"attachment://{clip.name}")
        with closing(discord.File(clip)) as file:
            await ctx.reply(
                embed=embed,
                file=file,
                mention_author=False,
                allowed_mentions=discord.AllowedMentions(users=False),
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
