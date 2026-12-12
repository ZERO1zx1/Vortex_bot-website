"""Duel — 1v1 ээлжит тулаан.

Урсгал:
1. `challenge()` — зөвхөн урилга үүсгэнэ, мөнгө хөдлөхгүй.
2. `accept()` — хоёр тоглогчийн бооцоог `multi_user_lock` дор escrow-д авна.
3. `attack()` — ээлжит довтолгоо/хамгаалалт/Critical Strike.
4. Ялагч нийт pot-ийн 96%-ийг авна (4% house edge), XP хоёуланд нь олгоно.
"""

from __future__ import annotations

import random
import secrets
from copy import deepcopy
from dataclasses import dataclass, field

import config
from core.database import Database
from core.event_bus import EventBus, XPGained
from core.exceptions import (
    GameStateError,
    InsufficientFundsError,
    InvalidBetError,
    SkillNotUsableError,
    ValidationError,
)
from core.locks import multi_user_lock
from repositories.log_repo import LogRepository
from repositories.user_repo import UserRepository
from repositories.wager_repo import WagerRepository
from services.economy.wallet_service import WalletService
from services.rpg.skill_service import SkillService
from utils.validators import parse_quantity

STARTING_HP = 100
WIN_XP = 30
LOSE_XP = 10
TRAINING_PATTERN = ("attack", "defend", "skill")


@dataclass(slots=True)
class _Duel:
    duel_id: str
    challenger_id: int
    opponent_id: int
    bet: int
    training: bool = False
    training_round: int = 0
    technique_ready: bool = True
    status: str = "pending"  # pending | active | done | declined
    hp: dict[int, int] = field(default_factory=dict)
    defending: set[int] = field(default_factory=set)
    counter_ready: set[int] = field(default_factory=set)
    turn_id: int = 0
    log: list[str] = field(default_factory=list)
    winner_id: int | None = None
    payout: int = 0
    xp_winner: int = 0
    xp_loser: int = 0
    wallet: int = 0


@dataclass(frozen=True, slots=True)
class DuelState:
    duel_id: str
    challenger_id: int
    opponent_id: int
    bet: int
    status: str
    challenger_hp: int
    opponent_hp: int
    turn_id: int
    winner_id: int | None = None
    payout: int = 0
    wallet: int = 0
    xp: int = 0
    training: bool = False
    opponent_intent: str = ""
    technique_ready: bool = True
    message: str = ""
    log: tuple[str, ...] = ()


class DuelService:
    def __init__(
        self,
        db: Database,
        *,
        users: UserRepository | None = None,
        logs: LogRepository | None = None,
        wallet: WalletService | None = None,
        skills: SkillService | None = None,
        event_bus: EventBus | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.db = db
        self.users = users or UserRepository(db)
        self.logs = logs or LogRepository(db)
        self.wallet = wallet or WalletService(db, users=self.users, logs=self.logs)
        self.wagers = WagerRepository(db)
        self.skills = skills or SkillService(db, user_repo=self.users)
        self.bus = event_bus
        self.rng = rng or random.Random()
        self._duels: dict[str, _Duel] = {}

    def _require(self, duel_id: str) -> _Duel:
        duel = self._duels.get(duel_id)
        if duel is None:
            raise GameStateError()
        return duel

    def _state(self, duel: _Duel, *, message: str = "") -> DuelState:
        return DuelState(
            duel_id=duel.duel_id,
            challenger_id=duel.challenger_id,
            opponent_id=duel.opponent_id,
            bet=duel.bet,
            status=duel.status,
            challenger_hp=duel.hp.get(duel.challenger_id, STARTING_HP),
            opponent_hp=duel.hp.get(duel.opponent_id, STARTING_HP),
            turn_id=duel.turn_id,
            winner_id=duel.winner_id,
            payout=duel.payout,
            wallet=duel.wallet,
            xp=duel.xp_winner,
            training=duel.training,
            opponent_intent=TRAINING_PATTERN[
                duel.training_round % len(TRAINING_PATTERN)
            ]
            if duel.training
            else "",
            technique_ready=duel.technique_ready,
            message=message,
            log=tuple(duel.log[-3:]),
        )

    def train(self, user_id: int, trainer_id: int) -> DuelState:
        duel = _Duel(
            duel_id=secrets.token_hex(8),
            challenger_id=user_id,
            opponent_id=trainer_id,
            bet=0,
            training=True,
            status="active",
            turn_id=user_id,
            hp={user_id: STARTING_HP, trainer_id: STARTING_HP},
            log=["Илдээ сугал. Багш эхний цохилтоо бэлдэж байна."],
        )
        self._duels[duel.duel_id] = duel
        return self._state(duel)

    async def challenge(
        self, challenger_id: int, opponent_id: int, raw_bet: str | int
    ) -> DuelState:
        if challenger_id == opponent_id:
            raise ValidationError("✦ Өөртэйгөө тулалдах боломжгүй.")
        bet = parse_quantity(
            raw_bet,
            minimum=config.DUEL_MIN_BET,
            maximum=config.DUEL_MAX_BET,
            error=InvalidBetError,
        )
        challenger = await self.users.get_or_create(challenger_id)
        opponent = await self.users.get_or_create(opponent_id)
        if challenger.wallet < bet:
            raise InsufficientFundsError(
                f"✦ Challenger-ийн Wallet дээр **{bet:,}** ⛃ байхгүй."
            )
        if opponent.wallet < bet:
            raise InsufficientFundsError(
                f"✦ Opponent-ийн Wallet дээр **{bet:,}** ⛃ байхгүй."
            )
        duel = _Duel(
            duel_id=secrets.token_hex(4),
            challenger_id=challenger_id,
            opponent_id=opponent_id,
            bet=bet,
            hp={challenger_id: STARTING_HP, opponent_id: STARTING_HP},
            turn_id=challenger_id,
            log=["⚔️ Урилга илгээгдлээ."],
        )
        self._duels[duel.duel_id] = duel
        return self._state(duel, message="✦ Duel урилга бэлэн.")

    async def accept(self, duel_id: str, user_id: int) -> DuelState:
        duel = self._require(duel_id)
        if duel.status != "pending":
            raise GameStateError("✦ Энэ duel аль хэдийн эхэлсэн эсвэл цуцлагдсан.")
        if user_id != duel.opponent_id:
            raise ValidationError("✦ Зөвхөн уригдсан тоглогч хүлээн авна.")

        async with multi_user_lock(duel.challenger_id, duel.opponent_id):
            duel = self._require(duel_id)
            if duel.status != "pending":
                raise GameStateError("Урилгын төлөв өөрчлөгдсөн байна.")
            async with self.db.transaction():
                for player in (duel.challenger_id, duel.opponent_id):
                    await self.wallet.lock_funds(player, duel.bet, source="duel_bet")
                    await self.wagers.open("duel", duel.duel_id, player, duel.bet)
            duel.status = "active"
            duel.log.append("🔥 Duel эхэллээ.")
        return self._state(duel)

    async def decline(self, duel_id: str, user_id: int) -> DuelState:
        duel = self._require(duel_id)
        if user_id != duel.opponent_id:
            raise ValidationError("✦ Зөвхөн уригдсан тоглогч татгалзана.")
        async with multi_user_lock(duel.challenger_id, duel.opponent_id):
            duel = self._require(duel_id)
            if duel.status != "pending":
                raise GameStateError()
            duel.status = "declined"
            duel.log.append("✖️ Урилга татгалзагдлаа.")
            self._duels.pop(duel_id, None)
        return self._state(duel)

    async def cancel(self, duel_id: str, user_id: int) -> DuelState:
        """Close an invitation or refund both players once on expiry."""
        duel = self._require(duel_id)
        if user_id not in (duel.challenger_id, duel.opponent_id):
            raise ValidationError("Зөвхөн оролцогч тулааныг цуцална.")
        async with multi_user_lock(duel.challenger_id, duel.opponent_id):
            duel = self._require(duel_id)
            if duel.status not in {"pending", "active"}:
                raise GameStateError("Тулаан аль хэдийн дууссан.")
            if duel.status == "active" and not duel.training:
                async with self.db.transaction():
                    for uid in (duel.challenger_id, duel.opponent_id):
                        await self.wallet.release(
                            uid,
                            duel.bet,
                            source="duel_cancel",
                            metadata={"duel_id": duel_id},
                        )
                        other = (
                            duel.opponent_id
                            if uid == duel.challenger_id
                            else duel.challenger_id
                        )
                        await self.logs.record_game(
                            "duel",
                            uid,
                            "flee",
                            opponent_id=other,
                            detail={"duel_id": duel_id, "bet": duel.bet},
                        )
                    await self.wagers.close_game(
                        "duel", duel_id, "refunded", expected_count=2
                    )
            duel.status = "declined"
            duel.log.append("Тулаан цуцлагдлаа.")
            self._duels.pop(duel_id, None)
        return self._state(duel)

    async def attack(
        self, duel_id: str, user_id: int, move: str = "attack"
    ) -> DuelState:
        duel = self._require(duel_id)
        if duel.status != "active":
            raise GameStateError("✦ Duel идэвхтэй биш байна.")
        if user_id != duel.turn_id:
            raise GameStateError("✦ Одоо таны ээлж биш.")
        move = move.strip().lower()
        if move not in {"attack", "defend", "skill"}:
            raise ValidationError(
                "✦ `attack`, `defend`, `skill`-ийн нэгийг сонгоно уу."
            )
        async with multi_user_lock(duel.challenger_id, duel.opponent_id):
            duel = self._require(duel_id)
            if duel.status != "active" or user_id != duel.turn_id:
                raise GameStateError("✦ Энэ ээлж дууссан байна.")
            # Publish the new turn only after all its coin and skill writes commit.
            next_turn = deepcopy(duel)
            if next_turn.training:
                if move == "skill":
                    if not next_turn.technique_ready:
                        raise SkillNotUsableError(
                            "Одон хаалтаар цохилт хааж Аянгын ирээ цэнэглэнэ үү."
                        )
                    next_turn.technique_ready = False
                self._move(next_turn, move)
                if next_turn.winner_id is None:
                    intent = TRAINING_PATTERN[
                        next_turn.training_round % len(TRAINING_PATTERN)
                    ]
                    self._move(next_turn, intent)
                    next_turn.training_round += 1
            else:
                async with self.db.transaction():
                    if move == "skill" and not await self.skills.consume_charge(
                        user_id, "critical_strike"
                    ):
                        raise SkillNotUsableError(
                            "Аянгын ир цэнэггүй байна. Critical Strike чадвараа идэвхжүүлээрэй."
                        )
                    self._move(next_turn, move)
                    if next_turn.winner_id is not None:
                        await self._finish_locked(next_turn, next_turn.winner_id)

            if next_turn.winner_id is None:
                self._duels[duel_id] = next_turn
            else:
                self._duels.pop(duel_id, None)
        if next_turn.winner_id is not None and not next_turn.training:
            await self._award_xp(next_turn)
        return self._state(next_turn, message=next_turn.log[-1])

    def _move(self, duel: _Duel, move: str) -> None:
        actor = duel.turn_id
        target = duel.opponent_id if actor == duel.challenger_id else duel.challenger_id
        if move == "defend":
            duel.defending.add(actor)
            message = f"🛡️ <@{actor}> одон хаалтаа өргөлөө."
        else:
            damage = self.rng.randint(10, 22)
            technique = "Аянгын ир" if move == "skill" else "Саран зүсэлт"
            if move == "skill":
                damage = damage * 3 // 2
            if actor in duel.counter_ready:
                damage += 5
                technique += " · сөрөг ир +5"
                duel.counter_ready.remove(actor)
            if target in duel.defending:
                damage = max(1, damage // 2)
                duel.defending.remove(target)
                duel.counter_ready.add(target)
                if duel.training and target == duel.challenger_id:
                    duel.technique_ready = True
            duel.hp[target] = max(0, duel.hp[target] - damage)
            message = f"<@{actor}> · {technique} → <@{target}> **{damage}** гэмтэл"
            if duel.hp[target] == 0:
                duel.winner_id = actor
                duel.status = "done"
        duel.log.append(message)
        del duel.log[:-3]
        duel.turn_id = target

    async def _finish_locked(self, duel: _Duel, winner_id: int) -> None:
        loser_id = (
            duel.opponent_id if winner_id == duel.challenger_id else duel.challenger_id
        )
        payout = int(duel.bet * 2 * (1.0 - config.CASINO_HOUSE_EDGE))
        duel.wallet = await self.wallet.credit(
            winner_id,
            payout,
            "duel_win",
            metadata={"opponent": loser_id, "bet": duel.bet},
        )
        duel.winner_id = winner_id
        duel.payout = payout
        duel.status = "done"
        duel.xp_winner = WIN_XP
        duel.xp_loser = LOSE_XP
        duel.log.append(f"🏆 <@{winner_id}> ялав.")
        await self.logs.record_game(
            "duel",
            winner_id,
            "win",
            opponent_id=loser_id,
            reward_coin=payout,
            reward_xp=WIN_XP,
            detail={"bet": duel.bet},
        )
        await self.logs.record_game(
            "duel",
            loser_id,
            "loss",
            opponent_id=winner_id,
            reward_coin=0,
            reward_xp=LOSE_XP,
            detail={"bet": duel.bet},
        )
        await self.wagers.close_game("duel", duel.duel_id, "settled", expected_count=2)

    async def _award_xp(self, duel: _Duel) -> None:
        if self.bus is None or duel.winner_id is None:
            return
        loser_id = (
            duel.opponent_id
            if duel.winner_id == duel.challenger_id
            else duel.challenger_id
        )
        await self.bus.publish(
            XPGained(user_id=duel.winner_id, amount=WIN_XP, source="duel")
        )
        await self.bus.publish(
            XPGained(user_id=loser_id, amount=LOSE_XP, source="duel")
        )
