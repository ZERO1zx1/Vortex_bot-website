"""Player guilds, cooperative objectives, friendships and consensual item sales."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from core.database import Database, Row
from core.event_bus import EventBus, QuestProgress
from core.exceptions import (
    InsufficientFundsError,
    InsufficientInventoryError,
    ValidationError,
)
from repositories.log_repo import LogRepository
from repositories.shop_repo import ShopRepository
from repositories.user_repo import UserRepository


def positive(value: int, maximum: int = 2**63 - 1) -> int:
    if not 0 < value <= maximum:
        raise ValidationError(f"1–{maximum} хооронд бүхэл тоо оруулна уу.")
    return value


def different(actor: int, target: int) -> None:
    if actor == target:
        raise ValidationError("Өөр тоглогч сонгоно уу.")


class SocialService:
    def __init__(self, db: Database, bus: EventBus):
        self.db = db
        self.bus = bus
        self.users = UserRepository(db)
        self.shop = ShopRepository(db)
        self.logs = LogRepository(db)

    @asynccontextmanager
    async def mutation(self, *users: int) -> AsyncIterator[None]:
        async with self.db.transaction():
            for uid in sorted(set(users)):
                await self.db.advisory_xact_lock(uid)
            yield

    async def member(self, kind: str, actor: int) -> Row:
        row = await self.db.fetchone(
            "SELECT g.*,m.role FROM social_members m JOIN social_groups g ON g.group_id=m.group_id "
            "WHERE m.kind=? AND m.user_id=?",
            (kind, actor),
        )
        if row is None:
            raise ValidationError(f"Та {kind}-д элсээгүй байна.")
        return row

    async def lock_group(self, group_id: str) -> None:
        # Discord message IDs identify groups. Negative keys cannot collide with players.
        await self.db.advisory_xact_lock(-int(group_id))

    async def locked_member(self, kind: str, actor: int) -> Row:
        row = await self.member(kind, actor)
        await self.lock_group(row["group_id"])
        return await self.member(kind, actor)

    async def create(self, kind: str, actor: int, name: str, message: int) -> str:
        name = name.strip()
        if kind not in {"guild", "party"} or not 1 <= len(name) <= 40:
            raise ValidationError("Бүлгийн нэр 1–40 тэмдэгт байна.")
        gid = str(message)
        async with self.mutation(actor):
            if await self.db.fetchval(
                "SELECT 1 FROM social_members WHERE kind=? AND user_id=?", (kind, actor)
            ):
                raise ValidationError("Эхлээд одоогийн бүлгээс гарна уу.")
            await self.users.get_or_create(actor)
            await self.db.execute(
                "INSERT INTO social_groups(group_id,kind,name) VALUES (?,?,?)",
                (gid, kind, name),
            )
            await self.db.execute(
                "INSERT INTO social_members VALUES (?,?,?,'leader')", (kind, actor, gid)
            )
        return gid

    async def invite(self, kind: str, actor: int, target: int) -> str:
        different(actor, target)
        async with self.mutation(actor, target):
            group = await self.locked_member(kind, actor)
            if group["role"] not in {"leader", "officer"}:
                raise ValidationError("Зөвхөн ахлагч, офицер урилга илгээнэ.")
            await self.db.execute(
                "INSERT INTO social_invites VALUES (?,?) ON CONFLICT DO NOTHING",
                (group["group_id"], target),
            )
        return group["group_id"]

    async def join(self, kind: str, actor: int, gid: str) -> None:
        async with self.mutation(actor):
            await self.lock_group(gid)
            if await self.db.fetchval(
                "SELECT 1 FROM social_members WHERE kind=? AND user_id=?", (kind, actor)
            ):
                raise ValidationError("Та аль хэдийн бүлэгтэй байна.")
            if not await self.db.execute(
                "DELETE FROM social_invites WHERE group_id=? AND target_id=? AND EXISTS "
                "(SELECT 1 FROM social_groups WHERE group_id=? AND kind=?)",
                (gid, actor, gid, kind),
            ):
                raise ValidationError("Ийм урилга алга.")
            await self.users.get_or_create(actor)
            await self.db.execute(
                "INSERT INTO social_members VALUES (?,?,?,'member')", (kind, actor, gid)
            )

    async def role(self, kind: str, actor: int, target: int, role: str) -> None:
        different(actor, target)
        if role not in {"leader", "officer", "member"}:
            raise ValidationError("leader, officer, member сонгоно уу.")
        async with self.mutation(actor, target):
            group = await self.locked_member(kind, actor)
            if group["role"] != "leader":
                raise ValidationError("Зөвхөн ахлагч эрх шилжүүлнэ.")
            if role == "leader":
                await self.db.execute(
                    "UPDATE social_members SET role='member' WHERE group_id=? AND user_id=?",
                    (group["group_id"], actor),
                )
            if not await self.db.execute(
                "UPDATE social_members SET role=? WHERE group_id=? AND user_id=?",
                (role, group["group_id"], target),
            ):
                raise ValidationError("Тоглогч танай бүлэгт байхгүй байна.")

    async def leave(self, kind: str, actor: int) -> None:
        async with self.mutation(actor):
            group = await self.locked_member(kind, actor)
            gid = group["group_id"]
            if group["role"] == "leader":
                count = await self.db.fetchval(
                    "SELECT COUNT(*) FROM social_members WHERE group_id=?", (gid,)
                )
                if count > 1 or group["treasury"]:
                    raise ValidationError(
                        "Эрхээ шилжүүлэх эсвэл сүүлчийн гишүүн бол сангаа хоосолно уу."
                    )
                await self.db.execute(
                    "DELETE FROM social_invites WHERE group_id=?", (gid,)
                )
            await self.db.execute(
                "DELETE FROM social_members WHERE kind=? AND user_id=?", (kind, actor)
            )

    async def wallet_change(
        self, actor: int, delta: int, source: str, ref: str
    ) -> None:
        if delta < 0:
            if not await self.users.spend_wallet(actor, -delta):
                raise InsufficientFundsError()
            balance = (await self.users.get_or_create(actor)).wallet
        else:
            balance = await self.users.credit_wallet(actor, delta)
        await self.logs.record_transaction(actor, delta, source, balance, {"ref": ref})

    async def ledger(
        self, gid: str, actor: int, delta: int, reason: str, message: int
    ) -> int:
        balance = await self.db.fetchval_write(
            "UPDATE social_groups SET treasury=treasury+? WHERE group_id=? AND treasury+?>=0 RETURNING treasury",
            (delta, gid, delta),
        )
        if balance is None:
            raise ValidationError("Сангийн үлдэгдэл хүрэлцэхгүй байна.")
        await self.db.execute(
            "INSERT INTO social_ledger VALUES (?,?,?,?,?,?)",
            (message, gid, actor, delta, reason, balance),
        )
        return balance

    async def treasury(self, actor: int, action: str, amount: int, message: int) -> int:
        positive(amount, 10**12)
        async with self.mutation(actor):
            group = await self.locked_member("guild", actor)
            if action not in {"withdraw", "deposit"} or (
                action == "withdraw" and group["role"] != "leader"
            ):
                raise ValidationError("Сангаас зөвхөн ахлагч зарлага гаргана.")
            old = await self.db.fetchval(
                "SELECT balance_after FROM social_ledger WHERE message_id=?", (message,)
            )
            if old is not None:
                return int(old)
            delta = amount if action == "deposit" else -amount
            balance = await self.ledger(
                group["group_id"], actor, delta, action, message
            )
            await self.wallet_change(
                actor, -delta, "guild_" + action, group["group_id"]
            )
            return balance

    async def objective(self, kind: str, actor: int, message: int) -> str:
        day = datetime.now(UTC).date().isoformat()
        target = 3 if kind == "guild" else 2
        async with self.mutation(actor):
            group = await self.locked_member(kind, actor)
            gid = group["group_id"]
            count = await self.db.fetchval(
                "SELECT COUNT(*) FROM social_contributions WHERE group_id=? AND day=?",
                (gid, day),
            )
            if count >= target:
                raise ValidationError("Өнөөдрийн зорилго биелсэн байна.")
            if not await self.db.execute(
                "INSERT INTO social_contributions VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING",
                (day, kind, gid, actor, message),
            ):
                raise ValidationError("Та өнөөдрийн оролцоогоо бүртгүүлсэн байна.")
            count += 1
            if count == target:
                await self.db.execute(
                    "UPDATE social_groups SET victories=victories+1 WHERE group_id=?",
                    (gid,),
                )
                if kind == "guild":
                    await self.ledger(gid, actor, 150, "raid", message)
        if kind == "guild":
            await self.bus.publish(
                QuestProgress(
                    user_id=actor,
                    quest_key="guild:raid",
                    idempotency_key=f"raid:{message}:{actor}",
                )
            )
        name = "Сүүдрийн луу" if kind == "guild" else "Эрдэнийн агуй"
        return f"{name} · {count}/{target}" + (" · Ялалт!" if count == target else "")

    async def friendship(self, actor: int, target: int, action: str) -> None:
        different(actor, target)
        low, high = sorted((actor, target))
        async with self.mutation(low, high):
            if action == "add":
                changed = await self.db.execute(
                    "INSERT INTO social_friends VALUES (?,?,?,'pending') ON CONFLICT DO NOTHING",
                    (low, high, actor),
                )
            elif action == "accept":
                changed = await self.db.execute(
                    "UPDATE social_friends SET status='accepted' WHERE low_id=? AND high_id=? AND requester=? AND status='pending'",
                    (low, high, target),
                )
            elif action == "remove":
                changed = await self.db.execute(
                    "DELETE FROM social_friends WHERE low_id=? AND high_id=?",
                    (low, high),
                )
            else:
                raise ValidationError("add, accept, remove сонгоно уу.")
            if not changed:
                raise ValidationError("Энэ хүсэлтийг гүйцэтгэх боломжгүй байна.")

    async def offer(
        self, actor: int, buyer: int, item: str, qty: int, price: int, message: int
    ) -> None:
        different(actor, buyer)
        positive(qty, 2**31 - 1)
        positive(price, 10**12)
        async with self.mutation(actor):
            if not await self.shop.has_item(actor, item, qty):
                raise InsufficientInventoryError()
            await self.db.execute(
                "INSERT INTO social_trades VALUES (?,?,?,?,?,?,'pending') ON CONFLICT DO NOTHING",
                (message, actor, buyer, item, qty, price),
            )

    async def settle(self, actor: int, offer_id: int, action: str) -> None:
        offer = await self.db.fetchone(
            "SELECT * FROM social_trades WHERE offer_id=?", (offer_id,)
        )
        if offer is None or actor not in {offer["buyer"], offer["seller"]}:
            raise ValidationError("Танд ийм санал байхгүй.")
        seller, buyer = offer["seller"], offer["buyer"]
        async with self.mutation(seller, buyer):
            if action == "cancel":
                status = "cancelled"
            elif action == "accept" and actor == buyer:
                status = "accepted"
            else:
                raise ValidationError("Зөвхөн худалдан авагч зөвшөөрнө.")
            if not await self.db.execute(
                "UPDATE social_trades SET status=? WHERE offer_id=? AND status='pending'",
                (status, offer_id),
            ):
                raise ValidationError("Санал хаагдсан байна.")
            if status == "accepted":
                await self.users.get_or_create(buyer)
                if not await self.shop.remove_item(
                    seller, offer["item_id"], offer["quantity"]
                ):
                    raise InsufficientInventoryError()
                await self.wallet_change(
                    buyer, -offer["price"], "trade_buy", str(offer_id)
                )
                await self.wallet_change(
                    seller, offer["price"], "trade_sell", str(offer_id)
                )
                await self.shop.add_item(buyer, offer["item_id"], offer["quantity"])
