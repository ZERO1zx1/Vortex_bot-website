from __future__ import annotations

import random

from services.combat.engine import (
    ABILITIES,
    ENEMIES,
    CombatEngine,
    StatusEffect,
    enemy_combatant,
    player_combatant,
)


def test_combat_catalogs_cover_six_classes_and_fifty_region_enemies() -> None:
    assert len(ABILITIES) == 6
    assert len(ENEMIES) >= 50
    assert len({enemy.id for enemy in ENEMIES}) == len(ENEMIES)
    assert len({ability.class_id for ability in ABILITIES}) == 6


def test_same_seed_produces_the_same_turn_result() -> None:
    enemy_definition = next(
        item for item in ENEMIES if item.region_id == "neon-district"
    )
    first = CombatEngine(random.Random(77))
    second = CombatEngine(random.Random(77))
    first_state = first.start_pve(
        "same-seed",
        "neon-district",
        player_combatant(800, "assassin", 5, "Ari"),
        enemy_combatant(enemy_definition),
    )
    second_state = second.start_pve(
        "same-seed",
        "neon-district",
        player_combatant(800, "assassin", 5, "Ari"),
        enemy_combatant(enemy_definition),
    )

    first_result = first.act(first_state, 800, "attack")
    second_result = second.act(second_state, 800, "attack")

    assert first_result.messages == second_result.messages
    assert first.to_json(first_result.state) == second.to_json(second_result.state)


def test_enemy_defeated_by_its_own_poison_tick_ends_with_player_victory() -> None:
    engine = CombatEngine(random.Random(4))
    enemy = enemy_combatant(
        next(item for item in ENEMIES if item.region_id == "neon-district")
    )
    enemy.hp = 1
    enemy.statuses.append(StatusEffect(kind="poison", turns=1, value=1))
    state = engine.start_pve(
        "poison-finish",
        "neon-district",
        player_combatant(801, "vanguard", 1, "Ari"),
        enemy,
    )

    result = engine.act(state, 801, "defend")

    assert result.state.status == "won"
    assert result.state.winner_user_id == 801
    assert result.state.units[enemy.key].hp == 0


def test_pvp_flee_awards_the_win_to_the_other_player() -> None:
    engine = CombatEngine(random.Random(5))
    first = player_combatant(802, "vanguard", 1, "Ari")
    second = player_combatant(803, "ranger", 1, "Bora")
    state = engine.start_pvp("pvp-flee", first, second)

    result = engine.act(state, 802, "flee")

    assert result.state.status == "won"
    assert result.state.winner_user_id == 803


def test_pvp_status_effect_defeat_awards_the_win_to_the_other_player() -> None:
    engine = CombatEngine(random.Random(6))
    first = player_combatant(804, "vanguard", 1, "Ari")
    second = player_combatant(805, "ranger", 1, "Bora")
    first.hp = 1
    first.statuses.append(StatusEffect(kind="poison", turns=1, value=1))
    state = engine.start_pvp("pvp-poison", first, second)

    result = engine.act(state, 804, "attack")

    assert result.state.status == "won"
    assert result.state.winner_user_id == 805
