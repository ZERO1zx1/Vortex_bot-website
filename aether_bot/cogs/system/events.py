"""System events — Chat XP, app-command error handling."""

from __future__ import annotations

import logging
import time
from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

import config
from cogs._bot_types import AetherBotProtocol
from core.event_bus import XPGained
from core.exceptions import AetherError
from ui.common.base import respond_error

log = logging.getLogger(__name__)


class SystemEvents(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]
        self.event_xp_cache: dict[int, float] = {}

    async def cog_load(self) -> None:
        self.bot.tree.on_error = self.on_app_error

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        ctx = await self.bot.get_context(message)
        if ctx.prefix is not None:
            return
        if not message.content.strip():
            return
        user_id = message.author.id
        now = time.monotonic()
        last = self.event_xp_cache.get(user_id)
        if last is not None and now - last < config.XP_MESSAGE_COOLDOWN_SEC:
            return
        self.event_xp_cache[user_id] = now
        await self.bot.event_bus.publish(
            XPGained(
                user_id=user_id,
                amount=config.XP_PER_MESSAGE,
                source="chat",
            )
        )

    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error: Any) -> None:
        if isinstance(error, commands.CheckFailure):
            if isinstance(error.__cause__, AetherError):
                await ctx.reply(error.__cause__.user_message, mention_author=False)
            return
        if isinstance(error, commands.CommandInvokeError):
            error = error.original
        if isinstance(error, AetherError):
            await ctx.reply(error.user_message, ephemeral=True)
            return
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.UserInputError) and ctx.command is not None:
            from ui.system.help_view import command_example

            usage = command_example(ctx.command.name, ctx.clean_prefix)
            await ctx.reply(f"✦ Ингэж бичээрэй: `{usage}`", mention_author=False)
            return
        log.exception("Command error", exc_info=error)
        await ctx.reply("✦ Ямар нэгэн зүйл буруугаар эргэлдлээ.", ephemeral=True)

    async def on_app_error(self, interaction: discord.Interaction, error: Any) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await respond_error(interaction, AetherError(str(error)))
            return
        if isinstance(error, app_commands.CommandInvokeError):
            error = error.original
        if isinstance(error, AetherError):
            await respond_error(interaction, error)
            return
        log.exception("App command error", exc_info=error)
        await respond_error(
            interaction, AetherError("✦ Ямар нэгэн зүйл буруугаар эргэлдлээ.")
        )

    async def shutdown(self) -> None:
        self.event_xp_cache.clear()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SystemEvents(bot))
