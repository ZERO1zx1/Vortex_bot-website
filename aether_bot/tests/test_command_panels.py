"""Click the controls delivered by command callbacks with isolated game data."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest
import pytest_asyncio

import bot as bot_module


@pytest_asyncio.fixture
async def player(db, monkeypatch):
    monkeypatch.setattr(bot_module.config, "DATABASE_URL", "postgresql://test")
    monkeypatch.setattr(bot_module, "Database", lambda *args, **kwargs: db)
    app = bot_module.AetherBot()
    actor = SimpleNamespace(id=401, display_name="Ari")
    guild = SimpleNamespace(id=801)
    try:
        for extension in bot_module.COGS:
            await app.load_extension(extension)
        await app.wallet.balance(actor.id)
        await app.wallet.credit(actor.id, 100_000, "test")
        await app.user_repo.set_level_xp(actor.id, 20, 0)
        await app.user_repo.grant_skill_points(actor.id, 5)

        async def open_command(name, *args):
            ctx = SimpleNamespace(author=actor, guild=guild, guild_id=guild.id,
                                  me=SimpleNamespace(id=402), clean_prefix="a!",
                                  interaction=None, reply=AsyncMock())
            command = app.get_command(name)
            await command.callback(command.cog, ctx, *args)
            return ctx.reply.await_args.kwargs["view"]

        yield SimpleNamespace(app=app, actor=actor, open=open_command)
    finally:
        await app.close()


def interaction(actor):
    return SimpleNamespace(user=actor, guild_id=801, message=SimpleNamespace(attachments=[], edit=AsyncMock()),
                           app_permissions=discord.Permissions(attach_files=True), edit_original_response=AsyncMock(),
                           response=SimpleNamespace(is_done=lambda: False, send_message=AsyncMock(),
                                                    send_modal=AsyncMock(), edit_message=AsyncMock(), defer=AsyncMock()),
                           followup=SimpleNamespace(send=AsyncMock()))


async def click(view, custom_id, actor, *, option=None, fields=None):
    control = next(child for child in view.children if child.custom_id == custom_id)
    assert not control.disabled, custom_id
    event = interaction(actor)
    assert await view.interaction_check(event)
    if isinstance(control, discord.ui.Select):
        control._values = [option or control.options[0].value]
    await control.callback(event)
    if fields is not None:
        modal = event.response.send_modal.await_args.args[0]
        for field, value in zip(modal.children, fields, strict=True):
            field._value = value
        event = interaction(actor)
        await modal.on_submit(event)
    return event


@pytest.mark.parametrize(("command", "control"), [
    ("help","help_category"), ("profile","profile_inventory"), ("profile","profile_skills"),
    ("skills","skill_select"), ("shop","shop_category"), ("shop","shop_inventory"),
    ("work","work_job_select"), ("work","work_random"), ("work","work_info"),
    ("crime","crime_select"), ("crime","crime_rules"), ("jail","jail_status"),
    ("adventure","adventure_select"), ("adventure","adventure_info"),
    ("boss","boss_select"), ("lottery","lottery_info"), ("slots","slots_history"),
    *[("roulette", "roulette_" + color) for color in ("red","black","even","odd")],
])
async def test_panel_selection(player, command, control):
    view = await player.open(command)
    event = await click(view, control, player.actor)
    event.response.edit_message.assert_awaited_once()


@pytest.mark.parametrize(("command", "control", "fields"), [
    ("balance","balance_dep",["350"]), ("profile","profile_bio",["Аянгын ир"]),
    ("slots","slots_bet_again",["100"]), ("lottery","lottery_buy",["2"]),
    ("roulette","roulette_spin",["100"]), ("roulette","roulette_number",["100","36"]),
    ("blackjack","casino_bet_panel",["100"]), ("coinflip","casino_bet_panel",["100"]),
    ("minefield","casino_bet_panel",["100"]), ("crash","crash_start",["100"]),
])
async def test_panel_modal(player, command, control, fields):
    view = await player.open(command)
    event = await click(view, control, player.actor, fields=fields)
    event.response.edit_message.assert_awaited_once()


async def test_practice_duel_plays_all_moves_without_spending(player):
    actor = player.actor
    before = await player.app.wallet.balance(actor.id)
    view = await player.open("duel")
    for move in ["attack", "skill", "defend"]:
        event = await click(view, "duel_"+move, actor)
        name = event.edit_original_response.await_args.kwargs["attachments"][0].filename
        assert name.startswith("duel-"+move+"-")
    assert view.duel.training and view.duel.technique_ready
    await view.on_timeout()
    assert await player.app.wallet.balance(actor.id) == before
