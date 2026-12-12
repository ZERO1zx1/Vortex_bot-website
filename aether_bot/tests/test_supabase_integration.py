from __future__ import annotations

import os
from urllib.parse import urlsplit

import asyncpg  # type: ignore[import-untyped]
import pytest

import config
from core.database import Database


async def test_fresh_supabase_schema_and_seed() -> None:
    test_url = os.getenv("AETHER_TEST_DATABASE_URL", "").strip()
    if not test_url:
        pytest.skip("AETHER_TEST_DATABASE_URL өгөөгүй")
    production_url = os.getenv("DATABASE_URL", "").strip()
    if production_url and test_url == production_url:
        pytest.fail("Integration test URL нь production DATABASE_URL байж болохгүй")

    try:
        test_host = urlsplit(test_url).hostname
    except ValueError:
        test_host = None
    if test_host not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Integration test зөвхөн localhost дээрх түр PostgreSQL ашиглана")
    ssl: str | bool = (
        False
        if os.getenv("AETHER_TEST_DATABASE_SSL", "require") == "disable"
        else "require"
    )

    connection = await asyncpg.connect(dsn=test_url, ssl=ssl, statement_cache_size=0)
    try:
        existing = await connection.fetchrow(
            "SELECT to_regclass('public.users') AS users, "
            "to_regclass('public.schema_migrations') AS migrations"
        )
        if existing["users"] is not None or existing["migrations"] is not None:
            pytest.fail("Integration test-д зөвхөн шинэ, хоосон database ашиглана")
        roles = {
            row["rolname"]
            for row in await connection.fetch(
                "SELECT rolname FROM pg_roles WHERE rolname = ANY($1::text[])",
                ["anon", "authenticated", "aether_runtime"],
            )
        }
        for role in ("anon", "authenticated", "aether_runtime"):
            if role not in roles:
                await connection.execute(f'CREATE ROLE "{role}" NOLOGIN')
    finally:
        await connection.close()

    async with Database(test_url, migrations_dir=config.MIGRATIONS_DIR, ssl=ssl) as db:
        assert await db.fetchval("SELECT COUNT(*) FROM shop_items") == 6
        assert await db.fetchval("SELECT COUNT(*) FROM schema_migrations") == 5
        assert await db.fetchval("SELECT COUNT(*) FROM open_game_wagers") == 0
        assert (
            await db.fetchval(
                "SELECT relrowsecurity FROM pg_class "
                "WHERE oid = 'open_game_wagers'::regclass"
            )
            is True
        )
        for table in (
            "character_profiles",
            "player_discoveries",
            "player_materials",
            "world_encounters",
        ):
            assert (
                await db.fetchval(
                    "SELECT relrowsecurity FROM pg_class WHERE oid = ?::regclass",
                    (table,),
                )
                is True
            )
        assert (
            await db.fetchval(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name = 'users'"
            )
            == 1
        )
