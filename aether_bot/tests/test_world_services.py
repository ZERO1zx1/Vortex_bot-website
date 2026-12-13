from __future__ import annotations

import asyncio
import random
from typing import cast

import pytest

import config
from core.event_bus import (
    EventBus,
    RegionDiscovered,
    ResourceCollected,
    StoryDiscovered,
    WorldEncountered,
)
from core.exceptions import ActionCooldownError, ValidationError
from repositories.cooldown_repo import CooldownRepository
from repositories.user_repo import UserRepository
from services.rpg.level_service import LevelService
from services.rpg.world_service import (
    CLASS_BY_ID,
    CONTENT_BY_REGION,
    REGION_BY_ID,
    RESOURCE_BY_ID,
    WorldService,
    load_classes,
    load_region_content,
    load_regions,
)


class EncounterPicker:
    def __init__(self, encounter_type: str) -> None:
        self.encounter_type = encounter_type

    def choice(self, seq: list[tuple[str, str]]) -> tuple[str, str]:
        return next(item for item in seq if item[0] == self.encounter_type)


def test_class_and_region_catalogs_are_validated_and_complete() -> None:
    classes = load_classes()
    regions = load_regions()
    assert len(classes) == 6
    assert len({item.id for item in classes}) == len(classes)
    assert len(regions) == 10
    assert len({item.id for item in regions}) == len(regions)
    assert regions[0].id == "neon-district"
    assert regions[-1].min_level == 160
    assert set(CLASS_BY_ID) == {
        "vanguard",
        "assassin",
        "arcanist",
        "guardian",
        "ranger",
        "technomancer",
    }
    assert set(REGION_BY_ID) == {item.id for item in regions}
    assert config.MAX_LEVEL >= max(item.min_level for item in regions)
    content = load_region_content()
    assert len(content) == 10
    assert len({item.npc.id for item in content}) == 10
    assert sum(len(item.resources) for item in content) >= 20
    assert sum(len(item.enemies) for item in content) >= 20
    assert set(CONTENT_BY_REGION) == set(REGION_BY_ID)


async def test_legacy_player_is_not_backfilled_and_progress_is_preserved(db) -> None:
    users = UserRepository(db)
    await users.get_or_create(501)
    await users.set_level_xp(501, 27, 1234)
    await users.grant_skill_points(501, 9)
    await users.credit_wallet(501, 700)
    before = await users.get(501)
    assert before is not None

    service = WorldService(db, users=users)
    assert await service.profile(501) is None
    with pytest.raises(ValidationError, match="a!start"):
        await service.travel(501, "neon-district")
    assert await service.profile(501) is None

    profile = await service.start(501, "RANGER")
    after = await users.get(501)
    assert profile.class_id == "ranger"
    assert profile.region_id == "neon-district"
    assert after is not None
    assert (after.wallet, after.bank, after.level, after.xp, after.skill_points) == (
        before.wallet,
        before.bank,
        before.level,
        before.xp,
        before.skill_points,
    )
    assert await service.discoveries(501) == ["neon-district"]


async def test_character_onboarding_is_once_only_and_region_is_level_gated(db) -> None:
    users = UserRepository(db)
    await users.get_or_create(502)
    service = WorldService(db, users=users)

    with pytest.raises(ValidationError, match="Lv.10"):
        await service.start(502, "vanguard", "cyber-ruins")
    assert await service.profile(502) is None

    created = await service.start(502, "vanguard")
    with pytest.raises(ValidationError, match="аль хэдийн үүссэн"):
        await service.start(502, "assassin")
    with pytest.raises(ValidationError, match="Lv.10"):
        await service.travel(502, "cyber-ruins")
    assert await service.profile(502) == created

    await users.set_level_xp(502, 10, 0)
    moved = await service.travel(502, "cyber-ruins")
    assert moved.region_id == "cyber-ruins"
    assert await service.travel(502, "cyber-ruins") == moved
    assert await service.discoveries(502) == ["neon-district", "cyber-ruins"]


async def test_region_discovery_event_only_fires_on_first_visit(db) -> None:
    users = UserRepository(db)
    await users.get_or_create(503)
    events: list[RegionDiscovered] = []
    bus = EventBus()

    async def record(event: RegionDiscovered) -> None:
        events.append(event)

    bus.subscribe(RegionDiscovered, record)
    service = WorldService(db, users=users, event_bus=bus)
    await service.start(503, "arcanist")
    await users.set_level_xp(503, 10, 0)
    await service.travel(503, "cyber-ruins")
    await service.travel(503, "cyber-ruins")

    assert [(event.user_id, event.region_id) for event in events] == [
        (503, "neon-district"),
        (503, "cyber-ruins"),
    ]


async def test_level_progression_and_world_gates_support_level_200(db) -> None:
    from services.rpg.level_service import LevelService

    users = UserRepository(db)
    result = await LevelService(db, users=users).award_xp(504, 10**9)
    assert result.new_level == 200
    assert result.skill_points_awarded == 398
    assert len(WorldService.unlocked_regions(result.new_level)) == 10


async def test_exploration_is_atomic_idempotent_and_emits_progress_events(db) -> None:
    users = UserRepository(db)
    await users.get_or_create(505)
    bus = EventBus()
    level_service = LevelService(db, users=users, event_bus=bus)
    level_service.subscribe(bus)
    events: list[object] = []

    async def record(event: object) -> None:
        events.append(event)

    bus.subscribe(WorldEncountered, record)
    bus.subscribe(ResourceCollected, record)
    bus.subscribe(StoryDiscovered, record)
    service = WorldService(
        db,
        users=users,
        cooldowns=CooldownRepository(db),
        event_bus=bus,
        rng=cast(random.Random, EncounterPicker("resource")),
    )
    await service.start(505, "technomancer")
    first, replay = await asyncio.gather(
        service.explore(505, 200505), service.explore(505, 200505)
    )

    assert sorted((first.replayed, replay.replayed)) == [False, True]
    result = first if not first.replayed else replay
    assert result.encounter_type == "resource"
    assert result.xp_awarded == config.WORLD_EXPLORE_XP
    assert result.story_scene is not None
    assert result.material_id is not None
    assert await service.materials(505) == [(RESOURCE_BY_ID[result.material_id], 1)]
    player = await users.get(505)
    assert player is not None and player.xp == config.WORLD_EXPLORE_XP
    assert sum(isinstance(event, WorldEncountered) for event in events) == 1
    assert sum(isinstance(event, ResourceCollected) for event in events) == 1
    assert sum(isinstance(event, StoryDiscovered) for event in events) == 1
    with pytest.raises(ActionCooldownError):
        await service.explore(505, 200506)


async def test_exploration_discovers_hidden_location_only_once(db) -> None:
    users = UserRepository(db)
    await users.get_or_create(506)
    cooldowns = CooldownRepository(db)
    service = WorldService(
        db,
        users=users,
        cooldowns=cooldowns,
        rng=cast(random.Random, EncounterPicker("location")),
    )
    await service.start(506, "ranger")
    first = await service.explore(506, 200601)
    assert first.encounter_type == "location"
    assert first.encounter_id in await service.discoveries(506)
    await cooldowns.clear(506, "world_explore")
    service.rng = cast(random.Random, EncounterPicker("resource"))
    second = await service.explore(506, 200602)
    assert second.encounter_type == "resource"
    assert (await service.discoveries(506)).count(first.encounter_id) == 1
