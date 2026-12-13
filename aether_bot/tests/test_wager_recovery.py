from __future__ import annotations

import asyncio
import random

import pytest

from core.database import Database
from core.exceptions import GameStateError
from repositories.user_repo import UserRepository
from repositories.wager_repo import GameType, WagerRepository
from services.casino.blackjack_service import BlackjackService
from services.casino.crash_service import CrashService
from services.casino.minefield_service import MinefieldService
from services.economy.wager_recovery import WagerRecoveryService
from services.economy.wallet_service import WalletService
from services.games.duel_service import DuelService


class ActiveBlackjack(BlackjackService):
    def _new_deck(self) -> list[str]:
        return ["8♣", "9♦", "9♥", "10♠"]


async def _open_wager(
    db: Database,
    *,
    game_type: GameType,
    game_id: str,
    user_id: int,
    amount: int,
) -> None:
    users = UserRepository(db)
    await users.get_or_create(user_id)
    wallet = WalletService(db, users=users)
    await wallet.lock_funds(user_id, amount, source=f"{game_type}_bet")
    await WagerRepository(db).open(game_type, game_id, user_id, amount)


async def _wallet_balances(
    users: UserRepository, user_ids: range | tuple[int, ...]
) -> list[int]:
    balances = []
    for user_id in user_ids:
        user = await users.get(user_id)
        assert user is not None
        balances.append(user.wallet)
    return balances


async def test_recovery_refunds_open_wagers_once_after_restart(db: Database) -> None:
    await _open_wager(db, game_type="duel", game_id="duel-1", user_id=1, amount=100)
    await _open_wager(db, game_type="duel", game_id="duel-1", user_id=2, amount=100)
    await _open_wager(db, game_type="minefield", game_id="mine-1", user_id=3, amount=75)

    users = UserRepository(db)
    first = WagerRecoveryService(db)
    second = WagerRecoveryService(db)
    results = await asyncio.gather(
        first.recover_open_wagers(), second.recover_open_wagers()
    )

    assert sorted(results) == [0, 3]
    assert await _wallet_balances(users, (1, 2, 3)) == [500, 500, 500]
    assert await WagerRepository(db).count_open() == 0
    assert await first.recover_open_wagers() == 0


async def test_started_interactive_games_create_recoverable_wagers(
    db: Database,
) -> None:
    minefield = MinefieldService(db, rng=random.Random(1))
    crash = CrashService(db, rng=random.Random(1))
    blackjack = ActiveBlackjack(db)
    duel = DuelService(db, rng=random.Random(1))

    await minefield.start(31, 100)
    await crash.start(32, 100)
    await blackjack.start(33, 100)
    invitation = await duel.challenge(34, 35, 100)
    await duel.accept(invitation.duel_id, 35)

    assert await WagerRepository(db).count_open() == 5
    assert await WagerRecoveryService(db).recover_open_wagers() == 5
    assert await WagerRepository(db).count_open() == 0

    users = UserRepository(db)
    assert await _wallet_balances(users, range(31, 36)) == [500, 500, 500, 500, 500]


async def test_minefield_stake_is_refunded_when_state_is_lost(db: Database) -> None:
    started = await MinefieldService(db, rng=random.Random(1)).start(41, 100)
    users = UserRepository(db)
    assert (await users.get(41)).wallet == 400  # type: ignore[union-attr]

    assert await WagerRecoveryService(db).recover_open_wagers() == 1
    assert (await users.get(41)).wallet == 500  # type: ignore[union-attr]
    assert await WagerRepository(db).count_open() == 0

    restarted_service = MinefieldService(db, rng=random.Random(1))
    with pytest.raises(GameStateError):
        await restarted_service.cashout(41, started.game_id)


async def test_partial_duel_ledger_is_left_for_manual_review(db: Database) -> None:
    await _open_wager(
        db, game_type="duel", game_id="duel-partial", user_id=51, amount=100
    )
    users = UserRepository(db)

    assert await WagerRecoveryService(db).recover_open_wagers() == 0
    assert (await users.get(51)).wallet == 400  # type: ignore[union-attr]
    assert await WagerRepository(db).count_open() == 1


async def test_duel_recovery_refunds_both_players_atomically(
    db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    for user_id in (11, 12):
        await _open_wager(
            db, game_type="duel", game_id="duel-atomic", user_id=user_id, amount=100
        )

    users = UserRepository(db)
    wallet = WalletService(db, users=users)
    service = WagerRecoveryService(db, users=users, wallet=wallet)
    release = wallet.release

    async def fail_second(user_id: int, amount: int, **kwargs):
        if user_id == 12:
            raise RuntimeError("simulated ledger failure")
        return await release(user_id, amount, **kwargs)

    monkeypatch.setattr(wallet, "release", fail_second)
    with pytest.raises(RuntimeError, match="simulated ledger failure"):
        await service.recover_open_wagers()

    assert await _wallet_balances(users, (11, 12)) == [400, 400]
    assert await WagerRepository(db).count_open() == 2

    monkeypatch.setattr(wallet, "release", release)
    assert await service.recover_open_wagers() == 2
    assert await _wallet_balances(users, (11, 12)) == [500, 500]
