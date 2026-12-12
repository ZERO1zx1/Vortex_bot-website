from __future__ import annotations

import asyncio

import pytest

from core.event_bus import EventBus
from core.exceptions import GameStateError, ValidationError
from repositories.user_repo import UserRepository
from services.combat.engine import ENEMIES
from services.games.combat_service import CombatService
from services.rpg.level_service import LevelService
from services.rpg.world_service import WorldService


async def test_expired_combat_persists_terminal_state_and_releases_player(db) -> None:
    users = UserRepository(db)
    world = WorldService(db, users=users)
    await world.start(701, "vanguard")
    service = CombatService(db, world=world, users=users)
    enemy = next(item for item in ENEMIES if item.region_id == "neon-district")
    initial = await service.start_pve(701, enemy.id, 7001, "Ari")

    await db.execute(
        "UPDATE combat_sessions SET expires_at = ? WHERE session_id = ?",
        ("2000-01-01 00:00:00", initial.session_id),
    )
    assert await service.recover_expired() == 1

    assert await service.combat.active_session(701) is None
    expired = await service.view(initial.session_id, 701)
    assert expired.status == "expired"


async def test_expired_pvp_invite_commits_expiration_before_returning_error(
    db, monkeypatch
) -> None:
    users = UserRepository(db)
    world = WorldService(db, users=users)
    await world.start(709, "vanguard")
    await world.start(710, "ranger")
    service = CombatService(db, world=world, users=users)
    session_id = await service.challenge(709, 710, 7013)
    await db.execute(
        "UPDATE combat_sessions SET expires_at = ? WHERE session_id = ?",
        ("2000-01-01 00:00:00", session_id),
    )

    async def no_expired_sessions():
        return []

    monkeypatch.setattr(service.combat, "expired_sessions", no_expired_sessions)
    with pytest.raises(GameStateError, match="урилгын хугацаа дууссан"):
        await service.accept(session_id, 710, 7014, "Bora")

    session = await service.combat.session(session_id)
    assert session is not None and session["status"] == "expired"


async def test_pve_victory_reward_is_idempotent_for_replayed_discord_action(db) -> None:
    users = UserRepository(db)
    world = WorldService(db, users=users)
    await world.start(702, "vanguard")
    service = CombatService(db, world=world, users=users)
    enemy = next(item for item in ENEMIES if item.region_id == "neon-district")
    state = await service.start_pve(702, enemy.id, 7002, "Ari")
    state.units[f"enemy:{enemy.id}"].hp = 1
    session = await service.combat.session(state.session_id)
    assert session is not None
    await service.combat.update_session(
        state.session_id,
        status="active",
        turn_user_id=702,
        turn_number=state.turn_number,
        state_json=service.engine.to_json(state),
        expires_at=str(session["expires_at"]),
    )
    before = await users.get(702)
    assert before is not None

    results = await asyncio.gather(
        service.act(state.session_id, 702, 7003, "attack"),
        service.act(state.session_id, 702, 7003, "attack"),
    )

    after = await users.get(702)
    assert sorted(result.replayed for result in results) == [False, True]
    assert all(result.state.status == "won" for result in results)
    assert after is not None and after.xp == before.xp
    assert await service.combat.reward_count(state.session_id) == 1
    assert len(await service.combat.pending_rewards()) == 1

    bus = EventBus()
    levels = LevelService(db, users=users, event_bus=bus)
    levels.subscribe(bus)
    restarted = CombatService(db, world=world, users=users, event_bus=bus)
    assert await restarted.deliver_pending_rewards() == 1
    rewarded = await users.get(702)
    assert rewarded is not None and rewarded.xp == before.xp + enemy.xp_reward
    assert await restarted.combat.pending_rewards() == []
    replay = await restarted.act(state.session_id, 702, 7003, "attack")
    after_replay = await users.get(702)
    assert replay.replayed is True
    assert after_replay is not None and after_replay.xp == rewarded.xp


async def test_pvp_requires_the_invited_player_to_accept_before_actions(db) -> None:
    users = UserRepository(db)
    world = WorldService(db, users=users)
    await world.start(703, "vanguard")
    await world.start(704, "ranger")
    service = CombatService(db, world=world, users=users)

    session_id = await service.challenge(703, 704, 7004)
    assert await service.current(703) is None
    with pytest.raises(ValidationError, match="танд зориулагдаагүй"):
        await service.accept(session_id, 705, 7005, "Eve")
    assert await service.current(703) is None

    accepted = await service.accept(session_id, 704, 7006, "Bora")
    assert accepted.state.mode == "pvp"
    assert accepted.state.current_user_id == 703
    with pytest.raises(GameStateError, match="Одоо таны ээлж биш"):
        await service.act(session_id, 704, 7007, "attack")


async def test_active_combat_state_resumes_after_service_recreation(db) -> None:
    users = UserRepository(db)
    world = WorldService(db, users=users)
    await world.start(708, "guardian")
    original = CombatService(db, world=world, users=users)
    enemy = next(item for item in ENEMIES if item.region_id == "neon-district")
    started = await original.start_pve(708, enemy.id, 7011, "Ari")
    acted = await original.act(started.session_id, 708, 7012, "defend")

    restarted = CombatService(db, world=world, users=users)
    resumed = await restarted.current(708)

    assert resumed is not None
    assert restarted.engine.to_json(resumed) == original.engine.to_json(acted.state)


async def test_pvp_surrender_delivers_winner_and_participation_xp(db) -> None:
    users = UserRepository(db)
    bus = EventBus()
    levels = LevelService(db, users=users, event_bus=bus)
    levels.subscribe(bus)
    world = WorldService(db, users=users, event_bus=bus)
    await world.start(706, "vanguard")
    await world.start(707, "ranger")
    service = CombatService(db, world=world, users=users, event_bus=bus)
    session_id = await service.challenge(706, 707, 7008)
    accepted = await service.accept(session_id, 707, 7009, "Bora")

    surrendered = await service.act(accepted.state.session_id, 706, 7010, "flee")

    first = await users.get(706)
    second = await users.get(707)
    assert surrendered.state.status == "won"
    assert surrendered.state.winner_user_id == 707
    assert first is not None and first.xp == 10
    assert second is not None and second.xp == 30
