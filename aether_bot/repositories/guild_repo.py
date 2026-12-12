"""`guild_settings` хүснэгтийн Data Access Layer.

Cog болон bot.py шууд SQL бичихгүй — prefix/tax/log channel бүгд эндээс.
"""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

import config
from core.database import Database, Row


@dataclass(frozen=True, slots=True)
class GuildSettingsRow:
    guild_id: int
    prefix: str
    tax_pct: float
    log_channel_id: int | None
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: Row) -> GuildSettingsRow:
        return cls(
            guild_id=row["guild_id"],
            prefix=row["prefix"],
            tax_pct=row["tax_pct"],
            log_channel_id=row["log_channel_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


_SELECT = """
    SELECT guild_id, prefix, tax_pct, log_channel_id, created_at, updated_at
      FROM guild_settings
"""


class GuildRepository:
    def __init__(
        self,
        db: Database,
        *,
        prefix_cache_ttl: float = 30.0,
        prefix_cache_max_entries: int = 4096,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.db = db
        self._prefix_cache_ttl = max(0.0, prefix_cache_ttl)
        self._prefix_cache_max_entries = max(1, prefix_cache_max_entries)
        self._clock = clock
        self._prefix_cache: OrderedDict[int, tuple[str, float]] = OrderedDict()
        self._prefix_locks: OrderedDict[int, asyncio.Lock] = OrderedDict()

    def _prefix_lock(self, guild_id: int) -> asyncio.Lock:
        lock = self._prefix_locks.get(guild_id)
        if lock is None:
            lock = asyncio.Lock()
            self._prefix_locks[guild_id] = lock
        self._prefix_locks.move_to_end(guild_id)
        while len(self._prefix_locks) > self._prefix_cache_max_entries:
            candidate_id = next(
                (
                    key
                    for key, candidate_lock in self._prefix_locks.items()
                    if key != guild_id and not candidate_lock.locked()
                ),
                None,
            )
            if candidate_id is None:
                break
            del self._prefix_locks[candidate_id]
        return lock

    def _cached_prefix(self, guild_id: int) -> str | None:
        cached = self._prefix_cache.get(guild_id)
        if cached is None:
            return None
        prefix, expires_at = cached
        if expires_at <= self._clock():
            del self._prefix_cache[guild_id]
            return None
        self._prefix_cache.move_to_end(guild_id)
        return prefix

    def _cache_prefix(self, guild_id: int, prefix: str) -> None:
        if self._prefix_cache_ttl == 0:
            self._prefix_cache.pop(guild_id, None)
            return
        self._prefix_cache[guild_id] = (
            prefix,
            self._clock() + self._prefix_cache_ttl,
        )
        self._prefix_cache.move_to_end(guild_id)
        while len(self._prefix_cache) > self._prefix_cache_max_entries:
            self._prefix_cache.popitem(last=False)

    async def get(self, guild_id: int) -> GuildSettingsRow | None:
        row = await self.db.fetchone(f"{_SELECT} WHERE guild_id = ?", (guild_id,))
        return GuildSettingsRow.from_row(row) if row else None

    async def get_or_create(self, guild_id: int) -> GuildSettingsRow:
        await self.db.execute(
            "INSERT INTO guild_settings (guild_id, prefix) VALUES (?, ?) "
            "ON CONFLICT (guild_id) DO NOTHING",
            (guild_id, config.DEFAULT_PREFIX),
        )
        row = await self.db.fetchone(f"{_SELECT} WHERE guild_id = ?", (guild_id,))
        if row is None:
            raise RuntimeError(f"guild_settings мөр үүсгэж чадсангүй: {guild_id}")
        return GuildSettingsRow.from_row(row)

    async def prefix(self, guild_id: int | None) -> str:
        if guild_id is None:
            return config.DEFAULT_PREFIX
        cached = self._cached_prefix(guild_id)
        if cached is not None:
            return cached
        async with self._prefix_lock(guild_id):
            cached = self._cached_prefix(guild_id)
            if cached is not None:
                return cached
            row = await self.get(guild_id)
            prefix = row.prefix if row else config.DEFAULT_PREFIX
            self._cache_prefix(guild_id, prefix)
            return prefix

    async def set_prefix(self, guild_id: int, prefix: str) -> None:
        prefix = prefix.strip()
        if not 1 <= len(prefix) <= 5 or any(ch.isspace() for ch in prefix):
            raise ValueError("prefix нь зайгүй, 1–5 тэмдэгт байх ёстой")
        async with self._prefix_lock(guild_id):
            await self.db.execute(
                """
                INSERT INTO guild_settings (guild_id, prefix)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET
                    prefix = excluded.prefix,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (guild_id, prefix),
            )
            self._cache_prefix(guild_id, prefix)

    async def set_tax(self, guild_id: int, tax_pct: float) -> None:
        if not 0.0 <= tax_pct <= 0.5:
            raise ValueError("tax_pct 0.0–0.5 байх ёстой")
        await self.db.execute(
            """
            INSERT INTO guild_settings (guild_id, tax_pct)
            VALUES (?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET
                tax_pct = excluded.tax_pct,
                updated_at = CURRENT_TIMESTAMP
            """,
            (guild_id, tax_pct),
        )

    async def set_log_channel(self, guild_id: int, channel_id: int | None) -> None:
        await self.db.execute(
            """
            INSERT INTO guild_settings (guild_id, log_channel_id)
            VALUES (?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET
                log_channel_id = excluded.log_channel_id,
                updated_at = CURRENT_TIMESTAMP
            """,
            (guild_id, channel_id),
        )

    async def tax_pct(self, guild_id: int | None) -> float:
        if guild_id is None:
            return 0.0
        row = await self.get(guild_id)
        return row.tax_pct if row else 0.0
