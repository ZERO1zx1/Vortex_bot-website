"""Admin cog — slash-only `/admin` командууд."""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from core.checks import is_admin
from core.exceptions import AetherError
from ui.common.base import respond_error
from ui.embeds import base_embed

log = logging.getLogger(__name__)


def _embed(title: str, lines: list[tuple[str, str]]) -> discord.Embed:
    embed = base_embed(title, color=0x5865F2)
    for name, value in lines:
        embed.add_field(name=name, value=value, inline=False)
    return embed


class Admin(commands.Cog):
    admin = app_commands.Group(
        name="admin",
        description="Серверийн удирдлага",
        guild_only=True,
        default_permissions=discord.Permissions(administrator=True),
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    @admin.command(name="economy", description="Зоос өгөх, хасах эсвэл үлдэгдэл харах")
    @app_commands.choices(
        action=[
            app_commands.Choice(name="Зоос өгөх", value="grant"),
            app_commands.Choice(name="Зоос хасах", value="remove"),
            app_commands.Choice(name="Үлдэгдэл харах", value="balance"),
        ]
    )
    @is_admin()
    async def admin_economy(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        action: str,
        amount: int = 0,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            if action in {"grant", "remove"} and amount <= 0:
                raise ValueError("Зоосны дүнг эерэг бүхэл тоогоор оруулна уу")
            user = await self.bot.wallet.balance(member.id)
            if action == "grant":
                wallet = await self.bot.wallet.credit(member.id, amount, "admin_grant")
                lines = [
                    ("🧾 Action", "admin_grant"),
                    ("🧑 Target", f"<@{member.id}>"),
                    ("🪙 Amount", f"**{amount:,}** ⛃"),
                    ("👛 Wallet", f"**{wallet:,}** ⛃"),
                ]
            elif action == "remove":
                wallet = await self.bot.wallet.spend(member.id, amount, "admin_remove")
                lines = [
                    ("🧾 Action", "admin_remove"),
                    ("🧑 Target", f"<@{member.id}>"),
                    ("🪙 Amount", f"**{amount:,}** ⛃"),
                    ("👛 Wallet", f"**{wallet:,}** ⛃"),
                ]
            elif action == "balance":
                lines = [
                    ("🧑 Target", f"<@{member.id}>"),
                    ("👛 Wallet", f"**{user.wallet:,}** ⛃"),
                    ("🏦 Bank", f"**{user.bank:,}** ⛃"),
                ]
            else:
                raise ValueError("action should be grant/remove/balance")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        except ValueError as exc:
            await respond_error(interaction, AetherError(f"✦ {exc}."))
            return
        await interaction.followup.send(
            "✦ **Aether Admin: Economy**",
            embed=_embed("✦ Admin Economy", lines),
            ephemeral=False,
        )

    @admin.command(name="jail", description="Хорих, суллах эсвэл төлөв харах")
    @app_commands.choices(
        action=[
            app_commands.Choice(name="Хорих", value="imprison"),
            app_commands.Choice(name="Суллах", value="release"),
            app_commands.Choice(name="Төлөв харах", value="status"),
        ]
    )
    @is_admin()
    async def admin_jail(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        action: str,
        minutes: int | None = None,
        bail: int | None = None,
        reason: str = "admin",
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            if action == "imprison":
                result = await self.bot.jail.imprison(
                    member.id,
                    minutes=10 if minutes is None else minutes,
                    bail_cost=1000 if bail is None else bail,
                    reason=reason,
                )
                lines = [
                    ("👥 Member", f"<@{member.id}>"),
                    ("⏳ Minutes", str(result.minutes)),
                    ("💰 Bail", f"**{result.bail_cost:,}** ⛃"),
                ]
            elif action == "release":
                await self.bot.jail.release(member.id, reason="admin")
                lines = [
                    ("👥 Member", f"<@{member.id}>"),
                    ("🕊️ Status", "Released by admin."),
                ]
            elif action == "status":
                status = await self.bot.jail.status(member.id)
                lines = [
                    ("👥 Member", f"<@{member.id}>"),
                    ("⛓️ Jailed", "Yes" if status.jailed else "No"),
                    ("💰 Bail", f"**{status.bail_cost:,}** ⛃"),
                ]
            else:
                raise ValueError("action should be imprison/release/status")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        except ValueError as exc:
            await respond_error(interaction, AetherError(f"✦ {exc}."))
            return
        await interaction.followup.send(
            embed=_embed("✦ Admin Jail", lines), ephemeral=False
        )

    @admin.command(name="shop", description="Тоглогчид бараа өгөх")
    @is_admin()
    async def admin_shop(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        item_id: str,
        quantity: int = 1,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            await self.bot.shop.grant_item(member.id, item_id, quantity)
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        await interaction.followup.send(
            embed=_embed(
                "✦ Admin Shop",
                [
                    ("👥 Member", f"<@{member.id}>"),
                    ("🎁 Item", f"`{item_id}`"),
                    ("📦 Quantity", str(quantity)),
                ],
            ),
            ephemeral=False,
        )

    @admin.command(name="skill", description="Чадварын оноо болон чадварыг удирдах")
    @app_commands.choices(
        action=[
            app_commands.Choice(name="Чадварын оноо өгөх", value="grant_sp"),
            app_commands.Choice(name="Чадвар шинэчлэх", value="reset"),
        ]
    )
    @is_admin()
    async def admin_skill(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        action: str,
        amount: int = 1,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            if action == "grant_sp":
                if amount < 1:
                    raise ValueError("Чадварын оноо 1-ээс багагүй байна")
                await self.bot.user_repo.get_or_create(member.id)
                sp = await self.bot.user_repo.grant_skill_points(member.id, amount)
                lines = [
                    ("👥 Member", f"<@{member.id}>"),
                    ("✨ SP", f"+{amount} (total {sp})"),
                ]
            elif action == "reset":
                result = await self.bot.skills.reset(member.id)
                lines = [
                    ("👥 Member", f"<@{member.id}>"),
                    ("🔄 Reset", f"refunded {result.refunded_points} SP"),
                ]
            else:
                raise ValueError("action should be grant_sp/reset")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        except ValueError as exc:
            await respond_error(interaction, AetherError(f"✦ {exc}."))
            return
        await interaction.followup.send(
            embed=_embed("✦ Admin Skill", lines), ephemeral=False
        )

    @admin.command(name="config", description="Серверийн тохиргоог өөрчлөх")
    @app_commands.choices(
        key=[
            app_commands.Choice(name="Командын угтвар", value="prefix"),
            app_commands.Choice(name="Шилжүүлгийн татвар", value="tax"),
            app_commands.Choice(name="Бүртгэлийн суваг", value="log_channel"),
        ]
    )
    @is_admin()
    async def admin_config(
        self,
        interaction: discord.Interaction,
        key: str,
        value: str,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        if interaction.guild is None:
            await respond_error(interaction, AetherError("✦ Guild контекст байхгүй."))
            return
        guild_id = interaction.guild.id
        key = key.lower()
        try:
            if key == "prefix":
                await self.bot.guild_repo.set_prefix(guild_id, value)
                lines = [("Командын угтвар", f"`{value.strip()}`")]
            elif key == "tax":
                percent = float(value.strip().removesuffix("%"))
                if not 0 <= percent <= 50:
                    raise ValueError("Татвар 0–50 хувь байна.")
                await self.bot.guild_repo.set_tax(guild_id, percent / 100)
                lines = [("Шилжүүлгийн татвар", f"{percent:g}%")]
            elif key == "log_channel":
                raw = value.strip().removeprefix("<#").removesuffix(">")
                channel = (
                    interaction.guild.get_channel(int(raw)) if raw.isdecimal() else None
                )
                if channel is None and raw.lower() not in {"off", "none"}:
                    raise ValueError(
                        "Энэ серверийн сувгийг сонгоно уу. Салгах бол `off` гэж бичнэ."
                    )
                await self.bot.guild_repo.set_log_channel(
                    guild_id, channel.id if channel else None
                )
                lines = [
                    ("Бүртгэлийн суваг", channel.mention if channel else "Салгасан")
                ]
            else:
                raise ValueError("Угтвар, татвар эсвэл бүртгэлийн суваг сонгоно уу.")
        except ValueError as exc:
            await respond_error(
                interaction,
                AetherError(
                    "Татварыг 0–50 хүртэлх тоогоор өгнө үү."
                    if key == "tax"
                    else str(exc)
                ),
            )
            return
        await interaction.followup.send(
            embed=_embed("✦ Admin Config", lines), ephemeral=False
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Admin(bot))
