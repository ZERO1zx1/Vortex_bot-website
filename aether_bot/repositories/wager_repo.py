"""Persistent ledger for stakes held by interactive games."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from core.database import Database, Row

GameType = Literal["duel", "blackjack", "minefield", "crash"]
WagerStatus = Literal["settled", "refunded"]


@dataclass(frozen=True, slots=True)
class OpenWager:
    game_type: GameType
    game_id: str
    user_id: int
    amount: int

    @classmethod
    def from_row(cls, row: Row) -> OpenWager:
        return cls(
            game_type=row["game_type"],
            game_id=row["game_id"],
            user_id=row["user_id"],
            amount=row["amount"],
        )


class WagerRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def open(
        self, game_type: GameType, game_id: str, user_id: int, amount: int
    ) -> None:
        if amount <= 0:
            raise ValueError("Wager amount must be positive")
        await self.db.execute(
            """
            INSERT INTO open_game_wagers (game_type, game_id, user_id, amount)
            VALUES (?, ?, ?, ?)
            """,
            (game_type, game_id, user_id, amount),
        )

    async def increase(
        self, game_type: GameType, game_id: str, user_id: int, amount: int
    ) -> None:
        if amount <= 0:
            raise ValueError("Wager increase must be positive")
        changed = await self.db.execute(
            """
            UPDATE open_game_wagers
               SET amount = amount + ?
             WHERE game_type = ? AND game_id = ? AND user_id = ? AND status = 'open'
            """,
            (amount, game_type, game_id, user_id),
        )
        if changed != 1:
            raise RuntimeError(f"Нээлттэй бооцооны бүртгэл алга: {game_type}/{game_id}")

    async def for_game(self, game_type: GameType, game_id: str) -> list[OpenWager]:
        rows = await self.db.fetchall(
            """
            SELECT game_type, game_id, user_id, amount
              FROM open_game_wagers
             WHERE game_type = ? AND game_id = ? AND status = 'open'
             ORDER BY user_id
            """,
            (game_type, game_id),
        )
        return [OpenWager.from_row(row) for row in rows]

    async def all_open(self) -> list[OpenWager]:
        rows = await self.db.fetchall(
            """
            SELECT game_type, game_id, user_id, amount
              FROM open_game_wagers
             WHERE status = 'open'
             ORDER BY game_type, game_id, user_id
            """
        )
        return [OpenWager.from_row(row) for row in rows]

    async def close_game(
        self,
        game_type: GameType,
        game_id: str,
        status: WagerStatus,
        *,
        expected_count: int,
    ) -> None:
        changed = await self.db.execute(
            """
            UPDATE open_game_wagers
               SET status = ?, closed_at = CURRENT_TIMESTAMP
             WHERE game_type = ? AND game_id = ? AND status = 'open'
            """,
            (status, game_type, game_id),
        )
        if changed != expected_count:
            raise RuntimeError(
                f"Бооцооны ledger зөрүүтэй: {game_type}/{game_id} "
                f"({changed}/{expected_count})"
            )

    async def refund_open_game(self, game_type: GameType, game_id: str) -> int:
        return await self.db.execute(
            """
            UPDATE open_game_wagers
               SET status = 'refunded', closed_at = CURRENT_TIMESTAMP
             WHERE game_type = ? AND game_id = ? AND status = 'open'
            """,
            (game_type, game_id),
        )

    async def count_open(self) -> int:
        return int(
            await self.db.fetchval(
                "SELECT COUNT(*) FROM open_game_wagers WHERE status = 'open'", (), 0
            )
        )
