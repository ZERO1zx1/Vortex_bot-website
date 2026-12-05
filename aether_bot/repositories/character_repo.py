"""Anime character collection persistence."""

from __future__ import annotations

from core.database import Database, Row


class CharacterRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def roll_by_message(self, message_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT user_id, character_id, cost, duplicate FROM character_rolls "
            "WHERE message_id = ?",
            (message_id,),
        )

    async def save_roll(
        self,
        message_id: int,
        user_id: int,
        character_id: str,
        cost: int,
        duplicate: bool,
    ) -> None:
        await self.db.execute(
            "INSERT INTO character_rolls "
            "(message_id, user_id, character_id, cost, duplicate) VALUES (?, ?, ?, ?, ?)",
            (message_id, user_id, character_id, cost, duplicate),
        )

    async def add_copy(self, user_id: int, character_id: str) -> bool:
        owned = await self.db.fetchval(
            "SELECT copies FROM character_collection WHERE user_id = ? AND character_id = ?",
            (user_id, character_id),
        )
        if owned:
            await self.db.execute(
                "UPDATE character_collection SET copies = copies + 1 "
                "WHERE user_id = ? AND character_id = ?",
                (user_id, character_id),
            )
            return True
        await self.db.execute(
            "INSERT INTO character_collection (user_id, character_id) VALUES (?, ?)",
            (user_id, character_id),
        )
        return False

    async def remove_copy(self, user_id: int, character_id: str) -> bool:
        copies = await self.db.fetchval(
            "SELECT copies FROM character_collection WHERE user_id = ? AND character_id = ?",
            (user_id, character_id),
        )
        if not copies:
            return False
        if int(copies) == 1:
            return (
                await self.db.execute(
                    "DELETE FROM character_collection WHERE user_id = ? AND character_id = ? AND copies = 1",
                    (user_id, character_id),
                )
                == 1
            )
        return (
            await self.db.execute(
                "UPDATE character_collection SET copies = copies - 1 "
                "WHERE user_id = ? AND character_id = ? AND copies > 1",
                (user_id, character_id),
            )
            == 1
        )

    async def gift_by_message(self, message_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT sender_id, recipient_id, character_id FROM character_gifts WHERE message_id = ?",
            (message_id,),
        )

    async def save_gift(
        self, message_id: int, sender_id: int, recipient_id: int, character_id: str
    ) -> None:
        await self.db.execute(
            "INSERT INTO character_gifts (message_id, sender_id, recipient_id, character_id) "
            "VALUES (?, ?, ?, ?)",
            (message_id, sender_id, recipient_id, character_id),
        )

    async def owned(self, user_id: int) -> list[Row]:
        return await self.db.fetchall(
            "SELECT character_id, copies FROM character_collection "
            "WHERE user_id = ? ORDER BY first_collected_at, character_id",
            (user_id,),
        )

    async def wishes(self, user_id: int) -> list[str]:
        rows = await self.db.fetchall(
            "SELECT character_id FROM character_wishes WHERE user_id = ? "
            "ORDER BY created_at, character_id",
            (user_id,),
        )
        return [str(row["character_id"]) for row in rows]

    async def add_wish(self, user_id: int, character_id: str) -> None:
        await self.db.execute(
            "INSERT INTO character_wishes (user_id, character_id) VALUES (?, ?)",
            (user_id, character_id),
        )

    async def remove_wish(self, user_id: int, character_id: str) -> bool:
        return (
            await self.db.execute(
                "DELETE FROM character_wishes WHERE user_id = ? AND character_id = ?",
                (user_id, character_id),
            )
            == 1
        )

    async def leaders(self, limit: int = 10) -> list[Row]:
        return await self.db.fetchall(
            "SELECT user_id, COUNT(*) AS unique_count, SUM(copies) AS total_count "
            "FROM character_collection GROUP BY user_id "
            "ORDER BY unique_count DESC, total_count DESC, user_id LIMIT ?",
            (limit,),
        )
