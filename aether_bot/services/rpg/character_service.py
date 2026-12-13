"""Anime character rolls, collection, and wishes."""

from __future__ import annotations

import random
from dataclasses import dataclass

from core.database import Database
from core.exceptions import ActionCooldownError, InsufficientFundsError, ValidationError
from core.locks import user_lock
from repositories.character_repo import CharacterRepository
from repositories.cooldown_repo import CooldownRepository
from repositories.log_repo import LogRepository
from repositories.user_repo import UserRepository
from utils.data_loader import load_list

ROLL_COST = 150
ROLL_COOLDOWN_SEC = 15 * 60
DAILY_ROLL_COOLDOWN_SEC = 24 * 60 * 60
DUPLICATE_REFUND = 40
MAX_WISHES = 5
RARITY_WEIGHTS = {"common": 20, "rare": 8, "epic": 3, "legendary": 1}


@dataclass(frozen=True, slots=True)
class Character:
    id: str
    name: str
    series: str
    rarity: str
    icon: str
    bio: str = ""


def catalog() -> tuple[Character, ...]:
    rows = load_list("anime/characters.json")
    return tuple(Character(**row) for row in rows)


CHARACTERS = catalog()
CHARACTER_BY_ID = {character.id: character for character in CHARACTERS}


@dataclass(frozen=True, slots=True)
class RollResult:
    character: Character
    duplicate: bool
    cost: int
    wallet: int
    wished: bool


class CharacterService:
    def __init__(
        self,
        db: Database,
        *,
        users: UserRepository | None = None,
        characters: CharacterRepository | None = None,
        cooldowns: CooldownRepository | None = None,
        logs: LogRepository | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.db = db
        self.users = users or UserRepository(db)
        self.characters = characters or CharacterRepository(db)
        self.cooldowns = cooldowns or CooldownRepository(db)
        self.logs = logs or LogRepository(db)
        self.rng = rng or random.Random()

    async def roll(self, user_id: int, message_id: int) -> RollResult:
        return await self._roll(user_id, message_id, free=False)

    async def daily_roll(self, user_id: int, message_id: int) -> RollResult:
        return await self._roll(user_id, message_id, free=True)

    async def _roll(self, user_id: int, message_id: int, *, free: bool) -> RollResult:
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            user = await self.users.get_or_create(user_id)
            previous = await self.characters.roll_by_message(message_id)
            if previous is not None:
                if int(previous["user_id"]) != user_id:
                    raise ValidationError("✦ Энэ сугалалт өөр тоглогчийнх байна.")
                character = CHARACTER_BY_ID[str(previous["character_id"])]
                return RollResult(
                    character,
                    bool(previous["duplicate"]),
                    int(previous["cost"]),
                    user.wallet,
                    character.id in await self.characters.wishes(user_id),
                )
            cooldown_key = "character_daily" if free else "character_roll"
            remaining = await self.cooldowns.remaining(user_id, cooldown_key)
            if remaining > 0:
                raise ActionCooldownError(cooldown_key, remaining)
            cost = 0 if free else ROLL_COST
            if user.wallet < cost:
                raise InsufficientFundsError()
            wished_ids = set(await self.characters.wishes(user_id))
            weights = [
                RARITY_WEIGHTS[character.rarity]
                * (3 if character.id in wished_ids else 1)
                for character in CHARACTERS
            ]
            character = self.rng.choices(CHARACTERS, weights=weights, k=1)[0]
            if cost and not await self.users.spend_wallet(user_id, cost):
                raise InsufficientFundsError()
            duplicate = await self.characters.add_copy(user_id, character.id)
            if duplicate:
                await self.users.credit_wallet(user_id, DUPLICATE_REFUND)
            await self.characters.save_roll(
                message_id, user_id, character.id, cost, duplicate
            )
            await self.cooldowns.set_for(
                user_id,
                cooldown_key,
                DAILY_ROLL_COOLDOWN_SEC if free else ROLL_COOLDOWN_SEC,
            )
            refreshed = await self.users.get_or_create(user_id)
            await self.logs.record_transaction(
                user_id,
                -cost + (DUPLICATE_REFUND if duplicate else 0),
                "character_roll",
                refreshed.wallet,
                {"character_id": character.id, "duplicate": duplicate},
            )
            return RollResult(
                character,
                duplicate,
                cost,
                refreshed.wallet,
                character.id in wished_ids,
            )

    async def collection(self, user_id: int) -> list[tuple[Character, int]]:
        rows = await self.characters.owned(user_id)
        return [
            (CHARACTER_BY_ID[str(row["character_id"])], int(row["copies"]))
            for row in rows
            if str(row["character_id"]) in CHARACTER_BY_ID
        ]

    async def wishes(self, user_id: int) -> list[Character]:
        return [
            CHARACTER_BY_ID[id]
            for id in await self.characters.wishes(user_id)
            if id in CHARACTER_BY_ID
        ]

    async def wish(self, user_id: int, character_id: str) -> bool:
        key = character_id.strip().lower()
        if key not in CHARACTER_BY_ID:
            raise ValidationError(
                "✦ Ийм дүр байхгүй. `a!characters`-аас ID-г харна уу."
            )
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            await self.users.get_or_create(user_id)
            current = await self.characters.wishes(user_id)
            if key in current:
                await self.characters.remove_wish(user_id, key)
                return False
            if len(current) >= MAX_WISHES:
                raise ValidationError(
                    "✦ Хүслийн жагсаалт дүүрсэн (5). Нэгийг нь хасаад дахин оролдоно уу."
                )
            await self.characters.add_wish(user_id, key)
            return True

    async def gift(
        self, sender_id: int, recipient_id: int, character_id: str, message_id: int
    ) -> bool:
        key = character_id.strip().lower()
        if sender_id == recipient_id:
            raise ValidationError("✦ Өөртөө дүр бэлэглэх боломжгүй.")
        if key not in CHARACTER_BY_ID:
            raise ValidationError(
                "✦ Ийм дүр байхгүй. `a!characters`-аас ID-г харна уу."
            )
        low, high = sorted((sender_id, recipient_id))
        async with user_lock(low), user_lock(high), self.db.transaction():
            await self.db.advisory_xact_lock(low)
            await self.db.advisory_xact_lock(high)
            previous = await self.characters.gift_by_message(message_id)
            if previous is not None:
                if (
                    int(previous["sender_id"]),
                    int(previous["recipient_id"]),
                    str(previous["character_id"]),
                ) != (sender_id, recipient_id, key):
                    raise ValidationError("✦ Энэ бэлэглэлтийн дугаар өмнө ашиглагдсан.")
                return False
            await self.users.get_or_create(sender_id)
            await self.users.get_or_create(recipient_id)
            if not await self.characters.remove_copy(sender_id, key):
                raise ValidationError("✦ Танд энэ дүр байхгүй.")
            await self.characters.add_copy(recipient_id, key)
            await self.characters.save_gift(message_id, sender_id, recipient_id, key)
            return True
