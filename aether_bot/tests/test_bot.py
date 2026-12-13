from __future__ import annotations

from pathlib import Path
from typing import Any

from discord import app_commands
from discord.ext import commands

import bot as bot_module
from tests.fakes.database import SqliteTestDatabase

EXPECTED_COGS = {
    "System",
    "Fun",
    "SystemEvents",
    "Admin",
    "Hub",
    "Wallet",
    "Income",
    "Crime",
    "Profile",
    "World",
    "Skills",
    "Characters",
    "Shop",
    "Inventory",
    "Slots",
    "Blackjack",
    "Roulette",
    "Minefield",
    "Coinflip",
    "Crash",
    "Lottery",
    "Duel",
    "Adventure",
    "HuntFish",
    "Boss",
    "Combat",
}


def test_bot_constructs_database_from_supabase_url(monkeypatch) -> None:
    captured: dict[str, Any] = {}

    class CapturingDatabase:
        def __init__(self, database_url: str, *, migrations_dir: Any) -> None:
            captured["url"] = database_url
            captured["migrations_dir"] = migrations_dir

    monkeypatch.setattr(bot_module.config, "DATABASE_URL", "postgresql://example")
    monkeypatch.setattr(bot_module, "Database", CapturingDatabase)
    app = bot_module.AetherBot()
    assert captured == {
        "url": "postgresql://example",
        "migrations_dir": bot_module.config.MIGRATIONS_DIR,
    }
    assert app.db is not None


async def test_bot_loads_all_cogs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(bot_module.config, "DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(
        bot_module,
        "Database",
        lambda *_args, **_kwargs: SqliteTestDatabase(tmp_path / "bot.db"),
    )
    app = bot_module.AetherBot()
    await app.db.connect()
    try:
        for extension in bot_module.COGS:
            await app.load_extension(extension)
        assert set(app.cogs) == EXPECTED_COGS
        names = {command.name for command in app.commands}
        assert {
            "kill",
            "hug",
            "pat",
            "slap",
            "punch",
            "kiss",
            "roll",
            "dailyroll",
            "collection",
            "wish",
            "giftchar",
            "start",
            "classes",
            "character",
            "world",
            "travel",
            "discover",
            "explore",
            "npc",
            "story",
            "materials",
            "enemies",
            "fight",
            "combat",
            "attack",
            "defend",
            "ability",
            "flee",
            "challenge",
            "accept",
            "combatlog",
        } <= names
        assert {
            "help",
            "ping",
            "cooldowns",
            "balance",
            "skills",
            "upgrade",
            "activate",
            "slots",
            "blackjack",
            "duel",
            "menu",
            "dashboard",
        } <= names
        assert app.get_command("menu") is not app.get_command("help")
        assert app.get_command("start") is not app.get_command("help")
        assert app.get_command("class") is app.get_command("character")
        # status is no longer an alias of profile (moved to hub as separate command)
        assert app.get_command("status") is not None
        assert app.get_command("dashboard") is not None
        for command in app.commands:
            assert not isinstance(command, commands.HybridCommand)
        groups = app.tree.get_commands()
        admin_groups = [g for g in groups if g.name == "admin"]
        assert len(admin_groups) >= 1
        for group in admin_groups:
            assert isinstance(group, app_commands.Group)
            assert group.default_permissions is not None
            assert group.default_permissions.administrator
        # Check that at least one admin group has the expected commands
        all_admin_commands: set[str] = set()
        for group in admin_groups:
            if isinstance(group, app_commands.Group):
                all_admin_commands.update(cmd.name for cmd in group.commands)
        assert {
            "economy",
            "jail",
            "shop",
            "skill",
            "config",
            "health",
            "metrics",
            "maintenance",
            "audit",
            "reload",
        } <= all_admin_commands
    finally:
        await app.db.close()
