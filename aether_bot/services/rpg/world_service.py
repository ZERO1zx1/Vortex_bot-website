"""Data-driven player classes, regions, onboarding, and travel."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import config
from core.database import Database, Row
from core.event_bus import (
    EventBus,
    RegionDiscovered,
    ResourceCollected,
    StoryDiscovered,
    WorldEncountered,
    XPGained,
)
from core.exceptions import ActionCooldownError, ValidationError
from core.locks import user_lock
from repositories.cooldown_repo import CooldownRepository
from repositories.user_repo import UserRepository
from repositories.world_repo import WorldRepository
from utils.data_loader import load_list

_CLASS_STAT_KEYS = frozenset(
    {
        "strength",
        "agility",
        "intelligence",
        "defense",
        "critical_chance_pct",
        "resistance_pct",
        "max_hp",
        "max_mana",
    }
)


@dataclass(frozen=True, slots=True)
class CharacterClass:
    id: str
    name: str
    icon: str
    role: str
    description: str
    stats: dict[str, int]


@dataclass(frozen=True, slots=True)
class Region:
    id: str
    name: str
    icon: str
    min_level: int
    recommended_level: int
    theme: str
    description: str


@dataclass(frozen=True, slots=True)
class RegionResource:
    id: str
    name: str
    icon: str


@dataclass(frozen=True, slots=True)
class RegionEnemy:
    id: str
    name: str
    threat: str


@dataclass(frozen=True, slots=True)
class RegionNPC:
    id: str
    name: str
    greeting: str
    clue: str


@dataclass(frozen=True, slots=True)
class HiddenLocation:
    id: str
    name: str
    description: str


@dataclass(frozen=True, slots=True)
class RegionContent:
    region_id: str
    environment: str
    story_scene: str
    npc: RegionNPC
    resources: tuple[RegionResource, ...]
    enemies: tuple[RegionEnemy, ...]
    hidden_location: HiddenLocation


def _unique_catalog(rows: list[dict[str, Any]], label: str) -> None:
    ids = [row.get("id") for row in rows]
    if any(not isinstance(item, str) or not item for item in ids):
        raise ValueError(f"{label} ID хоосон эсвэл буруу байна")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label} ID давхардсан байна")


def load_classes() -> tuple[CharacterClass, ...]:
    rows = load_list("rpg/classes.json")
    _unique_catalog(rows, "class")
    classes: list[CharacterClass] = []
    for row in rows:
        stats = row.get("stats")
        if not isinstance(stats, dict) or set(stats) != _CLASS_STAT_KEYS:
            raise ValueError(f"{row['id']} class-ийн stat schema буруу байна")
        if any(type(value) is not int or value < 0 for value in stats.values()):
            raise ValueError(
                f"{row['id']} class-ийн stat нь сөрөг бус бүхэл тоо байх ёстой"
            )
        if not 0 <= stats["critical_chance_pct"] <= 100:
            raise ValueError(f"{row['id']} critical chance 0..100 байх ёстой")
        if not 0 <= stats["resistance_pct"] <= 100:
            raise ValueError(f"{row['id']} resistance 0..100 байх ёстой")
        if stats["max_hp"] <= 0:
            raise ValueError(f"{row['id']} max_hp 0-ээс их байх ёстой")
        classes.append(CharacterClass(**row))
    return tuple(classes)


def load_regions() -> tuple[Region, ...]:
    rows = load_list("rpg/regions.json")
    _unique_catalog(rows, "region")
    regions: list[Region] = []
    previous_level = 0
    for row in rows:
        minimum = row.get("min_level")
        recommended = row.get("recommended_level")
        if (
            type(minimum) is not int
            or type(recommended) is not int
            or minimum < previous_level
            or recommended < minimum
        ):
            raise ValueError(f"{row['id']} бүсийн level gate буруу байна")
        previous_level = minimum
        regions.append(Region(**row))
    if not regions or regions[0].id != "neon-district" or regions[0].min_level != 1:
        raise ValueError("Анхны бүс neon-district, level 1 байх ёстой")
    return tuple(regions)


CLASSES = load_classes()
CLASS_BY_ID = {character_class.id: character_class for character_class in CLASSES}
REGIONS = load_regions()
REGION_BY_ID = {region.id: region for region in REGIONS}


def load_region_content() -> tuple[RegionContent, ...]:
    rows = load_list("rpg/region_content.json")
    region_ids = [str(row.get("region_id", "")) for row in rows]
    if set(region_ids) != set(REGION_BY_ID) or len(region_ids) != len(REGION_BY_ID):
        raise ValueError("Бүс бүрт давхардалгүй region_content байх ёстой")
    registries: dict[str, set[str]] = {
        "resource": set(),
        "enemy": set(),
        "npc": set(),
        "location": set(),
    }
    contents: list[RegionContent] = []
    for row in rows:
        region_id = str(row["region_id"])
        resources = tuple(RegionResource(**item) for item in row.get("resources", []))
        enemies = tuple(RegionEnemy(**item) for item in row.get("enemies", []))
        npc = RegionNPC(**row["npc"])
        hidden = HiddenLocation(**row["hidden_location"])
        if not row.get("environment") or not row.get("story_scene"):
            raise ValueError(f"{region_id} бүс environment/story өгөгдөлгүй байна")
        if not resources or not enemies:
            raise ValueError(f"{region_id} бүс resource/enemy өгөгдөлгүй байна")
        current_ids = {
            "resource": [item.id for item in resources],
            "enemy": [item.id for item in enemies],
            "npc": [npc.id],
            "location": [hidden.id],
        }
        for kind, ids in current_ids.items():
            registered = registries[kind]
            if any(not item for item in ids) or len(set(ids)) != len(ids):
                raise ValueError(f"{region_id} бүсийн {kind} ID буруу байна")
            if registered.intersection(ids):
                raise ValueError(f"{region_id} бүсийн {kind} ID давхардсан байна")
            registered.update(ids)
        if any(
            item.threat not in {"low", "medium", "high", "extreme"} for item in enemies
        ):
            raise ValueError(f"{region_id} бүсийн enemy threat буруу байна")
        contents.append(
            RegionContent(
                region_id=region_id,
                environment=str(row["environment"]),
                story_scene=str(row["story_scene"]),
                npc=npc,
                resources=resources,
                enemies=enemies,
                hidden_location=hidden,
            )
        )
    return tuple(contents)


REGION_CONTENT = load_region_content()
CONTENT_BY_REGION = {item.region_id: item for item in REGION_CONTENT}
RESOURCE_BY_ID = {
    item.id: item for content in REGION_CONTENT for item in content.resources
}


@dataclass(frozen=True, slots=True)
class PlayerProfile:
    user_id: int
    class_id: str
    region_id: str


@dataclass(frozen=True, slots=True)
class ExplorationResult:
    region_id: str
    encounter_type: str
    encounter_id: str
    text: str
    xp_awarded: int
    story_scene: str | None = None
    material_id: str | None = None
    replayed: bool = False


class WorldService:
    def __init__(
        self,
        db: Database,
        *,
        users: UserRepository | None = None,
        world: WorldRepository | None = None,
        cooldowns: CooldownRepository | None = None,
        event_bus: EventBus | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.db = db
        self.users = users or UserRepository(db)
        self.world = world or WorldRepository(db)
        self.cooldowns = cooldowns or CooldownRepository(db)
        self.bus = event_bus
        self.rng = rng or random.Random()

    @staticmethod
    def classes() -> tuple[CharacterClass, ...]:
        return CLASSES

    @staticmethod
    def regions() -> tuple[Region, ...]:
        return REGIONS

    @staticmethod
    def unlocked_regions(level: int) -> tuple[Region, ...]:
        return tuple(region for region in REGIONS if level >= region.min_level)

    @staticmethod
    def _profile(row: Row | None) -> PlayerProfile | None:
        if row is None:
            return None
        return PlayerProfile(
            user_id=int(row["user_id"]),
            class_id=str(row["class_id"]),
            region_id=str(row["region_id"]),
        )

    async def profile(self, user_id: int) -> PlayerProfile | None:
        return self._profile(await self.world.profile(user_id))

    async def discoveries(self, user_id: int) -> list[str]:
        return [
            str(row["discovery_id"])
            for row in await self.world.discoveries(user_id)
            if str(row["discovery_type"]) in {"region", "location"}
        ]

    async def story_scenes(self, user_id: int) -> list[tuple[Region, str]]:
        rows = await self.world.story_discoveries(user_id)
        scenes: list[tuple[Region, str]] = []
        for row in rows:
            region_id = str(row["discovery_id"]).removeprefix("story:")
            if region_id in REGION_BY_ID:
                scenes.append(
                    (REGION_BY_ID[region_id], CONTENT_BY_REGION[region_id].story_scene)
                )
        return scenes

    async def local_npc(self, user_id: int) -> tuple[Region, RegionNPC]:
        profile = await self.profile(user_id)
        if profile is None:
            raise ValidationError(
                "✦ Эхлээд `a!start <class_id>` ашиглан дүрээ үүсгэнэ үү."
            )
        region = REGION_BY_ID[profile.region_id]
        return region, CONTENT_BY_REGION[region.id].npc

    async def materials(self, user_id: int) -> list[tuple[RegionResource, int]]:
        rows = await self.world.materials(user_id)
        return [
            (RESOURCE_BY_ID[str(row["material_id"])], int(row["quantity"]))
            for row in rows
            if str(row["material_id"]) in RESOURCE_BY_ID
        ]

    async def recover_pending_experience(self) -> int:
        if self.bus is None:
            return 0
        pending = await self.world.pending_experience()
        recovered = 0
        for row in pending:
            user_id = int(row["user_id"])
            message_id = int(row["message_id"])
            successes = await self.bus.publish(
                XPGained(
                    user_id=user_id,
                    amount=int(row["xp_awarded"]),
                    source="world_explore",
                    idempotency_key=f"world-explore:{user_id}:{message_id}",
                )
            )
            recovered += int(successes > 0)
        return recovered

    async def start(
        self, user_id: int, class_id: str, region_id: str = "neon-district"
    ) -> PlayerProfile:
        selected_class = CLASS_BY_ID.get(class_id.strip().lower())
        region = REGION_BY_ID.get(region_id.strip().lower())
        if selected_class is None:
            raise ValidationError("✦ Class ID буруу байна. `a!classes`-аас сонгоно уу.")
        if region is None:
            raise ValidationError("✦ Region ID буруу байна. `a!world`-оос сонгоно уу.")

        discovered = False
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            user = await self.users.get_or_create(user_id)
            if user.level < region.min_level:
                raise ValidationError(
                    f"✦ {region.name} бүс нээхэд Lv.{region.min_level} шаардлагатай."
                )
            if await self.world.profile(user_id) is not None:
                raise ValidationError(
                    "✦ Таны дүр аль хэдийн үүссэн. Одоогийн class-ийг өөрчлөхгүй."
                )
            await self.world.create_profile(user_id, selected_class.id, region.id)
            discovered = await self.world.record_discovery(user_id, region.id, "region")
            row = await self.world.profile(user_id)
        profile = self._profile(row)
        if profile is None:
            raise RuntimeError("new character profile could not be read after creation")
        if discovered and self.bus is not None:
            await self.bus.publish(
                RegionDiscovered(user_id=user_id, region_id=region.id)
            )
        return profile

    async def travel(self, user_id: int, region_id: str) -> PlayerProfile:
        region = REGION_BY_ID.get(region_id.strip().lower())
        if region is None:
            raise ValidationError("✦ Region ID буруу байна. `a!world`-оос сонгоно уу.")

        discovered = False
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            user = await self.users.get(user_id)
            row = await self.world.profile(user_id)
            if user is None or row is None:
                raise ValidationError(
                    "✦ Эхлээд `a!start <class_id>` ашиглан дүрээ үүсгэнэ үү."
                )
            if user.level < region.min_level:
                raise ValidationError(
                    f"✦ {region.name} бүс нээхэд Lv.{region.min_level} шаардлагатай."
                )
            await self.world.move_to(user_id, region.id)
            discovered = await self.world.record_discovery(user_id, region.id, "region")
            row = await self.world.profile(user_id)
        profile = self._profile(row)
        if profile is None:
            raise RuntimeError("character profile disappeared after travel")
        if discovered and self.bus is not None:
            await self.bus.publish(
                RegionDiscovered(user_id=user_id, region_id=region.id)
            )
        return profile

    async def explore(self, user_id: int, message_id: int) -> ExplorationResult:
        story_scene: str | None = None
        xp_event_amount = 0
        result: ExplorationResult | None = None
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            previous = await self.world.encounter_by_message(message_id)
            if previous is not None:
                if int(previous["user_id"]) != user_id:
                    raise ValidationError(
                        "✦ Энэ exploration дугаар өөр тоглогчийнх байна."
                    )
                region_id = str(previous["region_id"])
                encounter_type = str(previous["encounter_type"])
                encounter_id = str(previous["encounter_id"])
                xp_event_amount = int(previous["xp_awarded"])
                text, material_id = self._encounter_text(
                    CONTENT_BY_REGION[region_id], encounter_type, encounter_id
                )
                result = ExplorationResult(
                    region_id=region_id,
                    encounter_type=encounter_type,
                    encounter_id=encounter_id,
                    text=f"Энэ exploration өмнө бүртгэгдсэн; дахин шагнал өгөхгүй. {text}",
                    xp_awarded=0,
                    material_id=material_id,
                    replayed=True,
                )
            else:
                user = await self.users.get(user_id)
                player = await self.world.profile(user_id)
                if user is None or player is None:
                    raise ValidationError(
                        "✦ Эхлээд `a!start <class_id>` ашиглан дүрээ үүсгэнэ үү."
                    )
                remaining = await self.cooldowns.remaining(user_id, "world_explore")
                if remaining > 0:
                    raise ActionCooldownError("world_explore", remaining)
                region_id = str(player["region_id"])
                content = CONTENT_BY_REGION[region_id]
                story_new = await self.world.record_discovery(
                    user_id, f"story:{region_id}", "story"
                )
                if story_new:
                    story_scene = content.story_scene

                options: list[tuple[str, str]] = [
                    *(("resource", item.id) for item in content.resources),
                    *(("enemy", item.id) for item in content.enemies),
                    ("npc", content.npc.id),
                ]
                hidden = content.hidden_location
                if hidden.id not in await self.discoveries(user_id):
                    options.append(("location", hidden.id))
                encounter_type, encounter_id = self.rng.choice(options)
                text, material_id = self._encounter_text(
                    content, encounter_type, encounter_id
                )
                if encounter_type == "location":
                    await self.world.record_discovery(user_id, hidden.id, "location")
                elif encounter_type == "resource" and material_id is not None:
                    await self.world.add_material(user_id, material_id, 1)

                xp_awarded = config.WORLD_EXPLORE_XP
                xp_event_amount = xp_awarded
                await self.cooldowns.set_for(
                    user_id,
                    "world_explore",
                    config.WORLD_EXPLORE_COOLDOWN_SEC,
                )
                await self.world.save_encounter(
                    message_id,
                    user_id,
                    region_id,
                    encounter_type,
                    encounter_id,
                    xp_awarded,
                )
                result = ExplorationResult(
                    region_id=region_id,
                    encounter_type=encounter_type,
                    encounter_id=encounter_id,
                    text=text,
                    xp_awarded=xp_awarded,
                    story_scene=story_scene,
                    material_id=material_id,
                )

        assert result is not None
        if self.bus is not None:
            if not result.replayed:
                await self.bus.publish(
                    WorldEncountered(
                        user_id=user_id,
                        region_id=result.region_id,
                        encounter_type=result.encounter_type,
                        encounter_id=result.encounter_id,
                    )
                )
                if result.material_id is not None:
                    await self.bus.publish(
                        ResourceCollected(
                            user_id=user_id, resource_id=result.material_id, amount=1
                        )
                    )
                if result.story_scene is not None:
                    await self.bus.publish(
                        StoryDiscovered(user_id=user_id, region_id=result.region_id)
                    )
            if xp_event_amount:
                await self.bus.publish(
                    XPGained(
                        user_id=user_id,
                        amount=xp_event_amount,
                        source="world_explore",
                        idempotency_key=f"world-explore:{user_id}:{message_id}",
                    )
                )
        return result

    @staticmethod
    def _encounter_text(
        content: RegionContent, encounter_type: str, encounter_id: str
    ) -> tuple[str, str | None]:
        if encounter_type == "resource":
            resource = next(
                item for item in content.resources if item.id == encounter_id
            )
            return (
                f"{resource.icon} {resource.name} олж, нэгж материалыг хадгаллаа.",
                resource.id,
            )
        if encounter_type == "enemy":
            enemy = next(item for item in content.enemies if item.id == encounter_id)
            return (
                f"⚠️ {enemy.name}-ийн мөр илрэв ({enemy.threat} аюул). Та тулаанд ороогүй.",
                None,
            )
        if encounter_type == "npc":
            return f"{content.npc.name}: “{content.npc.greeting}”", None
        location = content.hidden_location
        if location.id != encounter_id:
            raise ValueError("unknown hidden location in world encounter")
        return f"🔎 **{location.name}** олдлоо. {location.description}", None
