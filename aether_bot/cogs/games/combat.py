"""Persistent turn-based combat commands."""

from __future__ import annotations

import discord
from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from cogs._helpers import maybe_error, send_embed
from core.exceptions import AetherError, GameStateError
from services.combat.engine import ENEMIES, CombatState
from services.games.combat_service import CombatActionResult
from services.rpg.world_service import REGION_BY_ID
from ui.embeds import base_embed


def _state_embed(state: CombatState, *, summary: str | None = None) -> discord.Embed:
    units = list(state.units.values())
    enemy = next((unit for unit in units if not unit.is_player), None)
    players = [unit for unit in units if unit.is_player]
    title = "⚔️ Тулаан"
    if enemy is not None:
        title = f"⚔️ {enemy.name}"
    elif len(players) == 2:
        title = f"⚔️ {players[0].name} vs {players[1].name}"

    lines = [summary] if summary else []
    lines.extend(
        f"**{unit.name}** · HP {unit.hp}/{unit.max_hp} · MP {unit.mana}/{unit.max_mana}"
        for unit in units
    )
    current = next(
        (unit for unit in players if unit.user_id == state.current_user_id), None
    )
    if state.status == "active" and current is not None:
        lines.append(f"Ээлж · **{current.name}**")
    elif state.status == "won":
        winner = next(
            (unit for unit in players if unit.user_id == state.winner_user_id), None
        )
        lines.append(f"Ялагч · **{winner.name if winner else 'Тоглогч'}**")
    elif state.status == "fled":
        lines.append("Тулаанаас ухарлаа.")
    elif state.status in {"lost", "draw", "expired"}:
        lines.append(f"Төлөв · **{state.status}**")

    embed = base_embed(title, "\n".join(lines))
    embed.add_field(name="Session", value=f"`{state.session_id}`", inline=False)
    if state.status == "active":
        embed.set_footer(
            text=(
                f"a!attack {state.session_id} · a!defend {state.session_id} · "
                f"a!ability {state.session_id} · a!flee {state.session_id}"
            )
        )
    return embed


class Combat(commands.Cog):
    """Discord message commands over the persistent combat service."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    async def _current_session(self, user_id: int, session_id: str | None) -> str:
        if session_id:
            return session_id
        state = await self.bot.combat.current(user_id)
        if state is None:
            raise GameStateError(
                "✦ Идэвхтэй тулаан алга. `a!fight <enemy_id>` ашиглана уу."
            )
        return state.session_id

    async def _send_action(
        self, ctx: commands.Context, result: CombatActionResult
    ) -> None:
        await send_embed(ctx, _state_embed(result.state, summary=result.summary))

    @commands.command(name="fight")
    async def fight(self, ctx: commands.Context, enemy_id: str) -> None:
        try:
            state = await self.bot.combat.start_pve(
                ctx.author.id,
                enemy_id,
                ctx.message.id,
                ctx.author.display_name,
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await send_embed(
            ctx,
            _state_embed(
                state,
                summary="Тулаан эхэллээ. Ээлжээ `a!attack`, `a!defend`, эсвэл `a!ability`-аар хийнэ.",
            ),
        )

    @commands.command(name="enemies")
    async def enemies(self, ctx: commands.Context) -> None:
        profile = await self.bot.world.profile(ctx.author.id)
        if profile is None:
            await send_embed(
                ctx,
                base_embed(
                    "⚔️ Бүсийн enemy",
                    "Эхлээд `a!start <class_id>` ашиглан дүрээ үүсгэнэ үү.",
                ),
            )
            return
        region = REGION_BY_ID[profile.region_id]
        user = await self.bot.user_repo.get(ctx.author.id)
        level = user.level if user is not None else 1
        enemies = [
            enemy
            for enemy in ENEMIES
            if enemy.region_id == profile.region_id and enemy.min_level <= level
        ]
        description = "\n".join(
            f"**{enemy.name}** · `{enemy.id}` · {enemy.threat.title()}"
            for enemy in enemies
        )
        await send_embed(
            ctx,
            base_embed(
                f"{region.icon} {region.name} · Enemy",
                f"{description}\n\nТулаан эхлүүлэх: `a!fight <enemy_id>`"
                if description
                else "Энэ бүсэд одоогоор нээгдсэн enemy алга.",
            ),
        )

    @commands.command(name="combat")
    async def combat_status(
        self, ctx: commands.Context, session_id: str | None = None
    ) -> None:
        try:
            if session_id:
                state = await self.bot.combat.view(session_id, ctx.author.id)
            else:
                current = await self.bot.combat.current(ctx.author.id)
                if current is None:
                    invites = await self.bot.combat.pending_invites(ctx.author.id)
                    description = "Идэвхтэй тулаан алга. `a!fight <enemy_id>` эсвэл `a!challenge @тоглогч` ашиглана уу."
                    if invites:
                        description += "\nХүлээгдэж буй PvP урилга: " + ", ".join(
                            f"`{invite}`" for invite in invites[:5]
                        )
                    await send_embed(ctx, base_embed("⚔️ Тулаан", description))
                    return
                state = current
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await send_embed(ctx, _state_embed(state))

    async def _act(
        self, ctx: commands.Context, session_id: str | None, action: str
    ) -> None:
        try:
            resolved = await self._current_session(ctx.author.id, session_id)
            result = await self.bot.combat.act(
                resolved, ctx.author.id, ctx.message.id, action
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await self._send_action(ctx, result)

    @commands.command(name="attack")
    async def attack(
        self, ctx: commands.Context, session_id: str | None = None
    ) -> None:
        await self._act(ctx, session_id, "attack")

    @commands.command(name="defend")
    async def defend(
        self, ctx: commands.Context, session_id: str | None = None
    ) -> None:
        await self._act(ctx, session_id, "defend")

    @commands.command(name="ability")
    async def ability(
        self, ctx: commands.Context, session_id: str | None = None
    ) -> None:
        await self._act(ctx, session_id, "ability")

    @commands.command(name="flee")
    async def flee(self, ctx: commands.Context, session_id: str | None = None) -> None:
        await self._act(ctx, session_id, "flee")

    @commands.command(name="challenge")
    async def challenge(self, ctx: commands.Context, member: discord.Member) -> None:
        if member.bot or member.id == ctx.author.id:
            await ctx.reply("✦ Өөр тоглогчийг сонгоно уу.", mention_author=False)
            return
        try:
            session_id = await self.bot.combat.challenge(
                ctx.author.id, member.id, ctx.message.id
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await send_embed(
            ctx,
            base_embed(
                "⚔️ PvP урилга",
                f"{member.display_name}-д бооцоогүй, зөвшилцсөн тулааны урилга илгээлээ.\n"
                f"Тэд зөвшөөрөх бол `a!accept {session_id}` гэж бичнэ.",
            ),
        )

    @commands.command(name="accept")
    async def accept(self, ctx: commands.Context, session_id: str) -> None:
        try:
            result = await self.bot.combat.accept(
                session_id, ctx.author.id, ctx.message.id, ctx.author.display_name
            )
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await self._send_action(ctx, result)

    @commands.command(name="combatlog")
    async def combat_log(self, ctx: commands.Context, session_id: str) -> None:
        try:
            lines = await self.bot.combat.action_log(session_id, ctx.author.id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await send_embed(
            ctx,
            base_embed(
                "📜 Тулааны тэмдэглэл",
                "\n".join(lines[-12:])
                if lines
                else "Тулааны үйлдэл бүртгэгдээгүй байна.",
            ),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Combat(bot))
