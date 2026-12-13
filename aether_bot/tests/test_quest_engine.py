import asyncio

import pytest

from core.event_bus import EventBus, QuestProgress
from core.exceptions import ValidationError
from services.rpg.level_service import LevelService
from services.rpg.quest_service import QUESTS, QuestService


async def test_chain_stage_replay_and_concurrent_claim(db):
    bus = EventBus()
    levels = LevelService(db)
    quests = QuestService(db, levels, bus)
    qid = "neon-district-story"
    await quests.accept(42, qid)
    quest = QUESTS[qid]
    for index, stage in enumerate(quest.stages):
        for i in range(stage.count):
            event = QuestProgress(
                user_id=42, quest_key=stage.key, idempotency_key=f"{index}:{i}"
            )
            await asyncio.gather(bus.publish(event), bus.publish(event))
    assert (await quests.state(42, qid))["status"] == "ready"
    await asyncio.gather(quests.claim(42, qid), quests.claim(42, qid))
    assert await db.fetchval("SELECT COUNT(*) FROM xp_awards") == 1
    assert (await QuestService(db, levels, EventBus()).state(42, qid))[
        "status"
    ] == "claimed"


async def test_locked_and_early_claim(db):
    quests = QuestService(db, LevelService(db), EventBus())
    with pytest.raises(ValidationError):
        await quests.accept(1, "cyber-ruins-story")
    await quests.accept(1, "neon-district-story")
    with pytest.raises(ValidationError):
        await quests.claim(1, "neon-district-story")
    assert len(QUESTS) >= 50
