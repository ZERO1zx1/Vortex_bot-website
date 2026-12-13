"""Admin cog — health, metrics, config, maintenance, audit (slash commands)."""

from __future__ import annotations

import logging
import os
import platform
import sys
import time
from datetime import UTC, datetime

import discord
from discord import app_commands
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from core.checks import is_admin
from core.exceptions import AetherError
from core.rate_limiter import RateLimiter
from ui.common.base import respond_error
from ui.embeds import base_embed, format_number

log = logging.getLogger(__name__)


def _embed(title: str, lines: list[tuple[str, str]]) -> discord.Embed:
    embed = base_embed(title, color=0x5865F2)
    for name, value in lines:
        embed.add_field(name=name, value=value, inline=False)
    return embed


class AdminGroup(app_commands.Group):
    """Admin command group."""

    def __init__(self, bot: AetherBotProtocol) -> None:
        super().__init__(
            name="admin",
            description="Admin-only commands for observability and configuration",
            default_permissions=discord.Permissions(administrator=True),
        )
        self.bot = bot
        self._start_time = time.monotonic()

    # ─── /admin health ───────────────────────────────────────────────────────
    @app_commands.command(name="health", description="Bot health check")
    async def health(self, interaction: discord.Interaction) -> None:
        """Comprehensive health check: bot, database, latency, memory."""
        await interaction.response.defer(ephemeral=False, thinking=True)
        started = time.monotonic()

        # Database health
        db_status = "unknown"
        db_latency_ms = -1
        try:
            db_start = time.monotonic()
            await self.bot.db.fetchval("SELECT 1")
            db_latency_ms = int((time.monotonic() - db_start) * 1000)
            db_status = "healthy" if db_latency_ms < 500 else "degraded"
        except Exception as exc:
            db_status = f"error: {exc}"
            log.exception("Health check DB error")

        # Rate limiter
        limiter: RateLimiter | None = getattr(self.bot, "limiters", {}).get("http")
        rate_status = "active" if limiter else "inactive"

        # Memory
        process = __import__("psutil").Process(os.getpid())
        mem_mb = process.memory_info().rss / 1024 / 1024

        # Uptime
        uptime_sec = time.monotonic() - self._start_time
        uptime_str = self._format_uptime(uptime_sec)

        # Total checks
        total_latency = int((time.monotonic() - started) * 1000)

        embed = base_embed(
            "🏥 Aether Health Check",
            f"Overall: **{db_status}** · Uptime: {uptime_str}",
            color=0x2ECC71 if db_status == "healthy" else 0xFF4757,
        )

        embed.add_field(
            name="🤖 Bot",
            value=(
                f"Latency: **{round(self.bot.latency * 1000)} ms**\n"
                f"Guilds: **{len(self.bot.guilds)}**\n"
                f"Users: **{len(self.bot.users)}**\n"
                f"Python: {sys.version.split()[0]}\n"
                f"discord.py: {discord.__version__}"
            ),
            inline=True,
        )

        pool = getattr(self.bot.db, "_pool", None)
        embed.add_field(
            name="🗄️ Database",
            value=(
                f"Status: **{db_status}**\n"
                f"Latency: **{db_latency_ms} ms**\n"
                f"Pool: **{pool.get_size()}/{pool.get_max_size()}**"
                if pool
                else "Not connected"
            ),
            inline=True,
        )

        embed.add_field(
            name="📊 System",
            value=(
                f"Memory: **{mem_mb:.1f} MB**\n"
                f"CPU: **{process.cpu_percent()}%**\n"
                f"Threads: **{process.num_threads()}**\n"
                f"OS: {platform.system()} {platform.release()}"
            ),
            inline=True,
        )

        embed.add_field(
            name="🛡️ Rate Limiter",
            value=f"Status: **{rate_status}**\nTotal check: **{total_latency} ms**",
            inline=True,
        )

        embed.set_footer(
            text=f"✦ Aether System • {datetime.now(UTC).strftime('%H:%M:%S UTC')}"
        )
        await interaction.followup.send(embed=embed, ephemeral=False)

    # ─── /admin metrics ──────────────────────────────────────────────────────
    @app_commands.command(name="metrics", description="Command usage metrics")
    async def metrics(self, interaction: discord.Interaction) -> None:
        """Show command usage counters."""
        embed = base_embed(
            "📈 Aether Metrics",
            "Command usage statistics (since restart)",
            color=0x00E5FF,
        )

        cmd_count = len(self.bot.commands)
        slash_count = len(self.bot.tree.get_commands())

        embed.add_field(
            name="📋 Commands",
            value=f"Prefix: **{cmd_count}**\nSlash: **{slash_count}**",
            inline=True,
        )

        try:
            user_count = await self.bot.db.fetchval("SELECT COUNT(*) FROM users")
            tx_count = await self.bot.db.fetchval("SELECT COUNT(*) FROM transactions")
            combat_count = await self.bot.db.fetchval(
                "SELECT COUNT(*) FROM combat_sessions"
            )
            embed.add_field(
                name="🗄️ Database",
                value=f"Users: **{format_number(user_count)}**\n"
                f"Transactions: **{format_number(tx_count)}**\n"
                f"Combat sessions: **{format_number(combat_count)}**",
                inline=True,
            )
        except Exception:  # noqa: BLE001
            embed.add_field(name="🗄️ Database", value="Unavailable", inline=True)

        embed.set_footer(text="✦ Aether System • Metrics reset on restart")
        await interaction.response.send_message(embed=embed, ephemeral=False)

    # ─── /admin config ───────────────────────────────────────────────────────
    @app_commands.command(name="config", description="View/change bot configuration")
    @app_commands.describe(
        key="Config key (daily_reward, work_cooldown, casino_edge, etc.)",
        value="New value (omit to view current)",
    )
    async def config(
        self,
        interaction: discord.Interaction,
        key: str | None = None,
        value: str | None = None,
    ) -> None:
        """View or change gameplay configuration."""
        import config as cfg

        if key is None:
            embed = base_embed(
                "⚙️ Aether Configuration",
                "Gameplay settings (read-only at runtime; change via env)",
                color=0x5865F2,
            )
            settings = [
                ("Daily Base Reward", cfg.DAILY_BASE_REWARD),
                ("Daily Level Bonus", cfg.DAILY_LEVEL_BONUS),
                ("Daily Streak Max %", f"{cfg.DAILY_STREAK_MAX_PCT * 100:.0f}%"),
                ("Work Cooldown", f"{cfg.WORK_COOLDOWN_SEC // 60} min"),
                ("Rob Cooldown", f"{cfg.ROB_COOLDOWN_SEC // 60} min"),
                ("Rob Base Success", f"{cfg.ROB_BASE_SUCCESS * 100:.0f}%"),
                ("Rob Max Steal", f"{cfg.ROB_MAX_STEAL_PCT * 100:.0f}%"),
                ("Crime Cooldown", f"{cfg.CRIME_COOLDOWN_SEC // 60} min"),
                ("Casino House Edge", f"{cfg.CASINO_HOUSE_EDGE * 100:.0f}%"),
                ("Casino Min/Max Bet", f"{cfg.CASINO_MIN_BET}–{cfg.CASINO_MAX_BET}"),
                ("Duel Min/Max Bet", f"{cfg.DUEL_MIN_BET}–{cfg.DUEL_MAX_BET}"),
                ("Adventure Cooldown", f"{cfg.ADVENTURE_COOLDOWN_SEC // 60} min"),
                ("Boss Cooldown", f"{cfg.BOSS_COOLDOWN_SEC // 60} min"),
                ("XP per Message", cfg.XP_PER_MESSAGE),
                ("Max Level", cfg.MAX_LEVEL),
                ("Starting Wallet", cfg.STARTING_WALLET),
                ("Transfer Limits", f"{cfg.TRANSFER_MIN}–{cfg.TRANSFER_MAX}"),
            ]
            for name, val in settings:
                embed.add_field(name=name, value=f"`{val}`", inline=True)
            embed.set_footer(text="✦ Aether System • Change via .env and restart")
            await interaction.response.send_message(embed=embed, ephemeral=False)
            return

        if key and value is None:
            val = getattr(cfg, key.upper(), None)
            if val is None:
                await interaction.response.send_message(
                    f"✦ Unknown config key: `{key}`", ephemeral=True
                )
                return
            await interaction.response.send_message(
                f"🔧 **{key}** = `{val}`", ephemeral=False
            )
            return

        if key and value is not None:
            await interaction.response.send_message(
                "⚠️ Runtime config changes not persisted. "
                "Edit `.env` and restart for permanent changes.",
                ephemeral=True,
            )

    # ─── /admin maintenance ──────────────────────────────────────────────────
    @app_commands.command(name="maintenance", description="Toggle maintenance mode")
    @app_commands.describe(
        enable="Enable or disable maintenance mode",
        message="Message shown to users during maintenance",
    )
    async def maintenance(
        self,
        interaction: discord.Interaction,
        enable: bool,
        message: str = "Bot is under maintenance. Please try again later.",
    ) -> None:
        """Enable/disable maintenance mode (read-only for users)."""
        self.bot.maintenance_mode = enable
        self.bot.maintenance_message = message if enable else None

        embed = base_embed(
            "🔧 Maintenance Mode",
            f"Maintenance mode **{'ENABLED' if enable else 'DISABLED'}**",
            color=0xFF4757 if enable else 0x2ECC71,
        )
        if enable:
            embed.add_field(name="Message", value=message, inline=False)
        embed.set_footer(
            text="✦ Aether System • Prefix commands blocked for non-admins"
        )
        await interaction.response.send_message(embed=embed, ephemeral=False)

    # ─── /admin audit ────────────────────────────────────────────────────────
    @app_commands.command(name="audit", description="View recent admin actions")
    @app_commands.describe(limit="Number of entries (max 50)")
    async def audit(self, interaction: discord.Interaction, limit: int = 20) -> None:
        """Show recent admin audit log entries."""
        limit = min(max(1, limit), 50)

        try:
            rows = await self.bot.db.fetchall(
                "SELECT action, actor_id, target_id, detail, created_at "
                "FROM admin_audit_log ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        except Exception:  # noqa: BLE001
            rows = []

        embed = base_embed(
            "📋 Admin Audit Log",
            f"Last {len(rows)} admin actions",
            color=0x8A2BE2,
        )

        if not rows:
            embed.description = "No audit entries found."
        else:
            lines = []
            for row in rows:
                actor = f"<@{row['actor_id']}>"
                target = f"<@{row['target_id']}>" if row["target_id"] else "—"
                time_str = (
                    row["created_at"].strftime("%m-%d %H:%M")
                    if row["created_at"]
                    else "?"
                )
                lines.append(
                    f"`{time_str}` **{row['action']}** · {actor} → {target} · {row['detail'][:50]}"
                )
            embed.description = "\n".join(lines)

        await interaction.response.send_message(embed=embed, ephemeral=False)

    # ─── /admin reload ───────────────────────────────────────────────────────
    @app_commands.command(name="reload", description="Reload a cog")
    @app_commands.describe(cog="Cog name (e.g., cogs.system.help)")
    async def reload(self, interaction: discord.Interaction, cog: str) -> None:
        """Hot-reload a cog."""
        try:
            await self.bot.reload_extension(cog)
            await interaction.response.send_message(
                f"✅ Reloaded `{cog}`", ephemeral=False
            )
        except Exception as exc:
            log.exception("Cog reload failed")
            await interaction.response.send_message(
                f"❌ Failed to reload `{cog}`: {exc}", ephemeral=True
            )

    # ─── /admin economy (legacy) ─────────────────────────────────────────────
    @app_commands.command(
        name="economy", description="Зоос өгөх, хасах эсвэл үлдэгдэл харах"
    )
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

    # ─── /admin jail (legacy) ────────────────────────────────────────────────
    @app_commands.command(name="jail", description="Хорих, суллах эсвэл төлөв харах")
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
        minutes: int = 10,
        bail: int = 500,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            if action == "imprison":
                await self.bot.jail.imprison(member.id, minutes=minutes, bail_cost=bail)
                lines = [
                    ("🧾 Action", "admin_imprison"),
                    ("🧑 Target", f"<@{member.id}>"),
                    ("⏱️ Minutes", str(minutes)),
                    ("💰 Bail", f"{bail:,} ⛃"),
                ]
            elif action == "release":
                await self.bot.jail.release(member.id)
                lines = [
                    ("🧾 Action", "admin_release"),
                    ("🧑 Target", f"<@{member.id}>"),
                ]
            elif action == "status":
                status = await self.bot.jail.status(member.id)
                lines = [
                    ("🧑 Target", f"<@{member.id}>"),
                    ("⛓️ Jailed", "Yes" if status.jailed else "No"),
                    (
                        "⏳ Remaining",
                        f"{status.remaining_sec}s" if status.jailed else "N/A",
                    ),
                ]
            else:
                raise ValueError("action should be imprison/release/status")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        await interaction.followup.send(
            "✦ **Aether Admin: Jail**",
            embed=_embed("✦ Admin Jail", lines),
            ephemeral=False,
        )

    # ─── /admin shop (legacy) ────────────────────────────────────────────────
    @app_commands.command(name="shop", description="Дэлгүүр тохируулах")
    @app_commands.choices(
        action=[
            app_commands.Choice(name="Бараа нэмэх", value="add_item"),
            app_commands.Choice(name="Бараа устгах", value="remove_item"),
            app_commands.Choice(name="Үнийн жагсаалт", value="list"),
        ]
    )
    @is_admin()
    async def admin_shop(
        self,
        interaction: discord.Interaction,
        action: str,
        item_id: str | None = None,
        price: int | None = None,
    ) -> None:
        await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            if action == "add_item":
                if not item_id or price is None:
                    raise ValueError("item_id and price required")
                from repositories.shop_repo import ShopItemRow

                item = ShopItemRow(
                    item_id=item_id,
                    name=item_id,
                    category="misc",
                    price=price,
                    description="Added by admin",
                    effect_type="none",
                    effect_value=0.0,
                    duration_sec=0,
                    icon="✦",
                )
                await self.bot.shop_repo.upsert_item(item)
                lines = [
                    ("🧾 Action", "add_item"),
                    ("🆔 Item ID", item_id),
                    ("💰 Price", f"{price:,}"),
                ]
            elif action == "remove_item":
                if not item_id:
                    raise ValueError("item_id required")
                await self.bot.shop_repo.delete_item(item_id)
                lines = [("🧾 Action", "remove_item"), ("🆔 Item ID", item_id)]
            elif action == "list":
                items = await self.bot.shop_repo.list_items()
                lines = [
                    (
                        "🛒 Items",
                        "\n".join(f"{i.item_id}: {i.price}" for i in items[:10]),
                    )
                ]
            else:
                raise ValueError("action should be add_item/remove_item/list")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        except ValueError as exc:
            await respond_error(interaction, AetherError(f"✦ {exc}."))
            return
        await interaction.followup.send(
            "✦ **Aether Admin: Shop**",
            embed=_embed("✦ Admin Shop", lines),
            ephemeral=False,
        )

    # ─── /admin skill (legacy) ───────────────────────────────────────────────
    @app_commands.command(name="skill", description="Чадвар тохируулах")
    @app_commands.choices(
        action=[
            app_commands.Choice(name="SP өгөх", value="grant_sp"),
            app_commands.Choice(name="Түвшин тохируулах", value="set_level"),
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
                sp = await self.bot.user_repo.grant_skill_points(member.id, amount)
                lines = [
                    ("🧾 Action", "grant_sp"),
                    ("🧑 Target", f"<@{member.id}>"),
                    ("✨ Amount", str(amount)),
                    ("📊 New SP", str(sp)),
                ]
            elif action == "set_level":
                user = await self.bot.user_repo.get_or_create(member.id)
                await self.bot.user_repo.set_level_xp(member.id, amount, user.xp)
                lines = [
                    ("🧾 Action", "set_level"),
                    ("🧑 Target", f"<@{member.id}>"),
                    ("⚡ New Level", str(amount)),
                ]
            else:
                raise ValueError("action should be grant_sp/set_level")
        except AetherError as exc:
            await respond_error(interaction, exc)
            return
        await interaction.followup.send(
            "✦ **Aether Admin: Skill**",
            embed=_embed("✦ Admin Skill", lines),
            ephemeral=False,
        )

    @staticmethod
    def _format_uptime(seconds: float) -> str:
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        parts = []
        if days:
            parts.append(f"{days}d")
        if hours:
            parts.append(f"{hours}h")
        if minutes:
            parts.append(f"{minutes}m")
        parts.append(f"{secs}s")
        return " ".join(parts)


class Admin(commands.Cog):
    """Admin cog wrapper to register the AdminGroup."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    async def cog_load(self) -> None:
        self.bot.tree.add_command(AdminGroup(self.bot))  # type: ignore[arg-type]


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Admin(bot))
