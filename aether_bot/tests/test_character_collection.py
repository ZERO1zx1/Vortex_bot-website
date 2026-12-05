from __future__ import annotations

import random

import pytest

from core.exceptions import ActionCooldownError, InsufficientFundsError, ValidationError
from repositories.character_repo import CharacterRepository
from repositories.cooldown_repo import CooldownRepository
from repositories.log_repo import LogRepository
from repositories.user_repo import UserRepository
from services.rpg.character_service import (
    CHARACTER_BY_ID,
    CHARACTERS,
    CharacterService,
)


@pytest.fixture
def collection(db):
    return CharacterService(
        db,
        users=UserRepository(db),
        characters=CharacterRepository(db),
        cooldowns=CooldownRepository(db),
        logs=LogRepository(db),
        rng=random.Random(7),
    )


async def test_roll_spends_once_and_cooldown(db, collection) -> None:
    first = await collection.roll(101, 901)
    assert first.character.id in CHARACTER_BY_ID
    assert first.wallet == 350
    assert len(await collection.collection(101)) == 1
    repeat = await collection.roll(101, 901)
    assert repeat.character.id == first.character.id
    assert repeat.wallet == first.wallet
    assert await db.fetchval("SELECT COUNT(*) FROM character_rolls") == 1
    with pytest.raises(ActionCooldownError):
        await collection.roll(101, 902)


async def test_wishes_toggle_and_limit(collection) -> None:
    for character in CHARACTERS[:5]:
        assert await collection.wish(202, character.id)
    assert len(await collection.wishes(202)) == 5
    with pytest.raises(ValidationError):
        await collection.wish(202, CHARACTERS[5].id)
    assert not await collection.wish(202, CHARACTERS[0].id)
    assert await collection.wish(202, CHARACTERS[5].id)


async def test_roll_rejects_insufficient_funds_and_foreign_message(
    db, collection
) -> None:
    await collection.roll(301, 903)
    with pytest.raises(ValidationError):
        await collection.roll(302, 903)
    await collection.users.get_or_create(302)
    await db.execute("UPDATE users SET wallet = 0 WHERE user_id = ?", (302,))
    with pytest.raises(InsufficientFundsError):
        await collection.roll(302, 904)
    assert await db.fetchval("SELECT COUNT(*) FROM character_rolls") == 1


async def test_daily_roll_is_free_and_once_per_day(db, collection) -> None:
    result = await collection.daily_roll(401, 905)
    assert result.cost == 0
    assert result.wallet == 500
    with pytest.raises(ActionCooldownError):
        await collection.daily_roll(401, 906)
    assert (await collection.roll(401, 907)).cost == 150
    assert await db.fetchval("SELECT COUNT(*) FROM character_rolls") == 2


async def test_gift_is_atomic_and_idempotent(db, collection) -> None:
    rolled = await collection.daily_roll(501, 908)
    key = rolled.character.id
    assert await collection.gift(501, 502, key, 909)
    assert not await collection.gift(501, 502, key, 909)
    assert await collection.collection(501) == []
    assert (await collection.collection(502))[0][0].id == key
    with pytest.raises(ValidationError):
        await collection.gift(501, 502, key, 910)
    assert await db.fetchval("SELECT COUNT(*) FROM character_gifts") == 1
