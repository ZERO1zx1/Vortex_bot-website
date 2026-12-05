"""Anime character collection commands."""

from __future__ import annotations

import discord
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from cogs._helpers import maybe_error, send_embed
from core.exceptions import AetherError
from services.rpg.character_service import CHARACTER_BY_ID, CHARACTERS, ROLL_COST
from ui.embeds import base_embed

RARITY_LABEL = {
    "common": "⚪ Энгийн",
    "rare": "🔵 Ховор",
    "epic": "🟣 Эпик",
    "legendary": "🟡 Домогт",
}


class Characters(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    @commands.command(name="roll", aliases=["summon"])
    async def roll(self, ctx: commands.Context) -> None:
        await self._roll(ctx, free=False)

    @commands.command(name="dailyroll")
    async def dailyroll(self, ctx: commands.Context) -> None:
        await self._roll(ctx, free=True)

    async def _roll(self, ctx: commands.Context, *, free: bool) -> None:
        try:
            result = (
                await self.bot.characters.daily_roll(ctx.author.id, ctx.message.id)
                if free
                else await self.bot.characters.roll(ctx.author.id, ctx.message.id)
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        character = result.character
        embed = base_embed(
            f"{character.icon} {character.name} — {RARITY_LABEL[character.rarity]}",
            f"**{character.series}** · {'Хүслийн дүр! ' if result.wished else ''}"
            f"{'Давхардсан дүр: 40 зоос буцаав.' if result.duplicate else 'Цуглуулгад нэмэгдлээ!'}\n"
            f"Зардал: {result.cost} ⛃ · Үлдэгдэл: {result.wallet} ⛃",
        )
        await send_embed(ctx, embed)

    @commands.command(name="characters", aliases=["charlist"])
    async def characters(self, ctx: commands.Context) -> None:
        groups: dict[str, list[str]] = {}
        for character in CHARACTERS:
            groups.setdefault(character.series, []).append(
                f"`{character.id}` {character.name}"
            )
        embed = base_embed(
            "🌌 Анимэ дүрүүд", f"`a!roll` — {ROLL_COST} ⛃, 15 минут тутам"
        )
        for series, entries in groups.items():
            embed.add_field(name=series, value=" · ".join(entries), inline=False)
        await send_embed(ctx, embed)

    @commands.command(name="collection", aliases=["cards"])
    async def collection(
        self, ctx: commands.Context, member: discord.Member | None = None
    ) -> None:
        target = member or ctx.author
        entries = await self.bot.characters.collection(target.id)
        embed = base_embed(
            f"📚 {target.display_name} — цуглуулга",
            f"{len(entries)}/{len(CHARACTERS)} дүр цуглуулсан",
        )
        for character, copies in entries[:25]:
            embed.add_field(
                name=f"{character.icon} {character.name} ×{copies}",
                value=f"{character.series} · {RARITY_LABEL[character.rarity]}",
                inline=True,
            )
        if len(entries) > 25:
            embed.set_footer(text=f"Эхний 25 дүрийг харуулав · нийт {len(entries)}")
        await send_embed(ctx, embed)

    @commands.command(name="wish", aliases=["wishlist"])
    async def wish(
        self, ctx: commands.Context, character_id: str | None = None
    ) -> None:
        if character_id is None:
            wishes = await self.bot.characters.wishes(ctx.author.id)
            text = "\n".join(
                f"{character.icon} `{character.id}` {character.name}"
                for character in wishes
            )
            await send_embed(
                ctx,
                base_embed(
                    "⭐ Хүслийн жагсаалт", text or "Одоохондоо хоосон. `a!wish <ID>`"
                ),
            )
            return
        try:
            added = await self.bot.characters.wish(ctx.author.id, character_id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        character = CHARACTER_BY_ID[character_id.strip().lower()]
        await send_embed(
            ctx,
            base_embed(
                "⭐ Хүслийн жагсаалт",
                f"{character.name} {'нэмэгдлээ' if added else 'хасагдлаа'}.",
            ),
        )

    @commands.command(name="collectiontop")
    async def collectiontop(self, ctx: commands.Context) -> None:
        leaders = await self.bot.character_repo.leaders()
        text = "\n".join(
            f"{index}. <@{row['user_id']}> — {row['unique_count']} өөр дүр"
            for index, row in enumerate(leaders, 1)
        )
        await send_embed(
            ctx, base_embed("🏆 Дүр цуглуулагчид", text or "Одоохондоо хоосон.")
        )

    @commands.command(name="giftchar")
    async def giftchar(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
        character_id: str | None = None,
    ) -> None:
        if member is None or character_id is None:
            await ctx.reply(
                f"✦ Ингэж бичээрэй: `{ctx.clean_prefix}giftchar @хүн <ID>`",
                mention_author=False,
            )
            return
        if member.bot:
            await ctx.reply("✦ Ботод дүр бэлэглэх боломжгүй.", mention_author=False)
            return
        try:
            await self.bot.characters.gift(
                ctx.author.id, member.id, character_id, ctx.message.id
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        character = CHARACTER_BY_ID[character_id.strip().lower()]
        await send_embed(
            ctx,
            base_embed(
                "🎁 Дүр бэлэглэлээ",
                f"{ctx.author.mention} → {member.mention}: "
                f"{character.icon} **{character.name}**",
            ),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Characters(bot))
