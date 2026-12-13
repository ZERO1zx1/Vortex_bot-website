"""Persistent profession progression and atomic fictional-resource exchange."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import timedelta

from core.database import Database
from core.event_bus import EventBus, QuestProgress
from core.exceptions import ValidationError
from repositories.cooldown_repo import CooldownRepository
from repositories.log_repo import LogRepository
from repositories.user_repo import UserRepository
from services.rpg.world_service import RESOURCE_BY_ID
from utils.time_utils import utcnow


@dataclass(frozen=True)
class Recipe:
    profession: str
    material: str
    rarity: str
    cost: int
    level: int


RECIPES = {
    "deep-pick": Recipe("miner", "blue-iron", "common", 20, 1),
    "forge-hammer": Recipe("blacksmith", "street-scrap", "common", 20, 1),
    "herbal-kit": Recipe("alchemist", "astral-bloom", "uncommon", 28, 1),
    "drone-rig": Recipe("engineer", "circuit-scrap", "uncommon", 28, 1),
    "tracking-bow": Recipe("hunter", "living-bark", "common", 20, 1),
    "mist-rod": Recipe("fisher", "mist-thread", "uncommon", 28, 1),
    "rune-focus": Recipe("enchanter", "echo-glass", "rare", 36, 1),
    "survey-lens": Recipe("explorer", "neon-shard", "common", 20, 1),
    "master-pick": Recipe("miner", "blue-iron", "rare", 60, 3),
}
PROFESSIONS = {recipe.profession: recipe.material for recipe in RECIPES.values()}
PRICES = {key: 8 + i * 2 for i, key in enumerate(RESOURCE_BY_ID)}


@dataclass(frozen=True)
class TradeRules:
    fee_percent: int = 5
    max_quantity: int = 100
    max_price: int = 10000
    gather_seconds: int = 120

    def __post_init__(self):
        if (
            not 0 <= self.fee_percent < 100
            or min(self.max_quantity, self.max_price, self.gather_seconds) < 1
        ):
            raise ValueError("Invalid workshop rules")


class Workshop:
    def __init__(
        self, db: Database, bus: EventBus | None = None, rules: TradeRules | None = None
    ):
        self.db = db
        self.bus = bus
        self.rules = rules or TradeRules()
        self.users = UserRepository(db)
        self.logs = LogRepository(db)
        self.cooldowns = CooldownRepository(db)

    @asynccontextmanager
    async def action(self, uid, mid, detail):
        async with self.db.transaction():
            await self.db.advisory_xact_lock(uid)
            await self.users.get_or_create(uid)
            claimed = await self.db.execute(
                "INSERT INTO workshop_actions(message_id,user_id,detail) VALUES (?,?,?) ON CONFLICT(message_id) DO NOTHING",
                (mid, uid, detail),
            )
            if not claimed:
                raise ValidationError("Энэ үйлдлийг өмнө нь бүртгэсэн.")
            yield

    async def status(self, uid):
        return await self.db.fetchone(
            "SELECT s.profession,p.xp FROM profession_selection s JOIN profession_progress p "
            "ON p.user_id=s.user_id AND p.profession=s.profession WHERE s.user_id=?",
            (uid,),
        )

    async def select(self, uid, mid, profession):
        if profession not in PROFESSIONS:
            raise ValidationError("Мэргэжил сонгоно уу · " + ", ".join(PROFESSIONS))
        async with self.action(uid, mid, f"select {profession}"):
            await self.db.execute(
                "INSERT INTO profession_progress(user_id,profession) VALUES (?,?) ON CONFLICT DO NOTHING",
                (uid, profession),
            )
            await self.db.execute(
                "INSERT INTO profession_selection VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET profession=excluded.profession",
                (uid, profession),
            )
        return profession

    async def material(self, uid, item, delta):
        if delta > 0:
            await self.db.execute(
                "INSERT INTO player_materials(user_id,material_id,quantity) VALUES (?,?,?) ON CONFLICT(user_id,material_id) "
                "DO UPDATE SET quantity=player_materials.quantity+excluded.quantity, updated_at=CURRENT_TIMESTAMP",
                (uid, item, delta),
            )
            return
        if await self.db.execute(
            "DELETE FROM player_materials WHERE user_id=? AND material_id=? AND quantity=?",
            (uid, item, -delta),
        ):
            return
        if not await self.db.execute(
            "UPDATE player_materials SET quantity=quantity+?,updated_at=CURRENT_TIMESTAMP WHERE user_id=? AND material_id=? AND quantity>?",
            (delta, uid, item, -delta),
        ):
            raise ValidationError(f"{item} материал хүрэлцэхгүй.")

    async def coins(self, uid, delta, source, mid):
        if delta < 0:
            if not await self.users.spend_wallet(uid, -delta):
                raise ValidationError("Түрийвчний зоос хүрэлцэхгүй.")
            balance = (await self.users.get(uid)).wallet
        else:
            balance = await self.users.credit_wallet(uid, delta)
        await self.logs.record_transaction(
            uid, delta, source, balance, {"workshop_action": mid}
        )

    async def advance(self, uid, profession, xp):
        await self.db.execute(
            "UPDATE profession_progress SET xp=xp+? WHERE user_id=? AND profession=?",
            (xp, uid, profession),
        )

    async def progress_event(self, uid, profession, mid):
        if self.bus:
            await self.bus.publish(
                QuestProgress(
                    user_id=uid,
                    quest_key=f"profession:{profession}",
                    idempotency_key=f"workshop:{mid}",
                )
            )

    async def gather(self, uid, mid):
        async with self.action(uid, mid, "gather"):
            status = await self.status(uid)
            if not status:
                raise ValidationError("Эхлээд a!profession командаар мэргэжлээ сонго.")
            wait = await self.cooldowns.remaining(uid, "profession_gather")
            if wait:
                raise ValidationError(f"{wait} секундын дараа цуглуулна уу.")
            profession = status["profession"]
            gear = await self.db.fetchall(
                "SELECT recipe,enhancement FROM crafted_gear WHERE user_id=?", (uid,)
            )
            bonus = max(
                (
                    1 + g["enhancement"]
                    for g in gear
                    if RECIPES[g["recipe"]].profession == profession
                ),
                default=0,
            )
            amount = 2 + min(3, status["xp"] // 50) + bonus
            item = PROFESSIONS[profession]
            await self.material(uid, item, amount)
            await self.advance(uid, profession, 10)
            await self.cooldowns.set_for(
                uid, "profession_gather", self.rules.gather_seconds
            )
            await self.log_detail(
                mid, uid, f"gather {item} +{amount}, {profession} +10 XP"
            )
        await self.progress_event(uid, profession, mid)
        return f"{item} ×{amount} · +10 XP"

    async def log_detail(self, mid, uid, detail):
        await self.db.execute(
            "INSERT INTO workshop_movements(message_id,user_id,detail) VALUES (?,?,?)",
            (mid, uid, detail),
        )

    async def craft(self, uid, mid, key):
        recipe = RECIPES.get(key)
        if not recipe:
            raise ValidationError("Жор сонгоно уу · a!recipes")
        async with self.action(uid, mid, f"craft {key}"):
            status = await self.status(uid)
            if (
                not status
                or status["profession"] != recipe.profession
                or 1 + status["xp"] // 50 < recipe.level
            ):
                raise ValidationError(
                    f"{recipe.profession} Lv.{recipe.level} шаардлагатай."
                )
            await self.material(uid, recipe.material, -4)
            await self.coins(uid, -recipe.cost, "workshop_craft", mid)
            await self.db.execute(
                "INSERT INTO crafted_gear(gear_id,user_id,recipe) VALUES (?,?,?)",
                (mid, uid, key),
            )
            await self.advance(uid, recipe.profession, 15)
            await self.log_detail(
                mid, uid, f"{recipe.material} −4, {key} #{mid} +1, +15 XP"
            )
        await self.progress_event(uid, recipe.profession, mid)
        return f"{key} #{mid} · {recipe.rarity} · +15 XP"

    async def gear(self, uid):
        return await self.db.fetchall(
            "SELECT * FROM crafted_gear WHERE user_id=? ORDER BY gear_id DESC LIMIT 25",
            (uid,),
        )

    async def upgrade(self, uid, mid, gear_id):
        async with self.action(uid, mid, f"upgrade {gear_id}"):
            gear = await self.db.fetchone(
                "SELECT * FROM crafted_gear WHERE gear_id=? AND user_id=?",
                (gear_id, uid),
            )
            if not gear or gear["enhancement"] >= 5:
                raise ValidationError("Өөрийн +5 хүрээгүй хэрэгслийг сонгоно уу.")
            rank = gear["enhancement"] + 1
            recipe = RECIPES[gear["recipe"]]
            await self.material(uid, recipe.material, -rank * 2)
            await self.coins(uid, -rank * recipe.cost, "workshop_upgrade", mid)
            await self.db.execute(
                "UPDATE crafted_gear SET enhancement=? WHERE gear_id=?", (rank, gear_id)
            )
            await self.log_detail(
                mid, uid, f"{recipe.material} −{2 * rank}, #{gear_id} +{rank}"
            )
        return f"{gear['recipe']} +{rank}"

    def check_order(self, item, quantity):
        if item not in PRICES or not 1 <= quantity <= self.rules.max_quantity:
            raise ValidationError(
                f"Материал болон тоогоо шалгана уу (1–{self.rules.max_quantity})."
            )

    async def merchant(self, uid, mid, side, item, quantity):
        self.check_order(item, quantity)
        if side not in ("buy", "sell"):
            raise ValidationError("buy эсвэл sell сонгоно уу.")
        amount = quantity if side == "buy" else -quantity
        coins = (
            -quantity * PRICES[item]
            if side == "buy"
            else quantity * (PRICES[item] // 2)
        )
        async with self.action(uid, mid, f"merchant {side} {item} {quantity}"):
            await self.material(uid, item, amount)
            await self.coins(uid, coins, "merchant_" + side, mid)
        return f"{item} {amount:+} · {coins:+} ⛃"

    async def offer(self, uid, mid, item, quantity, price):
        self.check_order(item, quantity)
        if not 1 <= price <= self.rules.max_price:
            raise ValidationError(f"Нэгж үнэ 1–{self.rules.max_price} байна.")
        async with self.action(uid, mid, f"list {item} {quantity} x {price}"):
            await self.material(uid, item, -quantity)
            await self.db.execute(
                "INSERT INTO resource_listings(listing_id,seller,material,quantity,price) VALUES (?,?,?,?,?)",
                (mid, uid, item, quantity, price),
            )
        return f"Зар #{mid} · {item} ×{quantity} · нэгж {price} ⛃"

    async def settle(self, uid, mid, listing_id, side):
        if side not in ("buy", "cancel"):
            raise ValidationError("buy эсвэл cancel сонгоно уу.")
        async with self.action(uid, mid, f"{side} listing {listing_id}"):
            listing = await self.db.fetchone(
                "SELECT * FROM resource_listings WHERE listing_id=?", (listing_id,)
            )
            if not listing or listing["state"] != "open":
                raise ValidationError("Зар хаагдсан эсвэл олдсонгүй.")
            seller = listing["seller"]
            if (seller == uid) != (side == "cancel"):
                raise ValidationError(
                    "Өөрийн зарыг цуцлах, бусдын зарыг авах боломжтой."
                )
            sold = side == "buy"
            changed = await self.db.execute(
                "UPDATE resource_listings SET state=?,buyer=?,settled_day=? WHERE listing_id=? AND state='open'",
                (
                    "sold" if sold else "cancelled",
                    uid if sold else None,
                    utcnow().date().isoformat(),
                    listing_id,
                ),
            )
            if not changed:
                raise ValidationError("Зар хаагдсан.")
            if sold:
                total = listing["price"] * listing["quantity"]
                await self.coins(uid, -total, "market_buy", mid)
                await self.coins(
                    seller,
                    total - total * self.rules.fee_percent // 100,
                    "market_sale",
                    mid,
                )
            await self.material(uid, listing["material"], listing["quantity"])
        return f"#{listing_id} · {listing['material']} ×{listing['quantity']}"

    async def offers(self):
        return await self.db.fetchall(
            "SELECT * FROM resource_listings WHERE state='open' ORDER BY listing_id DESC LIMIT 15"
        )

    async def report(self):
        flows = await self.db.fetchall(
            "SELECT source,SUM(amount) AS net FROM transactions GROUP BY source ORDER BY source"
        )
        supply = await self.db.fetchval("SELECT SUM(wallet+bank) FROM users", default=0)
        today = utcnow().date()
        start = (today - timedelta(days=13)).isoformat()
        current = (today - timedelta(days=6)).isoformat()
        trades = await self.db.fetchall(
            "SELECT material, CASE WHEN settled_day>=? THEN 1 ELSE 0 END AS period, "
            "SUM(price*quantity) AS spend,SUM(quantity) AS units FROM resource_listings "
            "WHERE state='sold' AND settled_day>=? GROUP BY material, CASE WHEN settled_day>=? THEN 1 ELSE 0 END",
            (current, start, current),
        )
        prices = {(r["material"], r["period"]): r["spend"] / r["units"] for r in trades}
        comparable = [
            key for key in PRICES if (key, 0) in prices and (key, 1) in prices
        ]
        inflation = None
        if comparable:
            inflation = 100 * (
                sum(prices[key, 1] / prices[key, 0] for key in comparable)
                / len(comparable)
                - 1
            )
        return supply, flows, inflation, len(comparable)
