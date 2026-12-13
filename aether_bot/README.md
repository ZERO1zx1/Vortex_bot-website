# Aether Discord Bot

Anime / cyber-fantasy RPG & economy bot for Discord, written in Python 3.13 with
`discord.py`, Supabase PostgreSQL, and a layered service architecture.

> **Status:** the layered infrastructure, economy, jail, RPG, shop, casino,
> games, interactive UI, prefix player commands, and slash-only admin commands
> are implemented and covered by the offline test suite. The Aether 2.0 branch
> adds a first Player Hub slice, bounded prefix caching, and restart refunds for
> interactive wagers. World, class, quest, profession, and social engines remain
> planned work.

## Requirements

- Python 3.13+
- A Discord application with a bot token
- `Message Content` privileged intent enabled in the Discord Developer Portal
  (needed for prefix commands)

## Setup

```bash
cd aether_bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
# edit .env and set DISCORD_TOKEN, DATABASE_URL, and optionally GUILD_ID
python bot.py
```

Create a new Supabase project, open **Connect**, select **Session pooler**
(port `5432`), copy its PostgreSQL URL, replace the password placeholder, and
store it as `DATABASE_URL` in `.env`. The password must be URL-encoded when it
contains reserved characters. Never commit or paste the completed URL.

Production runs one Discord gateway client on Railway. Use a separate bot token for local testing. A second client using the production token will process the same messages.
The admin menu is registered globally. Set `GUILD_ID` to clean up legacy guild registrations on that server.

### Environment variables

| Variable | Default | Notes |
| :--- | :--- | :--- |
| `DISCORD_TOKEN` | — | Required to start the bot |
| `GUILD_ID` | `0` | `0` = no legacy guild cleanup |
| `DATABASE_URL` | — | Required Supabase Session pooler PostgreSQL URL |
| `RATE_LIMIT_PER_SECOND` | `45` | Clamped to 1–45; Discord's global limit is 50/s |
| `DEFAULT_PREFIX` | `a!` | 1–5 characters |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` / `CRITICAL` |

## Commands

Player commands are prefix-only. Admin commands are slash-only.

| Group | Commands |
| :--- | :--- |
| System | `a!help`, `a!menu`, `a!start`, `a!ping`, `a!settings` |
| Economy | `a!balance`, `a!deposit`, `a!withdraw`, `a!transfer`, `a!daily`, `a!work`, `a!crime`, `a!rob`, `a!jail`, `a!bail` |
| RPG | `a!profile`, `a!status`, `a!dashboard`, `a!cooldowns`, `a!rank`, `a!leaderboard`, `a!skills`, `a!upgrade`, `a!activate`, `a!shop`, `a!buy`, `a!inventory`, `a!use`, `a!equip` |
| Anime collection | `a!characters`, `a!roll`, `a!dailyroll`, `a!collection`, `a!wish`, `a!giftchar`, `a!collectiontop` |
| Anime reactions | `a!kill`, `a!hug`, `a!pat`, `a!slap`, `a!punch`, `a!kiss`, `a!cuddle`, `a!blush`, `a!cry`, `a!dance`, `a!smile`, `a!smug`, `a!wave`, `a!scared`, `a!sleep`, `a!stare`, `a!bite`, `a!mad`, `a!pout`, `a!wink` |
| Casino | `a!slots`, `a!blackjack`, `a!roulette`, `a!minefield`, `a!coinflip`, `a!crash`, `a!lottery` |
| Games | `a!duel`, `a!adventure`, `a!hunt`, `a!fish`, `a!boss` |
| Admin | `/admin economy`, `/admin jail`, `/admin shop`, `/admin skill`, `/admin config` |

`a!work`, crime, casino, and game commands reject users who are currently jailed.

Anime collection has 30 named characters across 12 series. `a!roll` costs 150 coins
with a 15-minute cooldown. `a!dailyroll` is free once per 24 hours. Duplicate
rolls return 40 coins, and `a!wish <id>` gives up to five chosen characters a
threefold weight boost. `a!giftchar @member <id>` transfers one owned copy.
Every reaction action has 20 distinct local GIFs. The bot cycles through all
20 before repeating one in that action. Fan-made character references and GIFs
are not affiliated with the anime rights holders.

Valid skill IDs are defined in `core/skill_catalog.py`:
`golden_touch`, `lucky_star`, `merchants_eye`, `shadow_step`,
`critical_strike`, `astral_resonance`, `aether_shield`.

## Layout

```text
aether_bot/
├── bot.py              # entry point, DB + cogs + HTTP guard
├── config.py           # typed env parsing, colours, balance constants
├── migrations/         # ordered SQL migrations with checksums
├── core/               # database, locks, rate limiter, event bus, exceptions
├── repositories/       # SQL only
├── services/           # economy, RPG, casino, and games domain logic
├── ui/                 # embeds, views, buttons, selects, and modals
├── cogs/               # Discord command layer
└── tests/              # pytest + pytest-asyncio
```

Dependency direction: `cogs/ → ui/ → services/ → repositories/ → core/`.

## Development checks

```bash
python -m compileall -q . -x '^\./\.venv'
ruff format --check .
ruff check .
mypy --ignore-missing-imports core utils services repositories ui cogs bot.py config.py tests
pytest -q -W error
```

The CI workflow runs exactly these checks.

## Database and migrations

The bot uses an `asyncpg` application pool over Supabase's TLS Session pooler.
Every money-moving service takes a per-user lock and a PostgreSQL transaction;
nested repository calls share the same connection and roll back together.

Migrations are ordered files in `migrations/`:

- `001_baseline.sql` — schema + initial shop seed
- `002_anime_collection.sql` — collection, wishlist, roll, and gift records
- `003_open_game_wagers.sql` — restart-safe settlement/refund ledger for active interactive wagers

The GitHub Actions workflow uses a disposable PostgreSQL 16 service and replays
all migrations on a fresh database. Unit tests still use the SQLite test double.
The fresh baseline creates all tables, indexes, RLS protection, immutable audit
triggers, and the initial shop catalog.

The runner stores each file's SHA-256 in `schema_migrations`. **Never edit an
applied migration**; add a new `NNN_description.sql` instead. A checksum
mismatch fails startup with a clear error.

## Security

- `.env` and database files are git-ignored.
- Public tables have RLS enabled with no client policies; the bot connects as
  the database role through TLS rather than exposing the password to Discord users.
- If a real token or password was ever committed, rotate it in the Discord /
  database console, then purge history with `git filter-repo` or BFG. Removing
  the file in a later commit does not invalidate the leaked credential.
