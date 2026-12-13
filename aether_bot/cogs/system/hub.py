"""Player Hub — a!menu, a!dashboard (interactive)."""

from __future__ import annotations

import discord
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from cogs._helpers import maybe_error, send_embed, send_view
from core.exceptions import AetherError
from repositories.cooldown_repo import CooldownRepository
from services.rpg.world_service import CLASS_BY_ID, REGION_BY_ID
from ui.common.base import AetherView
from ui.embeds import (
    base_embed,
    format_number,
    progress_bar,
)
from utils.time_utils import humanize_seconds

# Color palette: Midnight navy, Aether violet, Electric blue, Astral gold
MIDNIGHT_NAVY = 0x0D1117
AETHER_VIOLET = 0x8A2BE2
ELECTRIC_BLUE = 0x00E5FF
ASTRAL_GOLD = 0xFFD700


class Hub(commands.Cog):
    """Player hub commands: menu, dashboard."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    # ─── a!menu ──────────────────────────────────────────────────────────────
    @commands.command(name="menu", aliases=["m", "hub", "холбоо"])
    async def menu(self, ctx: commands.Context) -> None:
        """Main hub: overview of all Aether systems."""
        embed = base_embed(
            "✦ AETHER MENU",
            "Сайн уу! Доорх системүүдээс сонгоно уу.",
            color=MIDNIGHT_NAVY,
        )
        embed.add_field(
            name="🌌 **Дүр ба Аялал**",
            value="`a!start` — Class сонгож эхлэх\n"
            "`a!character` — Таны дүр\n"
            "`a!world` — Газрын зураг\n"
            "`a!travel` — Бүс солих\n"
            "`a!explore` — Судалгаа\n"
            "`a!npc` — NPC хамтрах",
            inline=True,
        )
        embed.add_field(
            name="⚔️ **Тулаан**",
            value="`a!fight` — PvE тулаан\n"
            "`a!enemies` — Бүсийн дайсан\n"
            "`a!challenge` — PvP урих\n"
            "`a!combat` — Идэвхтэй тулаан\n"
            "`a!boss` — Босс тулаан\n"
            "`a!adventure` — Данж",
            inline=True,
        )
        embed.add_field(
            name="💠 **Эдийн Засаг**",
            value="`a!balance` — Хэтэвч/Банк\n"
            "`a!daily` — Өдрийн шагнал\n"
            "`a!work` — Ажил\n"
            "`a!crime` — Эрсдэлтэй даалгавар\n"
            "`a!shop` / `a!inventory` — Худалдаа\n"
            "`a!transfer` — Мөнгө илгээх",
            inline=True,
        )
        embed.add_field(
            name="🌟 **Хөгжил**",
            value="`a!skills` — Чадварын мод\n"
            "`a!upgrade` — Түвшин нэмэх\n"
            "`a!activate` — Active skill\n"
            "`a!profession` — Мэргэжил\n"
            "`a!gather` / `a!craft` — Боловсруулах",
            inline=True,
        )
        embed.add_field(
            name="🎴 **Цуглуулга**",
            value="`a!roll` — Дүр сугалах\n"
            "`a!collection` — Цуглуулга\n"
            "`a!wish` — Хүслийн жагсаалт\n"
            "`a!giftchar` — Бэлэглэх\n"
            "`a!journal` — Амжилт/Статистик",
            inline=True,
        )
        embed.add_field(
            name="🏰 **Хамтын Ажиллагаа**",
            value="`a!guild` — Гилд үүсгэх/үйлчлэх\n"
            "`a!party` — Баг байгуулах\n"
            "`a!raid` — Дайралт\n"
            "`a!friends` — Найзууд\n"
            "`a!trade` — Аюулгүй солилцоо",
            inline=True,
        )
        embed.add_field(
            name="🔧 **Систем**",
            value="`a!help` — Дэлгэрэнгүй тусламж\n"
            "`a!status` — Таны хурдан төлөв\n"
            "`a!dashboard` — Интерактив самбар\n"
            "`a!cooldowns` — Бүх cooldown\n"
            "`a!settings` — Guild тохиргоо\n"
            "`a!ping` — Хариу цэг",
            inline=True,
        )
        embed.set_footer(text="✦ Aether System • a!help <category> дэлгэрэнгүй")
        await send_embed(ctx, embed)

    # ─── a!status ────────────────────────────────────────────────────────────
    @commands.command(name="status", aliases=["st", "тулхуур", "байдал"])
    async def status(self, ctx: commands.Context) -> None:
        """Quick status: level, XP, wallet, active effects, cooldowns."""
        user_id = ctx.author.id
        try:
            user = await self.bot.wallet.balance(user_id)
            mods = await self.bot.skills.get_modifiers(user_id)
            progress = await self.bot.levels.progress(user_id)
            profile = await self.bot.world.profile(user_id)
            cooldowns_repo: CooldownRepository = self.bot.cooldowns
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return

        # Build active effects list
        effects: list[str] = []
        if mods.shield_active:
            effects.append("🛡️ **Aether Shield** — 100% дээрэмд хамгаалалт")
        if mods.crit_active:
            effects.append("💥 **Critical Strike** — Дараагийн цохилт 1.5x")

        # Active cooldowns
        cd_rows = await cooldowns_repo.active(user_id)
        cooldown_lines: list[str] = []
        for row in cd_rows:
            action = row["action_key"]
            remaining = row["remaining_sec"]
            if remaining > 0:
                cooldown_lines.append(f"`{action}`: {humanize_seconds(remaining)}")

        # Class & region info
        class_info = ""
        region_info = ""
        if profile:
            from services.rpg.world_service import CLASS_BY_ID, REGION_BY_ID

            cls = CLASS_BY_ID.get(profile.class_id)
            region = REGION_BY_ID.get(profile.region_id)
            if cls:
                class_info = f" {cls.icon} **{cls.name}**"
            if region:
                region_info = f" · {region.icon} **{region.name}**"

        embed = base_embed(
            f"📊 {ctx.author.display_name}{class_info} — Lv.{user.level}",
            f"XP: {progress_bar(progress.xp, progress.required_xp)} "
            f"`{format_number(progress.xp)}/{format_number(progress.required_xp)}`{region_info}",
            color=AETHER_VIOLET,
        )

        # Economy
        embed.add_field(
            name="💠 Wallet / Bank",
            value=f"**{format_number(user.wallet)}** ⛃ / **{format_number(user.bank)}** ⛃\n"
            f"Net: **{format_number(user.net_worth)}** ⛃",
            inline=True,
        )

        # Skills & Title
        embed.add_field(
            name="✨ Skill Points / Title",
            value=f"**{user.skill_points}** SP\n🎖️ {user.active_title or 'Wanderer'}",
            inline=True,
        )

        # Active effects
        if effects:
            embed.add_field(
                name="⚡ Идэвхтэй Эффект",
                value="\n".join(effects),
                inline=False,
            )

        # Cooldowns (top 5)
        if cooldown_lines:
            embed.add_field(
                name="⏳ Cooldown (хурдан)",
                value="\n".join(cooldown_lines[:5]),
                inline=True,
            )

        # Quest progress hint
        try:
            quests = self.bot.quests
            available = await quests.available(user_id)
            active_quests = [q for q, status in available if status == "active"]
            ready_quests = [q for q, status in available if status == "ready"]
            if active_quests or ready_quests:
                q_lines = []
                for q in active_quests[:3]:
                    q_lines.append(f"🟡 **{q.title}** — {q.stages[0].description}")
                for q in ready_quests[:2]:
                    q_lines.append(
                        f"🟢 **{q.title}** — Шагнал авах бэлэн (`a!claim {q.id}`)"
                    )
                if q_lines:
                    embed.add_field(
                        name="📜 Даалгавар",
                        value="\n".join(q_lines),
                        inline=False,
                    )
        except AttributeError:
            # Quest service might not be available
            pass

        embed.set_footer(text="✦ Aether System • a!dashboard — интерактив самбар")
        await send_embed(ctx, embed)

    # ─── a!dashboard ─────────────────────────────────────────────────────────
    @commands.command(name="dashboard", aliases=["db", "самбар", "хяналт"])
    async def dashboard(self, ctx: commands.Context) -> None:
        """Interactive dashboard with persistent views."""
        user_id = ctx.author.id

        # Create main dashboard embed
        embed = await self._build_dashboard_embed(user_id)

        # Create view with navigation buttons
        view = DashboardView(self.bot, user_id, embed)
        await send_view(ctx, embed=embed, view=view)

    async def _build_dashboard_embed(self, user_id: int) -> discord.Embed:
        """Build the main dashboard embed."""
        user = await self.bot.wallet.balance(user_id)
        progress = await self.bot.levels.progress(user_id)
        profile = await self.bot.world.profile(user_id)
        mods = await self.bot.skills.get_modifiers(user_id)

        class_info = ""
        region_info = ""
        if profile:
            from services.rpg.world_service import CLASS_BY_ID, REGION_BY_ID

            cls = CLASS_BY_ID.get(profile.class_id)
            region = REGION_BY_ID.get(profile.region_id)
            if cls:
                class_info = f" {cls.icon} **{cls.name}**"
            if region:
                region_info = f" · {region.icon} **{region.name}**"

        embed = base_embed(
            f"🎛️ DASHBOARD{class_info}{region_info}",
            f"**Lv.{user.level}** · XP: {progress_bar(progress.xp, progress.required_xp)} "
            f"`{format_number(progress.xp)}/{format_number(progress.required_xp)}`",
            color=MIDNIGHT_NAVY,
        )

        # Economy summary
        embed.add_field(
            name="💠 Эдийн Засаг",
            value=(
                f"👛 **{format_number(user.wallet)}** ⛃\n"
                f"🏦 **{format_number(user.bank)}** ⛃\n"
                f"📈 **{format_number(user.net_worth)}** ⛃"
            ),
            inline=True,
        )

        # Skills summary
        tree = await self.bot.skills.get_tree(user_id)
        path_summary = []
        for states in tree.paths.values():
            owned = sum(1 for s in states if s.level > 0)
            total = len(states)
            path_summary.append(f"{owned}/{total}")
        embed.add_field(
            name="🌟 Чадвар",
            value=(
                f"SP: **{tree.skill_points}**\n"
                f"Paths: {' · '.join(path_summary)}\n"
                f"Total: **{tree.total_levels}**"
            ),
            inline=True,
        )

        # Active effects
        effects = []
        if mods.shield_active:
            effects.append("🛡️ Shield")
        if mods.crit_active:
            effects.append("💥 Critical")
        if mods.xp_gain_mult > 1.0:
            effects.append(f"✨ XP +{(mods.xp_gain_mult - 1) * 100:.0f}%")
        embed.add_field(
            name="⚡ Эффект",
            value="\n".join(effects) if effects else "—",
            inline=True,
        )

        # Quick actions
        embed.add_field(
            name="⚡ Хурдан Команд",
            value=(
                "`a!daily` — Өдрийн шагнал\n"
                "`a!work` — Ажил\n"
                "`a!explore` — Судалгаа\n"
                "`a!fight` — Тулаан\n"
                "`a!balance` — Үлдэгдэл\n"
                "`a!skills` — Чадвар"
            ),
            inline=False,
        )

        embed.set_footer(text="✦ Aether System • товчуураар навигаций хийж болно")
        return embed


# ─── Dashboard View ─────────────────────────────────────────────────────────
class DashboardView(AetherView):
    """Interactive dashboard with navigation."""

    def __init__(
        self,
        bot: AetherBotProtocol,
        author_id: int,
        initial_embed: discord.Embed,
        *,
        timeout: float = 300.0,
    ) -> None:
        super().__init__(author_id, timeout=timeout)
        self.bot: AetherBotProtocol = bot
        self.current_page = "main"
        self.initial_embed = initial_embed

    async def _refresh_panel(
        self, interaction: discord.Interaction, embed: discord.Embed
    ) -> None:
        """Update the message with new embed and view."""
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(
        label="📊 Main", style=discord.ButtonStyle.primary, custom_id="db_main"
    )
    async def btn_main(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "main"
        embed = await self._build_main_embed()
        await self._refresh_panel(interaction, embed)

    @discord.ui.button(
        label="💠 Economy", style=discord.ButtonStyle.secondary, custom_id="db_econ"
    )
    async def btn_economy(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "economy"
        embed = await self._build_economy_embed()
        await self._refresh_panel(interaction, embed)

    @discord.ui.button(
        label="🌟 Skills", style=discord.ButtonStyle.secondary, custom_id="db_skills"
    )
    async def btn_skills(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "skills"
        embed = await self._build_skills_embed()
        await self._refresh_panel(interaction, embed)

    @discord.ui.button(
        label="🌍 World", style=discord.ButtonStyle.secondary, custom_id="db_world"
    )
    async def btn_world(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "world"
        embed = await self._build_world_embed()
        await self._refresh_panel(interaction, embed)

    @discord.ui.button(
        label="🎴 Collection", style=discord.ButtonStyle.secondary, custom_id="db_coll"
    )
    async def btn_collection(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "collection"
        embed = await self._build_collection_embed()
        await self._refresh_panel(interaction, embed)

    @discord.ui.button(
        label="⏳ Cooldowns", style=discord.ButtonStyle.secondary, custom_id="db_cd"
    )
    async def btn_cooldowns(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.current_page = "cooldowns"
        embed = await self._build_cooldowns_embed()
        await self._refresh_panel(interaction, embed)

    async def _build_main_embed(self) -> discord.Embed:
        return self.initial_embed

    async def _build_economy_embed(self) -> discord.Embed:
        user = await self.bot.wallet.balance(self.author_id)
        embed = base_embed(
            "💠 Economy Dashboard",
            f"**Wallet:** {format_number(user.wallet)} ⛃\n"
            f"**Bank:** {format_number(user.bank)} ⛃\n"
            f"**Net Worth:** {format_number(user.net_worth)} ⛃\n"
            f"**Casino Net:** {format_number(user.casino_net)} ⛃",
            color=ELECTRIC_BLUE,
        )
        embed.add_field(
            name="Хурдан Команд",
            value="`a!balance` · `a!daily` · `a!work` · `a!deposit` · `a!withdraw` · `a!transfer`",
            inline=False,
        )
        return embed

    async def _build_skills_embed(self) -> discord.Embed:
        tree = await self.bot.skills.get_tree(self.author_id)
        embed = base_embed(
            "🌟 Skill Dashboard",
            f"**SP:** {tree.skill_points} · **Total Levels:** {tree.total_levels}",
            color=AETHER_VIOLET,
        )
        for states in tree.paths.values():
            lines = []
            for state in states:
                skill = state.skill
                if state.level <= 0:
                    status = f"🔒 Lv.{skill.unlock_level}"
                elif state.is_active:
                    status = "✨ Active"
                elif state.cooldown_remaining:
                    status = f"⏳ {state.cooldown_remaining}s"
                else:
                    status = "✅"
                lines.append(
                    f"{skill.icon} **{skill.name}** — `{state.level}/{skill.max_level}` {status}"
                )
            embed.add_field(
                name=f"{skill.path_icon if hasattr(skill, 'path_icon') else '📁'} Path",
                value="\n".join(lines),
                inline=False,
            )
        return embed

    async def _build_world_embed(self) -> discord.Embed:
        profile = await self.bot.world.profile(self.author_id)
        user = await self.bot.user_repo.get(self.author_id)
        level = user.level if user else 1
        discoveries = set(await self.bot.world.discoveries(self.author_id))

        embed = base_embed(
            "🌍 World Dashboard",
            "",
            color=MIDNIGHT_NAVY,
        )

        if profile:
            cls = CLASS_BY_ID.get(profile.class_id)
            if cls:
                embed.add_field(
                    name=f"{cls.icon} Class",
                    value=f"**{cls.name}** · Lv.{level}",
                    inline=True,
                )
            region = REGION_BY_ID.get(profile.region_id)
            if region:
                embed.add_field(
                    name=f"{region.icon} Current Region",
                    value=f"**{region.name}** (min Lv.{region.min_level})",
                    inline=True,
                )

        rows = []
        for region in self.bot.world.regions():
            if level < region.min_level:
                state = f"🔒 Lv.{region.min_level}"
            elif profile and profile.region_id == region.id:
                state = "📍 HERE"
            elif region.id in discoveries:
                state = "✓ Discovered"
            else:
                state = "◇ Available"
            rows.append(f"{region.icon} **{region.name}** · `{region.id}` · {state}")

        embed.add_field(name="Regions", value="\n".join(rows), inline=False)
        return embed

    async def _build_collection_embed(self) -> discord.Embed:
        collection = await self.bot.characters.collection(self.author_id)
        wishes = await self.bot.characters.wishes(self.author_id)
        embed = base_embed(
            "🎴 Collection Dashboard",
            f"**Unique Characters:** {len(collection)}\n"
            f"**Total Copies:** {sum(c[1] for c in collection)}\n"
            f"**Wishlist:** {len(wishes)}/5",
            color=ASTRAL_GOLD,
        )
        if collection:
            top = sorted(collection, key=lambda x: x[1], reverse=True)[:5]
            lines = [f"{char.icon} **{char.name}** ×{copies}" for char, copies in top]
            embed.add_field(name="Top Characters", value="\n".join(lines), inline=False)
        embed.add_field(
            name="Commands",
            value="`a!roll` · `a!dailyroll` · `a!collection` · `a!wish` · `a!giftchar`",
            inline=False,
        )
        return embed

    async def _build_cooldowns_embed(self) -> discord.Embed:
        cd_rows = await self.bot.cooldowns.active(self.author_id)
        embed = base_embed("⏳ Cooldowns", "", color=ELECTRIC_BLUE)
        if not cd_rows:
            embed.description = "No active cooldowns."
            return embed

        econ, game, other = [], [], []
        for row in cd_rows:
            action = row["action_key"]
            rem = row["remaining_sec"]
            if rem <= 0:
                continue
            line = f"`{action}` — {humanize_seconds(rem)}"
            if action in {"daily", "work", "crime", "rob"}:
                econ.append(line)
            elif action in {
                "adventure",
                "boss",
                "duel",
                "hunt",
                "fish",
                "world_explore",
            }:
                game.append(line)
            else:
                other.append(line)

        if econ:
            embed.add_field(name="💠 Economy", value="\n".join(econ), inline=False)
        if game:
            embed.add_field(name="🎮 Games", value="\n".join(game), inline=False)
        if other:
            embed.add_field(name="🔧 Other", value="\n".join(other), inline=False)
        return embed


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Hub(bot))
