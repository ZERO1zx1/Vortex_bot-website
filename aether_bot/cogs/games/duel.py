"""Games Duel cog — a!duel @user <бооцоо>."""

from __future__ import annotations

import discord
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from cogs._helpers import maybe_error, send_view
from core.checks import not_jailed
from core.exceptions import AetherError
from ui.embeds import duel_embed
from ui.games.duel_view import DuelView


class Duel(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    @commands.command(name="duel", aliases=["d"])
    @not_jailed()
    async def duel(
        self,
        ctx: commands.Context,
        member: discord.Member | None = None,
        bet: str = "100",
    ) -> None:
        try:
            if member is None:
                state = self.bot.duel.train(ctx.author.id, ctx.me.id)
                opponent = "Неон сэлэмчин"
            elif member.bot:
                raise AetherError(
                    f"Ганцаараа бэлтгэл хийх бол `{ctx.clean_prefix}duel` гэж бичээрэй."
                )
            else:
                state = await self.bot.duel.challenge(ctx.author.id, member.id, bet)
                opponent = member.display_name
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        view = DuelView(
            state,
            self.bot.duel,
            ctx.author.display_name,
            opponent,
        )
        await send_view(
            ctx,
            embed=duel_embed(state, ctx.author.display_name, opponent),
            view=view,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Duel(bot))
