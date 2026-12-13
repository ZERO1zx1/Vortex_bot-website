"""Persistent combat sessions, action snapshots, and reward outbox."""

from __future__ import annotations

from core.database import Database, Row


class CombatRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def session(self, session_id: str) -> Row | None:
        return await self.db.fetchone(
            "SELECT session_id, start_message_id, mode, status, owner_user_id, "
            "opponent_user_id, region_id, enemy_id, turn_user_id, turn_number, "
            "state_json, expires_at, created_at, updated_at FROM combat_sessions "
            "WHERE session_id = ?",
            (session_id,),
        )

    async def by_start_message(self, message_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT session_id, owner_user_id, opponent_user_id, status, state_json "
            "FROM combat_sessions WHERE start_message_id = ?",
            (message_id,),
        )

    async def create_session(
        self,
        *,
        session_id: str,
        start_message_id: int,
        mode: str,
        status: str,
        owner_user_id: int,
        opponent_user_id: int | None,
        region_id: str | None,
        enemy_id: str | None,
        turn_user_id: int | None,
        state_json: str,
        expires_at: str,
    ) -> None:
        await self.db.execute(
            "INSERT INTO combat_sessions "
            "(session_id, start_message_id, mode, status, owner_user_id, opponent_user_id, "
            "region_id, enemy_id, turn_user_id, state_json, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                session_id,
                start_message_id,
                mode,
                status,
                owner_user_id,
                opponent_user_id,
                region_id,
                enemy_id,
                turn_user_id,
                state_json,
                expires_at,
            ),
        )

    async def update_session(
        self,
        session_id: str,
        *,
        status: str,
        turn_user_id: int | None,
        turn_number: int,
        state_json: str,
        expires_at: str,
    ) -> None:
        count = await self.db.execute(
            "UPDATE combat_sessions SET status = ?, turn_user_id = ?, turn_number = ?, "
            "state_json = ?, expires_at = ?, updated_at = CURRENT_TIMESTAMP "
            "WHERE session_id = ?",
            (status, turn_user_id, turn_number, state_json, expires_at, session_id),
        )
        if count != 1:
            raise RuntimeError("combat session disappeared during update")

    async def active_session(self, user_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT s.session_id, s.mode, s.status, s.state_json, s.expires_at "
            "FROM active_combatants a JOIN combat_sessions s USING (session_id) "
            "WHERE a.user_id = ?",
            (user_id,),
        )

    async def add_active(self, user_ids: tuple[int, ...], session_id: str) -> None:
        await self.db.executemany(
            "INSERT INTO active_combatants (user_id, session_id) VALUES (?, ?)",
            [(user_id, session_id) for user_id in user_ids],
        )

    async def release_active(self, session_id: str) -> None:
        await self.db.execute(
            "DELETE FROM active_combatants WHERE session_id = ?", (session_id,)
        )

    async def action_by_message(self, message_id: int) -> Row | None:
        return await self.db.fetchone(
            "SELECT session_id, actor_user_id, action_type, summary, state_json_after "
            "FROM combat_actions WHERE action_message_id = ?",
            (message_id,),
        )

    async def save_action(
        self,
        message_id: int,
        session_id: str,
        actor_user_id: int,
        action_type: str,
        summary: str,
        state_json_after: str,
    ) -> None:
        await self.db.execute(
            "INSERT INTO combat_actions "
            "(action_message_id, session_id, actor_user_id, action_type, summary, state_json_after) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                message_id,
                session_id,
                actor_user_id,
                action_type,
                summary,
                state_json_after,
            ),
        )

    async def action_log(self, session_id: str, limit: int = 12) -> list[Row]:
        return await self.db.fetchall(
            "SELECT action_type, summary, actor_user_id, created_at FROM combat_actions "
            "WHERE session_id = ? ORDER BY created_at DESC, action_message_id DESC LIMIT ?",
            (session_id, limit),
        )

    async def expired_sessions(self) -> list[Row]:
        return await self.db.fetchall(
            "SELECT session_id, state_json FROM combat_sessions "
            "WHERE status IN ('invited', 'active') AND expires_at <= CURRENT_TIMESTAMP "
            "ORDER BY expires_at, session_id"
        )

    async def pending_invites(self, user_id: int) -> list[Row]:
        return await self.db.fetchall(
            "SELECT session_id, owner_user_id, expires_at FROM combat_sessions "
            "WHERE mode = 'pvp' AND status = 'invited' AND opponent_user_id = ? "
            "AND expires_at > CURRENT_TIMESTAMP ORDER BY created_at DESC",
            (user_id,),
        )

    async def add_reward(
        self, session_id: str, user_id: int, xp_awarded: int, coins_awarded: int = 0
    ) -> bool:
        return bool(
            await self.db.execute(
                "INSERT INTO combat_rewards (session_id, user_id, xp_awarded, coins_awarded) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (session_id, user_id) DO NOTHING",
                (session_id, user_id, xp_awarded, coins_awarded),
            )
        )

    async def pending_rewards(self) -> list[Row]:
        return await self.db.fetchall(
            "SELECT session_id, user_id, xp_awarded, coins_awarded FROM combat_rewards "
            "WHERE delivered_at IS NULL ORDER BY created_at, session_id, user_id"
        )

    async def mark_reward_delivered(self, session_id: str, user_id: int) -> None:
        await self.db.execute(
            "UPDATE combat_rewards SET delivered_at = CURRENT_TIMESTAMP "
            "WHERE session_id = ? AND user_id = ? AND delivered_at IS NULL",
            (session_id, user_id),
        )

    async def reward_count(self, session_id: str) -> int:
        return int(
            await self.db.fetchval(
                "SELECT COUNT(*) FROM combat_rewards WHERE session_id = ?",
                (session_id,),
                default=0,
            )
        )
