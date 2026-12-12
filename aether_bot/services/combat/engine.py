"""Pure turn-based combat rules with serializable state."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from core.exceptions import GameStateError, ValidationError
from services.rpg.world_service import CLASS_BY_ID, CONTENT_BY_REGION, REGION_BY_ID
from utils.data_loader import load_list

Element = Literal[
    "neutral",
    "tech",
    "storm",
    "nature",
    "shadow",
    "ice",
    "fire",
    "arcane",
    "void",
    "light",
]
Mode = Literal["pve", "pvp"]
CombatAction = Literal["attack", "defend", "ability", "flee"]
_ELEMENTS = frozenset(
    {
        "neutral",
        "tech",
        "storm",
        "nature",
        "shadow",
        "ice",
        "fire",
        "arcane",
        "void",
        "light",
    }
)
_SPECIALS = frozenset({"heavy_strike", "poison", "drain", "void_burst"})
_ADVANTAGE = {
    "fire": "nature",
    "nature": "storm",
    "storm": "ice",
    "ice": "fire",
    "light": "shadow",
    "shadow": "arcane",
    "arcane": "void",
    "void": "light",
    "tech": "arcane",
}
_CLASS_ELEMENT: dict[str, Element] = {
    "vanguard": "neutral",
    "assassin": "shadow",
    "arcanist": "arcane",
    "guardian": "light",
    "ranger": "nature",
    "technomancer": "tech",
}


@dataclass(frozen=True, slots=True)
class AbilityDefinition:
    id: str
    class_id: str
    name: str
    description: str
    mana_cost: int
    power: float
    element: Element
    effect: str
    cooldown_rounds: int


@dataclass(frozen=True, slots=True)
class EnemyDefinition:
    id: str
    region_id: str
    name: str
    threat: str
    min_level: int
    max_hp: int
    attack: int
    defense: int
    element: Element
    special_ability: str
    xp_reward: int
    icon: str


def load_abilities() -> tuple[AbilityDefinition, ...]:
    rows = load_list("rpg/class_abilities.json")
    abilities = tuple(AbilityDefinition(**row) for row in rows)
    if len(abilities) != len(CLASS_BY_ID):
        raise ValueError("Class бүрт нэг combat ability байх ёстой")
    if {ability.class_id for ability in abilities} != set(CLASS_BY_ID):
        raise ValueError("Class ability class ID-тай таарахгүй байна")
    if len({ability.id for ability in abilities}) != len(abilities):
        raise ValueError("Ability ID давхардсан байна")
    for ability in abilities:
        if (
            ability.mana_cost < 0
            or ability.power < 0
            or ability.cooldown_rounds < 0
            or ability.element not in _ELEMENTS
            or ability.effect not in {"stun", "bleed", "weaken", "heal_guard", "pierce"}
        ):
            raise ValueError(f"{ability.id} class ability утга буруу байна")
    return abilities


def load_enemies() -> tuple[EnemyDefinition, ...]:
    rows = load_list("rpg/enemies.json")
    enemies = tuple(EnemyDefinition(**row) for row in rows)
    by_id = {enemy.id: enemy for enemy in enemies}
    if len(enemies) < 50 or len(by_id) != len(enemies):
        raise ValueError("50-аас доошгүй, давхардалгүй enemy definition шаардлагатай")
    linked = {
        enemy.id for content in CONTENT_BY_REGION.values() for enemy in content.enemies
    }
    if linked != set(by_id):
        raise ValueError("Enemy catalog ба бүсийн холбоос таарахгүй байна")
    for enemy in enemies:
        region = REGION_BY_ID.get(enemy.region_id)
        if (
            region is None
            or enemy.min_level != region.min_level
            or enemy.max_hp <= 0
            or enemy.attack <= 0
            or enemy.defense < 0
            or enemy.xp_reward < 0
            or enemy.element not in _ELEMENTS
            or enemy.special_ability not in _SPECIALS
        ):
            raise ValueError(f"{enemy.id} enemy definition буруу байна")
    return enemies


ABILITIES = load_abilities()
ABILITY_BY_CLASS = {ability.class_id: ability for ability in ABILITIES}
ENEMIES = load_enemies()
ENEMY_BY_ID = {enemy.id: enemy for enemy in ENEMIES}


@dataclass(slots=True)
class StatusEffect:
    kind: str
    turns: int
    value: int = 0


@dataclass(slots=True)
class Combatant:
    key: str
    name: str
    user_id: int | None
    class_id: str | None
    is_player: bool
    max_hp: int
    hp: int
    max_mana: int
    mana: int
    strength: int
    agility: int
    intelligence: int
    attack: int
    defense: int
    critical_chance_pct: int
    resistance_pct: int
    element: Element
    ability_id: str | None = None
    ability_cooldown: int = 0
    special_ability: str | None = None
    guard_next: bool = False
    statuses: list[StatusEffect] = field(default_factory=list)


@dataclass(slots=True)
class CombatState:
    session_id: str
    mode: Mode
    region_id: str | None
    enemy_id: str | None
    players: tuple[str, ...]
    units: dict[str, Combatant]
    current_user_id: int
    turn_number: int = 0
    status: str = "active"
    winner_user_id: int | None = None
    log: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class TurnResult:
    state: CombatState
    messages: tuple[str, ...]


def player_combatant(user_id: int, class_id: str, level: int, name: str) -> Combatant:
    character_class = CLASS_BY_ID[class_id]
    ability = ABILITY_BY_CLASS[class_id]
    stats = character_class.stats
    level_bonus = max(0, level - 1)
    max_hp = stats["max_hp"] + level_bonus * 8
    max_mana = stats["max_mana"] + level_bonus
    return Combatant(
        key=f"player:{user_id}",
        name=name,
        user_id=user_id,
        class_id=class_id,
        is_player=True,
        max_hp=max_hp,
        hp=max_hp,
        max_mana=max_mana,
        mana=max_mana,
        strength=stats["strength"] + level_bonus // 10,
        agility=stats["agility"] + level_bonus // 10,
        intelligence=stats["intelligence"] + level_bonus // 10,
        attack=stats["strength"] * 2 + stats["agility"] // 2 + level_bonus // 2,
        defense=stats["defense"] + level_bonus // 3,
        critical_chance_pct=stats["critical_chance_pct"],
        resistance_pct=stats["resistance_pct"],
        element=_CLASS_ELEMENT[class_id],
        ability_id=ability.id,
    )


def enemy_combatant(enemy: EnemyDefinition) -> Combatant:
    return Combatant(
        key=f"enemy:{enemy.id}",
        name=enemy.name,
        user_id=None,
        class_id=None,
        is_player=False,
        max_hp=enemy.max_hp,
        hp=enemy.max_hp,
        max_mana=0,
        mana=0,
        strength=enemy.attack,
        agility=max(1, enemy.attack // 3),
        intelligence=enemy.attack // 2,
        attack=enemy.attack,
        defense=enemy.defense,
        critical_chance_pct=5,
        resistance_pct=10 if enemy.threat in {"high", "extreme"} else 0,
        element=enemy.element,
        special_ability=enemy.special_ability,
    )


class CombatEngine:
    """Pure turn resolver. It has no Discord, database, or repository imports."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()

    @staticmethod
    def start_pve(
        session_id: str, region_id: str, player: Combatant, enemy: Combatant
    ) -> CombatState:
        if player.user_id is None or enemy.user_id is not None:
            raise ValueError("PvE combatants have incompatible identities")
        return CombatState(
            session_id=session_id,
            mode="pve",
            region_id=region_id,
            enemy_id=enemy.key.removeprefix("enemy:"),
            players=(player.key,),
            units={player.key: player, enemy.key: enemy},
            current_user_id=player.user_id,
            log=[f"{player.name} vs {enemy.name} тулаан эхэллээ."],
        )

    @staticmethod
    def start_pvp(session_id: str, first: Combatant, second: Combatant) -> CombatState:
        if (
            first.user_id is None
            or second.user_id is None
            or first.user_id == second.user_id
        ):
            raise ValueError("PvP combatants have incompatible identities")
        return CombatState(
            session_id=session_id,
            mode="pvp",
            region_id=None,
            enemy_id=None,
            players=(first.key, second.key),
            units={first.key: first, second.key: second},
            current_user_id=first.user_id,
            log=[f"{first.name} vs {second.name} зөвшилцсөн тулаан эхэллээ."],
        )

    def act(
        self,
        state: CombatState,
        user_id: int,
        action: CombatAction,
    ) -> TurnResult:
        if state.status != "active":
            raise GameStateError("✦ Тулаан идэвхтэй биш байна.")
        actor_key = f"player:{user_id}"
        if user_id != state.current_user_id or actor_key not in state.units:
            raise GameStateError("✦ Одоо таны ээлж биш.")

        next_state = self.from_json(self.to_json(state))
        actor = next_state.units[actor_key]
        messages: list[str] = []
        self._tick(actor, messages)
        if actor.hp <= 0:
            if next_state.mode == "pvp":
                next_state.status = "won"
                next_state.winner_user_id = self._other_player(
                    next_state, user_id
                ).user_id
                messages.append(f"{actor.name} тулааныг үргэлжлүүлэх чадваргүй болов.")
            else:
                next_state.status = "lost"
                messages.append(f"{actor.name} тулааныг үргэлжлүүлэх чадваргүй болов.")
        elif action == "flee":
            if next_state.mode == "pvp":
                next_state.status = "won"
                next_state.winner_user_id = self._other_player(
                    next_state, user_id
                ).user_id
                messages.append(f"{actor.name} бууж өглөө.")
            else:
                next_state.status = "fled"
                messages.append(f"{actor.name} тулаанаас ухарлаа.")
        else:
            target = self._target_for(next_state, actor_key)
            if action == "attack":
                messages.append(
                    self._strike(actor, target, power=1.0, element="neutral")
                )
            elif action == "defend":
                actor.guard_next = True
                messages.append(f"{actor.name} дараагийн цохилтоос хамгааллаа.")
            elif action == "ability":
                messages.extend(self._ability(actor, target))
            else:
                raise ValidationError(
                    "✦ attack, defend, ability, flee-ийн нэгийг сонгоно уу."
                )
            self._resolve_winner(next_state, actor, target, messages)
            if next_state.status == "active" and next_state.mode == "pve":
                enemy = next_state.units[self._enemy_key(next_state)]
                messages.extend(
                    self._enemy_turn(enemy, actor, next_state.turn_number + 1)
                )
                if enemy.hp <= 0:
                    self._resolve_winner(next_state, actor, enemy, messages)
                else:
                    self._resolve_winner(next_state, enemy, actor, messages)
            elif next_state.status == "active":
                next_state.current_user_id = (
                    self._other_player(next_state, user_id).user_id or 0
                )

        next_state.turn_number += 1
        next_state.log.extend(messages)
        next_state.log = next_state.log[-30:]
        return TurnResult(next_state, tuple(messages))

    def _ability(self, actor: Combatant, target: Combatant) -> list[str]:
        if actor.class_id is None or actor.ability_id is None:
            raise GameStateError("✦ Энэ дүр combat ability бүртгэлгүй байна.")
        ability = ABILITY_BY_CLASS[actor.class_id]
        if ability.id != actor.ability_id:
            raise GameStateError("✦ Combat ability төлөв зөрсөн байна.")
        if actor.ability_cooldown > 0:
            raise GameStateError(
                f"✦ {ability.name} дахин ашиглахад {actor.ability_cooldown} ээлж байна."
            )
        if actor.mana < ability.mana_cost:
            raise ValidationError(f"✦ {ability.name}-д MP хүрэлцэхгүй.")
        actor.mana -= ability.mana_cost
        actor.ability_cooldown = ability.cooldown_rounds + 1
        if ability.effect == "heal_guard":
            heal = max(1, actor.max_hp // 5)
            actor.hp = min(actor.max_hp, actor.hp + heal)
            actor.guard_next = True
            return [
                f"{actor.name} {ability.name} хэрэглэж {heal} HP нөхөн, хамгаалалт үүсгэв."
            ]
        ignore_defense = 0.6 if ability.effect == "pierce" else 0.0
        message = self._strike(
            actor,
            target,
            power=ability.power,
            element=ability.element,
            ignore_defense=ignore_defense,
            crit_bonus=10 if actor.class_id == "assassin" else 0,
        )
        if ability.effect in {"stun", "bleed", "weaken"}:
            turns = 1 if ability.effect == "stun" else 2
            target.statuses.append(
                StatusEffect(
                    kind=ability.effect,
                    turns=turns,
                    value=max(1, actor.attack // 5),
                )
            )
            message += f" {target.name} дээр {ability.effect} нөлөө тавигдав."
        return [f"{ability.name}: {message}"]

    def _enemy_turn(
        self, enemy: Combatant, player: Combatant, round_number: int
    ) -> list[str]:
        messages: list[str] = []
        if any(effect.kind == "stun" for effect in enemy.statuses):
            enemy.statuses = [
                effect for effect in enemy.statuses if effect.kind != "stun"
            ]
            messages.append(f"{enemy.name} stun-д орж ээлжээ алдлаа.")
            return messages
        self._tick(enemy, messages)
        if enemy.hp <= 0:
            return messages

        special = round_number % 3 == 0 and enemy.special_ability is not None
        power = (
            1.45
            if special and enemy.special_ability in {"heavy_strike", "void_burst"}
            else 1.0
        )
        element = enemy.element if special else "neutral"
        messages.append(self._strike(enemy, player, power=power, element=element))
        if special and enemy.special_ability == "poison":
            player.statuses.append(
                StatusEffect(kind="poison", turns=2, value=max(1, enemy.attack // 8))
            )
            messages.append(f"{player.name} хорын нөлөөнд орлоо.")
        elif special and enemy.special_ability == "drain":
            heal = max(1, enemy.max_hp // 20)
            enemy.hp = min(enemy.max_hp, enemy.hp + heal)
            messages.append(f"{enemy.name} {heal} HP нөхөн сэргээв.")
        return messages

    def _strike(
        self,
        attacker: Combatant,
        target: Combatant,
        *,
        power: float,
        element: str,
        ignore_defense: float = 0.0,
        crit_bonus: int = 0,
    ) -> str:
        weakened = sum(
            status.value for status in attacker.statuses if status.kind == "weaken"
        )
        damage = max(1, attacker.attack - weakened) * power
        defense = target.defense * (1.0 - ignore_defense)
        if element != "neutral":
            if _ADVANTAGE.get(element) == target.element:
                damage *= 1.25
            elif _ADVANTAGE.get(target.element) == element:
                damage *= 0.8
            damage *= 1.0 - target.resistance_pct / 200.0
        critical = (
            self.rng.random()
            < min(100, attacker.critical_chance_pct + crit_bonus) / 100
        )
        if critical:
            damage *= 1.5
        damage = max(1, round(damage - defense * 0.4))
        if target.guard_next:
            damage = max(1, damage // 2)
            target.guard_next = False
        target.hp = max(0, target.hp - damage)
        label = "critical цохилт" if critical else "цохилт"
        return f"{attacker.name} {target.name}-д {damage} damage өглөө ({label})."

    @staticmethod
    def _tick(unit: Combatant, messages: list[str]) -> None:
        remaining: list[StatusEffect] = []
        for status in unit.statuses:
            if status.kind in {"bleed", "poison"} and status.turns > 0:
                unit.hp = max(0, unit.hp - status.value)
                messages.append(
                    f"{unit.name} {status.kind}-оос {status.value} damage авлаа."
                )
            status.turns -= 1
            if status.turns > 0:
                remaining.append(status)
        unit.statuses = remaining
        if unit.ability_cooldown > 0:
            unit.ability_cooldown -= 1

    @staticmethod
    def _target_for(state: CombatState, actor_key: str) -> Combatant:
        target_key = (
            CombatEngine._enemy_key(state)
            if state.mode == "pve"
            else next(key for key in state.players if key != actor_key)
        )
        return state.units[target_key]

    @staticmethod
    def _enemy_key(state: CombatState) -> str:
        for key, unit in state.units.items():
            if not unit.is_player:
                return key
        raise GameStateError("✦ Тулаанд дайсан олдсонгүй.")

    @staticmethod
    def _other_player(state: CombatState, user_id: int) -> Combatant:
        for key in state.players:
            unit = state.units[key]
            if unit.user_id != user_id:
                return unit
        raise GameStateError("✦ Өрсөлдөгч олдсонгүй.")

    @staticmethod
    def _resolve_winner(
        state: CombatState,
        attacker: Combatant,
        target: Combatant,
        messages: list[str],
    ) -> None:
        if target.hp > 0:
            return
        if state.mode == "pve":
            state.status = "won" if attacker.is_player else "lost"
            state.winner_user_id = attacker.user_id
        else:
            state.status = "won"
            state.winner_user_id = attacker.user_id
        messages.append(f"{target.name} тулаанаас унав.")

    @staticmethod
    def to_json(state: CombatState) -> str:
        payload = asdict(state)
        payload["players"] = list(state.players)
        return json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        )

    @staticmethod
    def from_json(payload: str) -> CombatState:
        raw: dict[str, Any] = json.loads(payload)
        units = {
            key: Combatant(
                **{
                    **value,
                    "statuses": [
                        StatusEffect(**status) for status in value["statuses"]
                    ],
                }
            )
            for key, value in raw["units"].items()
        }
        return CombatState(
            session_id=str(raw["session_id"]),
            mode=raw["mode"],
            region_id=raw["region_id"],
            enemy_id=raw["enemy_id"],
            players=tuple(raw["players"]),
            units=units,
            current_user_id=int(raw["current_user_id"]),
            turn_number=int(raw["turn_number"]),
            status=str(raw["status"]),
            winner_user_id=raw["winner_user_id"],
            log=list(raw["log"]),
        )
