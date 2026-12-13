"""Persistent PvE and consensual PvP sessions over the pure combat engine."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta

from core.database import Database
from core.event_bus import EventBus, XPGained
from core.exceptions import GameStateError, ValidationError
from core.locks import multi_user_lock, user_lock
from repositories.combat_repo import CombatRepository
from repositories.user_repo import UserRepository
from services.combat.engine import (
    ENEMY_BY_ID,
    CombatEngine,
    CombatState,
    enemy_combatant,
    player_combatant,
)
from services.rpg.world_service import REGION_BY_ID, WorldService
from utils.time_utils import from_db, to_db, utcnow

SESSION_TIMEOUT = timedelta(minutes=15)
PVP_WIN_XP = 30
PVP_LOSS_XP = 10


@dataclass(frozen=True, slots=True)
class CombatActionResult:
    state: CombatState
    summary: str
    replayed: bool = False


class CombatService:
    def __init__(
        self,
        db: Database,
        *,
        world: WorldService | None = None,
        users: UserRepository | None = None,
        combat: CombatRepository | None = None,
        event_bus: EventBus | None = None,
        engine: CombatEngine | None = None,
    ) -> None:
        self.db = db
        self.world = world or WorldService(db, event_bus=event_bus)
        self.users = users or UserRepository(db)
        self.combat = combat or CombatRepository(db)
        self.bus = event_bus
        self.engine = engine or CombatEngine()

    @staticmethod
    def _session_lock_id(session_id: str) -> int:
        raw = hashlib.blake2b(session_id.encode("utf-8"), digest_size=8).digest()
        return int.from_bytes(raw, "big", signed=True)

    @staticmethod
    def _expires_at() -> str:
        return to_db(utcnow() + SESSION_TIMEOUT)

    async def start_pve(
        self, user_id: int, enemy_id: str, message_id: int, player_name: str
    ) -> CombatState:
        await self.recover_expired()
        enemy = ENEMY_BY_ID.get(enemy_id.strip().lower())
        if enemy is None:
            raise ValidationError(
                "✦ Ийм enemy байхгүй. `a!world` эсвэл `a!explore` ашиглана уу."
            )
        prior = await self.combat.by_start_message(message_id)
        if prior is not None:
            if int(prior["owner_user_id"]) != user_id:
                raise ValidationError("✦ Энэ combat мессеж өөр тоглогчийнх байна.")
            return CombatEngine.from_json(str(prior["state_json"]))

        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            await self.db.advisory_xact_lock(message_id)
            prior = await self.combat.by_start_message(message_id)
            if prior is not None:
                if int(prior["owner_user_id"]) != user_id:
                    raise ValidationError("✦ Энэ combat мессеж өөр тоглогчийнх байна.")
                return CombatEngine.from_json(str(prior["state_json"]))
            player_profile = await self.world.profile(user_id)
            user = await self.users.get(user_id)
            if player_profile is None or user is None:
                raise ValidationError(
                    "✦ Эхлээд `a!start <class_id>` ашиглан дүрээ үүсгэнэ үү."
                )
            if player_profile.region_id != enemy.region_id:
                raise ValidationError(
                    f"✦ {enemy.name} нь {REGION_BY_ID[enemy.region_id].name} бүсэд бий."
                )
            if user.level < enemy.min_level:
                raise ValidationError(
                    f"✦ Энэ enemy-д Lv.{enemy.min_level} шаардлагатай."
                )
            if await self.combat.active_session(user_id) is not None:
                raise GameStateError("✦ Та аль хэдийн идэвхтэй тулаанд байна.")
            session_id = secrets.token_hex(12)
            player = player_combatant(
                user_id, player_profile.class_id, user.level, player_name[:64]
            )
            battle = self.engine.start_pve(
                session_id,
                player_profile.region_id,
                player,
                enemy_combatant(enemy),
            )
            await self.combat.create_session(
                session_id=session_id,
                start_message_id=message_id,
                mode="pve",
                status="active",
                owner_user_id=user_id,
                opponent_user_id=None,
                region_id=player_profile.region_id,
                enemy_id=enemy.id,
                turn_user_id=user_id,
                state_json=CombatEngine.to_json(battle),
                expires_at=self._expires_at(),
            )
            await self.combat.add_active((user_id,), session_id)
            return battle

    async def challenge(
        self,
        challenger_id: int,
        opponent_id: int,
        message_id: int,
    ) -> str:
        if challenger_id == opponent_id:
            raise ValidationError("✦ Өөрийгөө тулаанд урих боломжгүй.")
        await self.recover_expired()
        prior = await self.combat.by_start_message(message_id)
        if prior is not None:
            if int(prior["owner_user_id"]) != challenger_id:
                raise ValidationError("✦ Энэ invite мессеж өөр тоглогчийнх байна.")
            return str(prior["session_id"])

        low, high = sorted((challenger_id, opponent_id))
        async with multi_user_lock(low, high), self.db.transaction():
            for user_id in (low, high):
                await self.db.advisory_xact_lock(user_id)
            await self.db.advisory_xact_lock(message_id)
            prior = await self.combat.by_start_message(message_id)
            if prior is not None:
                if int(prior["owner_user_id"]) != challenger_id:
                    raise ValidationError("✦ Энэ invite мессеж өөр тоглогчийнх байна.")
                return str(prior["session_id"])
            for user_id in (challenger_id, opponent_id):
                if await self.world.profile(user_id) is None:
                    raise ValidationError(
                        f"✦ <@{user_id}> эхлээд `a!start <class_id>` ашиглах шаардлагатай."
                    )
                if await self.combat.active_session(user_id) is not None:
                    raise GameStateError(
                        "✦ Тулаанд оролцогчдын нэг нь идэвхтэй combat-той байна."
                    )
            session_id = secrets.token_hex(12)
            await self.users.get_or_create(challenger_id)
            await self.users.get_or_create(opponent_id)
            await self.combat.create_session(
                session_id=session_id,
                start_message_id=message_id,
                mode="pvp",
                status="invited",
                owner_user_id=challenger_id,
                opponent_user_id=opponent_id,
                region_id=None,
                enemy_id=None,
                turn_user_id=None,
                state_json="{}",
                expires_at=self._expires_at(),
            )
            return session_id

    async def accept(
        self, session_id: str, user_id: int, message_id: int, player_name: str
    ) -> CombatActionResult:
        await self.recover_expired()
        session = await self.combat.session(session_id)
        if session is None:
            raise GameStateError("✦ Combat session олдсонгүй.")
        owner_id = int(session["owner_user_id"])
        opponent_id = int(session["opponent_user_id"] or 0)
        low, high = sorted((owner_id, opponent_id))
        expired_invite = False
        result: CombatActionResult | None = None
        async with multi_user_lock(low, high), self.db.transaction():
            for participant_id in (low, high):
                await self.db.advisory_xact_lock(participant_id)
            await self.db.advisory_xact_lock(self._session_lock_id(session_id))
            replay = await self._replay_action(session_id, user_id, message_id)
            if replay is not None:
                result = replay
            else:
                current = await self.combat.session(session_id)
                if current is None or str(current["status"]) != "invited":
                    raise GameStateError(
                        "✦ Урилга хүчингүй эсвэл өмнө хариулагдсан байна."
                    )
                if int(current["opponent_user_id"] or 0) != user_id:
                    raise ValidationError("✦ Энэ PvP урилга танд зориулагдаагүй.")
                if (from_db(current["expires_at"]) or utcnow()) <= utcnow():
                    await self.combat.update_session(
                        session_id,
                        status="expired",
                        turn_user_id=None,
                        turn_number=0,
                        state_json="{}",
                        expires_at=to_db(utcnow()),
                    )
                    expired_invite = True
                else:
                    first_profile = await self.world.profile(owner_id)
                    second_profile = await self.world.profile(user_id)
                    first_user = await self.users.get_or_create(owner_id)
                    second_user = await self.users.get_or_create(user_id)
                    if first_profile is None or second_profile is None:
                        raise GameStateError("✦ Тоглогчийн class profile олдсонгүй.")
                    if (
                        await self.combat.active_session(owner_id) is not None
                        or await self.combat.active_session(user_id) is not None
                    ):
                        raise GameStateError(
                            "✦ Оролцогчдын нэг нь өөр тулаанд орсон байна."
                        )
                    battle = self.engine.start_pvp(
                        session_id,
                        player_combatant(
                            owner_id,
                            first_profile.class_id,
                            first_user.level,
                            f"Тоглогч {owner_id}",
                        ),
                        player_combatant(
                            user_id,
                            second_profile.class_id,
                            second_user.level,
                            player_name[:64],
                        ),
                    )
                    await self.combat.add_active((owner_id, user_id), session_id)
                    await self.combat.update_session(
                        session_id,
                        status="active",
                        turn_user_id=owner_id,
                        turn_number=0,
                        state_json=CombatEngine.to_json(battle),
                        expires_at=self._expires_at(),
                    )
                    summary = f"<@{user_id}> PvP тулааны урилгыг зөвшөөрлөө."
                    await self.combat.save_action(
                        message_id,
                        session_id,
                        user_id,
                        "accept",
                        summary,
                        CombatEngine.to_json(battle),
                    )
                    result = CombatActionResult(battle, summary)
        if expired_invite:
            raise GameStateError("✦ PvP урилгын хугацаа дууссан байна.")
        if result is None:
            raise RuntimeError("combat acceptance ended without a result")
        await self.deliver_pending_rewards()
        return result

    async def act(
        self,
        session_id: str,
        user_id: int,
        message_id: int,
        action: str,
    ) -> CombatActionResult:
        await self.recover_expired()
        session = await self.combat.session(session_id)
        if session is None:
            raise GameStateError("✦ Combat session олдсонгүй.")
        participants = tuple(
            sorted(
                {
                    int(session["owner_user_id"]),
                    *(
                        {int(session["opponent_user_id"])}
                        if session["opponent_user_id"] is not None
                        else set()
                    ),
                }
            )
        )
        async with multi_user_lock(*participants), self.db.transaction():
            for participant_id in participants:
                await self.db.advisory_xact_lock(participant_id)
            await self.db.advisory_xact_lock(self._session_lock_id(session_id))
            replay = await self._replay_action(session_id, user_id, message_id)
            if replay is not None:
                result = replay
            else:
                current = await self.combat.session(session_id)
                if current is None:
                    raise GameStateError("✦ Combat session олдсонгүй.")
                if str(current["status"]) != "active":
                    raise GameStateError("✦ Combat session идэвхтэй биш байна.")
                expires = from_db(current["expires_at"])
                if expires is not None and expires <= utcnow():
                    expired_state = CombatEngine.from_json(str(current["state_json"]))
                    expired_state.status = "expired"
                    await self.combat.update_session(
                        session_id,
                        status="expired",
                        turn_user_id=None,
                        turn_number=int(current["turn_number"]),
                        state_json=CombatEngine.to_json(expired_state),
                        expires_at=to_db(utcnow()),
                    )
                    await self.combat.release_active(session_id)
                    result = CombatActionResult(
                        CombatEngine.from_json(str(current["state_json"])),
                        "Тулааны хугацаа дууссан.",
                    )
                else:
                    battle = CombatEngine.from_json(str(current["state_json"]))
                    turn = self.engine.act(battle, user_id, action)  # type: ignore[arg-type]
                    summary = "\n".join(turn.messages) or "Ээлж дууслаа."
                    if turn.state.status == "active":
                        expires_at = self._expires_at()
                        await self.combat.update_session(
                            session_id,
                            status="active",
                            turn_user_id=turn.state.current_user_id,
                            turn_number=turn.state.turn_number,
                            state_json=CombatEngine.to_json(turn.state),
                            expires_at=expires_at,
                        )
                    else:
                        await self.combat.update_session(
                            session_id,
                            status=turn.state.status,
                            turn_user_id=turn.state.winner_user_id,
                            turn_number=turn.state.turn_number,
                            state_json=CombatEngine.to_json(turn.state),
                            expires_at=self._expires_at(),
                        )
                        await self.combat.release_active(session_id)
                        await self._queue_rewards(turn.state)
                    await self.combat.save_action(
                        message_id,
                        session_id,
                        user_id,
                        action,
                        summary,
                        CombatEngine.to_json(turn.state),
                    )
                    result = CombatActionResult(turn.state, summary)
        await self.deliver_pending_rewards()
        return result

    async def current(self, user_id: int) -> CombatState | None:
        await self.recover_expired()
        session = await self.combat.active_session(user_id)
        if session is None:
            return None
        return CombatEngine.from_json(str(session["state_json"]))

    async def view(self, session_id: str, user_id: int) -> CombatState:
        await self.recover_expired()
        session = await self.combat.session(session_id)
        if session is None:
            raise GameStateError("✦ Combat session олдсонгүй.")
        if user_id not in {
            int(session["owner_user_id"]),
            int(session["opponent_user_id"] or 0),
        }:
            raise ValidationError("✦ Энэ combat session-д оролцоогүй байна.")
        if str(session["status"]) == "invited":
            raise GameStateError("✦ Урилга одоогоор хүлээгдэж байна.")
        if str(session["state_json"]) == "{}":
            raise GameStateError("✦ Энэ PvP урилгын хугацаа дууссан байна.")
        return CombatEngine.from_json(str(session["state_json"]))

    async def pending_invites(self, user_id: int) -> list[str]:
        rows = await self.combat.pending_invites(user_id)
        return [str(row["session_id"]) for row in rows]

    async def action_log(self, session_id: str, user_id: int) -> list[str]:
        await self.view(session_id, user_id)
        rows = await self.combat.action_log(session_id)
        return [str(row["summary"]) for row in reversed(rows)]

    async def recover_expired(self) -> int:
        expired_rows = await self.combat.expired_sessions()
        recovered = 0
        for row in expired_rows:
            session_id = str(row["session_id"])
            session = await self.combat.session(session_id)
            if session is None:
                continue
            participants = tuple(
                sorted(
                    {
                        int(session["owner_user_id"]),
                        *(
                            {int(session["opponent_user_id"])}
                            if session["opponent_user_id"] is not None
                            else set()
                        ),
                    }
                )
            )
            async with multi_user_lock(*participants), self.db.transaction():
                for participant_id in participants:
                    await self.db.advisory_xact_lock(participant_id)
                await self.db.advisory_xact_lock(self._session_lock_id(session_id))
                current = await self.combat.session(session_id)
                if current is None or str(current["status"]) not in {
                    "active",
                    "invited",
                }:
                    continue
                state_json = str(current["state_json"])
                if str(current["status"]) == "active":
                    state = CombatEngine.from_json(state_json)
                    state.status = "expired"
                    state_json = CombatEngine.to_json(state)
                await self.combat.update_session(
                    session_id,
                    status="expired",
                    turn_user_id=None,
                    turn_number=int(current["turn_number"]),
                    state_json=state_json,
                    expires_at=to_db(utcnow()),
                )
                await self.combat.release_active(session_id)
                recovered += 1
        await self.deliver_pending_rewards()
        return recovered

    async def deliver_pending_rewards(self) -> int:
        if self.bus is None:
            return 0
        delivered = 0
        for row in await self.combat.pending_rewards():
            session_id = str(row["session_id"])
            user_id = int(row["user_id"])
            xp = int(row["xp_awarded"])
            if xp <= 0:
                await self.combat.mark_reward_delivered(session_id, user_id)
                delivered += 1
                continue
            successes = await self.bus.publish(
                XPGained(
                    user_id=user_id,
                    amount=xp,
                    source="combat",
                    idempotency_key=f"combat:{session_id}:{user_id}",
                )
            )
            if successes > 0:
                await self.combat.mark_reward_delivered(session_id, user_id)
                delivered += 1
        return delivered

    async def _queue_rewards(self, state: CombatState) -> None:
        if state.status != "won" or state.winner_user_id is None:
            return
        if state.mode == "pve":
            enemy = ENEMY_BY_ID[state.enemy_id or ""]
            await self.combat.add_reward(
                state.session_id, state.winner_user_id, enemy.xp_reward
            )
            return
        loser = next(
            unit
            for unit in state.units.values()
            if unit.user_id != state.winner_user_id
        )
        await self.combat.add_reward(state.session_id, state.winner_user_id, PVP_WIN_XP)
        if loser.user_id is not None:
            await self.combat.add_reward(state.session_id, loser.user_id, PVP_LOSS_XP)

    async def _replay_action(
        self, session_id: str, user_id: int, message_id: int
    ) -> CombatActionResult | None:
        row = await self.combat.action_by_message(message_id)
        if row is None:
            return None
        if str(row["session_id"]) != session_id or int(row["actor_user_id"]) != user_id:
            raise ValidationError(
                "✦ Энэ action мессеж өөр combat эсвэл тоглогчийнх байна."
            )
        return CombatActionResult(
            state=CombatEngine.from_json(str(row["state_json_after"])),
            summary=str(row["summary"]),
            replayed=True,
        )
