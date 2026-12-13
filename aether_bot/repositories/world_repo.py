"""Persistent character location and world discoveries."""

from __future__ import annotations

from core.database import Database, Row


class WorldRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def profile(self, user_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT user_id, class_id, region_id FROM character_profiles "
            "WHERE user_id = ?",
            (user_id,),
        )

    async def create_profile(self, user_id: int, class_id: str, region_id: str) -> None:
        await self.db.execute(
            "INSERT INTO character_profiles (user_id, class_id, region_id) "
            "VALUES (?, ?, ?)",
            (user_id, class_id, region_id),
        )

    async def move_to(self, user_id: int, region_id: str) -> None:
        updated = await self.db.execute(
            "UPDATE character_profiles SET region_id = ?, updated_at = CURRENT_TIMESTAMP "
            "WHERE user_id = ?",
            (region_id, user_id),
        )
        if updated != 1:
            raise RuntimeError("character profile disappeared during travel")

    async def record_discovery(
        self, user_id: int, discovery_id: str, discovery_type: str
    ) -> bool:
        return bool(
            await self.db.execute(
                "INSERT INTO player_discoveries "
                "(user_id, discovery_id, discovery_type) "
                "VALUES (?, ?, ?) ON CONFLICT (user_id, discovery_id) DO NOTHING",
                (user_id, discovery_id, discovery_type),
            )
        )

    async def discoveries(self, user_id: int) -> list[Row]:
        return await self.db.fetchall(
            "SELECT discovery_id, discovery_type, discovered_at "
            "FROM player_discoveries WHERE user_id = ? "
            "ORDER BY discovery_order",
            (user_id,),
        )

    async def story_discoveries(self, user_id: int) -> list[Row]:
        return await self.db.fetchall(
            "SELECT discovery_id FROM player_discoveries "
            "WHERE user_id = ? AND discovery_type = 'story' "
            "ORDER BY discovery_order",
            (user_id,),
        )

    async def encounter_by_message(self, message_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT user_id, region_id, encounter_type, encounter_id, xp_awarded "
            "FROM world_encounters WHERE message_id = ?",
            (message_id,),
        )

    async def save_encounter(
        self,
        message_id: int,
        user_id: int,
        region_id: str,
        encounter_type: str,
        encounter_id: str,
        xp_awarded: int,
    ) -> None:
        await self.db.execute(
            "INSERT INTO world_encounters "
            "(message_id, user_id, region_id, encounter_type, encounter_id, xp_awarded) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (message_id, user_id, region_id, encounter_type, encounter_id, xp_awarded),
        )

    async def add_material(self, user_id: int, material_id: str, amount: int) -> int:
        if amount <= 0:
            raise ValueError("amount must be positive")
        await self.db.execute(
            "INSERT INTO player_materials (user_id, material_id, quantity) "
            "VALUES (?, ?, ?) ON CONFLICT (user_id, material_id) DO UPDATE SET "
            "quantity = player_materials.quantity + excluded.quantity, "
            "updated_at = CURRENT_TIMESTAMP",
            (user_id, material_id, amount),
        )
        return int(
            await self.db.fetchval(
                "SELECT quantity FROM player_materials "
                "WHERE user_id = ? AND material_id = ?",
                (user_id, material_id),
                default=0,
            )
        )

    async def materials(self, user_id: int) -> list[Row]:
        return await self.db.fetchall(
            "SELECT material_id, quantity FROM player_materials "
            "WHERE user_id = ? ORDER BY material_id",
            (user_id,),
        )

    async def pending_experience(self) -> list[Row]:
        return await self.db.fetchall(
            "SELECT e.message_id, e.user_id, e.xp_awarded "
            "FROM world_encounters e LEFT JOIN xp_awards x "
            "ON x.idempotency_key = ('world-explore:' || CAST(e.user_id AS TEXT) || ':' || "
            "CAST(e.message_id AS TEXT)) WHERE x.idempotency_key IS NULL "
            "ORDER BY e.created_at, e.message_id"
        )
