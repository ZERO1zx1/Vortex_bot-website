"""Exercise registered command callbacks with real services and isolated data."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import bot as bot_module

ACTOR = SimpleNamespace(id=11, display_name="Ari", mention="<@11>")
PARTNER = SimpleNamespace(id=22, display_name="Sora", mention="<@22>", bot=False)
CASES = {
    **dict.fromkeys(
        [
            "help",
            "ping",
            "settings",
            "balance",
            "daily",
            "work",
            "crime",
            "jail",
            "bail",
            "profile",
            "rank",
            "cooldowns",
            "leaderboard",
            "skills",
            "shop",
            "inventory",
            "slots",
            "blackjack",
            "roulette",
            "minefield",
            "coinflip",
            "crash",
            "lottery",
            "adventure",
            "classes",
            "character",
            "world",
            "discover",
            "explore",
            "npc",
            "story",
            "materials",
            "hunt",
            "fish",
            "boss",
        ],
        (),
    ),
    "deposit": ("100",),
    "withdraw": ("50",),
    "transfer": (PARTNER, "100"),
    "rob": (PARTNER,),
    "kill": (PARTNER,),
    "duel": (PARTNER,),
    "upgrade": ("critical_strike",),
    "activate": ("critical_strike",),
    "buy": ("xp_potion_2x",),
    "use": ("xp_potion_2x",),
    "equip": ("cyber_ronin_title",),
    "admin_economy": (PARTNER, "grant", 100),
    "admin_jail": (PARTNER, "imprison", 10, 50),
    "admin_shop": (PARTNER, "xp_potion_2x"),
    "admin_skill": (PARTNER, "grant_sp"),
    "admin_config": ("prefix", "!"),
    **dict.fromkeys(
        [
            "characters",
            "roll",
            "dailyroll",
            "collection",
            "wish",
            "collectiontop",
            "blush",
            "cry",
            "dance",
            "smile",
            "smug",
            "scared",
            "sleep",
            "mad",
            "pout",
        ],
        (),
    ),
    **dict.fromkeys(
        [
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
        ],
        (PARTNER,),
    ),
    "giftchar": (PARTNER, "naruto"),
    "start": ("vanguard",),
    "travel": ("cyber-ruins",),
}


@pytest.mark.parametrize("name", CASES)
async def test_registered_command_response(name, db, monkeypatch):
    monkeypatch.setattr(bot_module.config, "DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(bot_module, "Database", lambda *args, **kwargs: db)
    app = bot_module.AetherBot()
    try:
        for extension in bot_module.COGS:
            await app.load_extension(extension)
        registry = {cmd.name for cmd in app.commands}
        registry.update(
            cmd.qualified_name.replace(" ", "_")
            for cmd in app.tree.walk_commands()
            if isinstance(cmd, discord.app_commands.Command)
        )
        assert registry == set(CASES)
        for member in (ACTOR, PARTNER):
            await app.wallet.balance(member.id)
            await app.wallet.credit(member.id, 10000, "test")
        await app.user_repo.set_level_xp(ACTOR.id, 20, 0)
        await app.user_repo.grant_skill_points(ACTOR.id, 10)
        if name == "activate":
            await app.skills.upgrade(ACTOR.id, "critical_strike")
        if name in {"equip", "use"}:
            await app.shop.grant_item(ACTOR.id, CASES[name][0], 1)
        if name == "withdraw":
            await app.wallet.deposit(ACTOR.id, 100)
        if name == "giftchar":
            await app.character_repo.add_copy(ACTOR.id, "naruto")
        if name == "bail":
            await app.jail.imprison(ACTOR.id, minutes=5, bail_cost=50)
        if name in {"travel", "explore", "npc"}:
            await app.world.start(ACTOR.id, "vanguard")
        guild = SimpleNamespace(id=33)
        reply = AsyncMock()
        if name.startswith("admin_"):
            cmd = app.tree.get_command("admin").get_command(name.removeprefix("admin_"))
            interaction = SimpleNamespace(
                guild=guild,
                response=SimpleNamespace(defer=AsyncMock()),
                followup=SimpleNamespace(send=reply),
            )
            await cmd.callback(cmd.binding, interaction, *CASES[name])
            interaction.response.defer.assert_awaited_once_with(
                ephemeral=False, thinking=True
            )
            assert reply.await_args.kwargs["ephemeral"] is False
        else:
            cmd = app.get_command(name)
            ctx = SimpleNamespace(
                author=ACTOR,
                guild=guild,
                interaction=None,
                clean_prefix="a!",
                message=SimpleNamespace(id=100000 + ACTOR.id),
                reply=reply,
            )
            await cmd.callback(cmd.cog, ctx, *CASES[name])
        reply.assert_awaited_once()
        assert isinstance(reply.await_args.kwargs.get("embed"), discord.Embed)
    finally:
        await app.close()
