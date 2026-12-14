"""Aether Discord bot — entry point.

Ажиллуулах::

    cp .env.example .env    # DISCORD_TOKEN-оо бөглөнө
    python bot.py

`setup_hook` дотор DB-г холбож, migration-уудыг ажиллуулж, HTTP rate
limiter-ийг суулгаад cog-уудыг ачаална. Ганц process, ганц event loop.
"""

from __future__ import annotations

import logging

import discord
from discord.ext import commands

import config
from core.database import Database
from core.event_bus import EventBus
from core.rate_limiter import install_http_guard
from repositories.character_repo import CharacterRepository
from repositories.cooldown_repo import CooldownRepository
from repositories.guild_repo import GuildRepository
from repositories.log_repo import LogRepository
from repositories.shop_repo import ShopRepository
from repositories.skill_repo import SkillRepository
from repositories.user_repo import UserRepository
from repositories.world_repo import WorldRepository
from services.casino.blackjack_service import BlackjackService
from services.casino.coinflip_service import CoinflipService
from services.casino.crash_service import CrashService
from services.casino.lottery_service import LotteryService
from services.casino.minefield_service import MinefieldService
from services.casino.roulette_service import RouletteService
from services.casino.slots_service import SlotsService
from services.economy.crime_service import CrimeService
from services.economy.income_service import IncomeService
from services.economy.jail_service import JailService
from services.economy.wager_recovery import WagerRecoveryService
from services.economy.wallet_service import WalletService
from services.games.adventure_service import AdventureService
from services.games.boss_service import BossService
from services.games.combat_service import CombatService
from services.games.duel_service import DuelService
from services.games.hunt_fish_service import HuntFishService
from services.rpg.character_service import CharacterService
from services.rpg.inventory_service import InventoryService
from services.rpg.level_service import LevelService
from services.rpg.quest_service import QuestService
from services.rpg.shop_service import ShopService
from services.rpg.skill_service import SkillService
from services.rpg.world_service import WorldService

log = logging.getLogger(__name__)

COGS = (
    "cogs.system.help",
    "cogs.system.fun",
    "cogs.system.events",
    "cogs.system.admin",
    "cogs.system.hub",
    "cogs.economy.wallet",
    "cogs.economy.income",
    "cogs.economy.crime",
    "cogs.rpg.profile",
    "cogs.rpg.world",
    "cogs.rpg.skills",
    "cogs.rpg.shop",
    "cogs.rpg.inventory",
    "cogs.rpg.characters",
    "cogs.casino.slots",
    "cogs.casino.blackjack",
    "cogs.casino.roulette",
    "cogs.casino.minefield",
    "cogs.casino.coinflip",
    "cogs.casino.crash",
    "cogs.casino.lottery",
    "cogs.games.duel",
    "cogs.games.adventure",
    "cogs.games.hunt_fish",
    "cogs.games.boss",
    "cogs.games.combat",
)


async def get_prefix(bot: commands.Bot, message: discord.Message) -> list[str]:
    """Сервер бүрийн `guild_settings.prefix`, эс бөгөөс env default."""
    prefix = config.DEFAULT_PREFIX
    db = getattr(bot, "guild_repo", None)
    if message.guild is not None and isinstance(db, GuildRepository):
        try:
            stored = await db.prefix(message.guild.id)
        except Exception:  # DB хараахан бэлэн биш — default руу буулгана
            log.debug("Guild prefix уншиж чадсангүй", exc_info=True)
        else:
            prefix = stored
    return commands.when_mentioned_or(prefix)(bot, message)


class AetherBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True  # prefix командуудад шаардлагатай
        super().__init__(
            command_prefix=get_prefix,
            intents=intents,
            help_command=None,
            case_insensitive=True,
        )
        self.db = Database(
            config.require_database_url(), migrations_dir=config.MIGRATIONS_DIR
        )
        self.user_repo = UserRepository(self.db)
        self.event_bus = EventBus()
        self.guild_repo = GuildRepository(self.db)
        self.logs = LogRepository(self.db)
        self.cooldowns = CooldownRepository(self.db)
        self.character_repo = CharacterRepository(self.db)
        self.world_repo = WorldRepository(self.db)
        self.world = WorldService(
            self.db,
            users=self.user_repo,
            world=self.world_repo,
            cooldowns=self.cooldowns,
            event_bus=self.event_bus,
        )
        self.combat = CombatService(
            self.db,
            world=self.world,
            users=self.user_repo,
            event_bus=self.event_bus,
        )
        self.shop_repo = ShopRepository(self.db)
        self.skill_repo = SkillRepository(self.db)
        self.characters = CharacterService(
            self.db,
            users=self.user_repo,
            characters=self.character_repo,
            cooldowns=self.cooldowns,
            logs=self.logs,
        )

        self.wallet = WalletService(
            self.db, users=self.user_repo, guilds=self.guild_repo, logs=self.logs
        )
        self.wager_recovery = WagerRecoveryService(
            self.db, users=self.user_repo, wallet=self.wallet
        )
        self.levels = LevelService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            shop=self.shop_repo,
            event_bus=self.event_bus,
        )
        self.levels.subscribe(self.event_bus)
        self.quests = QuestService(
            self.db,
            levels=self.levels,
            bus=self.event_bus,
        )
        self.skills = SkillService(
            self.db,
            user_repo=self.user_repo,
            event_bus=self.event_bus,
        )
        self.income = IncomeService(
            self.db,
            users=self.user_repo,
            cooldowns=self.cooldowns,
            logs=self.logs,
            skills=self.skills,
            level_service=self.levels,
            event_bus=self.event_bus,
        )
        self.jail = JailService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            event_bus=self.event_bus,
        )
        self.crime = CrimeService(
            self.db,
            users=self.user_repo,
            cooldowns=self.cooldowns,
            logs=self.logs,
            skills=self.skills,
            jail=self.jail,
            event_bus=self.event_bus,
        )
        self.shop = ShopService(
            self.db,
            users=self.user_repo,
            shop=self.shop_repo,
            logs=self.logs,
            skills=self.skills,
        )
        self.inventory = InventoryService(
            self.db,
            users=self.user_repo,
            shop=self.shop_repo,
            cooldowns=self.cooldowns,
            skills=self.skills,
        )
        self.slots = SlotsService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.blackjack = BlackjackService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.coinflip = CoinflipService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.roulette = RouletteService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.minefield = MinefieldService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.crash = CrashService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            skills=self.skills,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.lottery = LotteryService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            wallet=self.wallet,
            skills=self.skills,
            event_bus=self.event_bus,
        )
        self.duel = DuelService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            wallet=self.wallet,
            skills=self.skills,
            event_bus=self.event_bus,
        )
        self.adventure = AdventureService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            cooldowns=self.cooldowns,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.huntfish = HuntFishService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            cooldowns=self.cooldowns,
            wallet=self.wallet,
            event_bus=self.event_bus,
        )
        self.boss = BossService(
            self.db,
            users=self.user_repo,
            logs=self.logs,
            cooldowns=self.cooldowns,
            wallet=self.wallet,
            skills=self.skills,
            event_bus=self.event_bus,
        )
        self.limiters: dict[str, object] = {}

    async def setup_hook(self) -> None:
        await self.db.connect()
        try:
            expired_combats = await self.combat.recover_expired()
            if expired_combats:
                log.warning(
                    "Restart recovery: %s combat session хугацаа дууссан",
                    expired_combats,
                )
            recovered_world_xp = await self.world.recover_pending_experience()
            if recovered_world_xp:
                log.warning(
                    "Restart recovery: %s exploration XP event-ийг боловсрууллаа",
                    recovered_world_xp,
                )
            refunded_wagers = await self.wager_recovery.recover_open_wagers()
            if refunded_wagers:
                log.warning(
                    "Restart recovery: %s нээлттэй бооцоог буцаалаа",
                    refunded_wagers,
                )
            self.limiters = install_http_guard(
                self,
                max_rate=config.RATE_LIMIT_PER_SECOND,
            )
            for extension in COGS:
                await self.load_extension(extension)

            synced = await self.tree.sync()
            log.info("%s глобал команд sync хийлээ", len(synced))
            if config.GUILD_ID:
                guild = discord.Object(id=config.GUILD_ID)
                legacy_names = {
                    "admin_economy",
                    "admin_jail",
                    "admin_shop",
                    "admin_skill",
                    "admin_config",
                }
                for command in await self.tree.fetch_commands(guild=guild):
                    if command.name in legacy_names:
                        await command.delete()
        except BaseException:
            await self.db.close()
            raise

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not getattr(self, "maintenance_mode", False):
            await self.process_commands(message)
            return
        # Parse once so normal chat never gets a maintenance reply.
        ctx = await self.get_context(message)
        if not ctx.valid:
            return
        if await self.is_owner(message.author):
            await self.invoke(ctx)
            return
        await message.reply(
            getattr(self, "maintenance_message", None) or "Bot is under maintenance.",
            mention_author=False,
        )

    async def on_ready(self) -> None:
        log.info(
            "Aether бэлэн: %s (id=%s)",
            self.user,
            getattr(self.user, "id", "?"),
        )

    async def close(self) -> None:
        try:
            if self.db.connected:
                await self.db.close()
        finally:
            await super().close()

    async def log_admin_action(
        self,
        action: str,
        actor_id: int,
        target_id: int | None = None,
        detail: str = "",
    ) -> None:
        """Log an admin action to the audit log."""
        try:
            await self.db.execute(
                "INSERT INTO admin_audit_log (action, actor_id, target_id, detail) "
                "VALUES (?, ?, ?, ?)",
                (action, actor_id, target_id, detail),
            )
        except Exception:
            log.debug("Failed to log admin action", exc_info=True)


def main() -> None:
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        token = config.require_token()
        config.require_database_url()
    except config.ConfigError as exc:
        raise SystemExit(f"Тохиргооны алдаа: {exc}") from exc

    bot = AetherBot()
    try:
        bot.run(token, log_handler=None)
    except discord.LoginFailure as exc:
        raise SystemExit(
            "Discord login амжилтгүй — DISCORD_TOKEN болон privileged "
            "Message Content intent-ийг шалгана уу."
        ) from exc


if __name__ == "__main__":
    main()
