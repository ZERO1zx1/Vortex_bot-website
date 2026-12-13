"""Exactly-once refunds for interactive wagers lost with process memory."""

from __future__ import annotations

import logging
from collections import defaultdict

from core.database import Database
from core.locks import multi_user_lock
from repositories.user_repo import UserRepository
from repositories.wager_repo import GameType, OpenWager, WagerRepository
from services.economy.wallet_service import WalletService

log = logging.getLogger(__name__)


class WagerRecoveryService:
    def __init__(
        self,
        db: Database,
        *,
        users: UserRepository | None = None,
        wallet: WalletService | None = None,
        wagers: WagerRepository | None = None,
    ) -> None:
        self.db = db
        self.users = users or UserRepository(db)
        self.wallet = wallet or WalletService(db, users=self.users)
        self.wagers = wagers or WagerRepository(db)

    async def recover_open_wagers(self) -> int:
        """Refund all open stakes in atomic game groups; return refunded rows."""
        grouped: dict[tuple[GameType, str], list[OpenWager]] = defaultdict(list)
        for wager in await self.wagers.all_open():
            grouped[(wager.game_type, wager.game_id)].append(wager)

        refunded = 0
        for (game_type, game_id), observed in grouped.items():
            user_ids = tuple(wager.user_id for wager in observed)
            async with multi_user_lock(*user_ids), self.db.transaction():
                current = await self.wagers.for_game(game_type, game_id)
                if current != observed:
                    continue
                expected_count = 2 if game_type == "duel" else 1
                if len(current) != expected_count:
                    log.error(
                        "Recovery алгасав: %s/%s wager мөрийн тоо %s, хүлээсэн %s",
                        game_type,
                        game_id,
                        len(current),
                        expected_count,
                    )
                    continue
                changed = await self.wagers.refund_open_game(game_type, game_id)
                if changed != len(current):
                    continue
                for wager in current:
                    await self.wallet.release(
                        wager.user_id,
                        wager.amount,
                        source="wager_recovery_refund",
                        metadata={"game_type": game_type, "game_id": game_id},
                    )
                refunded += changed
        return refunded
