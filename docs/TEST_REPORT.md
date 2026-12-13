# Тест ба баталгаажуулалтын тайлан

## Хүрээ

2026-12-13-ны `codex/aether-nextgen` салбар, `origin/main`-ийн
`e368b4645b9bb7ae6a8cad68bb25f7ec89ff719c` суурь дээр.

## Локал шалгалт

| Шалгалт | Үр дүн |
|---|---|
| `ruff format --check .` | Pass — 187 файл форматтай |
| `ruff check .` | Pass |
| `mypy --ignore-missing-imports core utils services repositories ui cogs bot.py config.py tests` | Pass — 163 source files |
| `python -m compileall` | Pass |
| `pytest -q -W error --basetemp=.pytest-tmp` | 390 passed, 1 skipped |
| PostgreSQL fresh migration replay | CI workflow-д нэмсэн; remote run хүлээгдэж байна |

Локал орчинд `initdb`, `pg_ctl`, `postgres` байхгүй бөгөөд Docker daemon-д
холбогдоогүй. Иймд нэг integration test нь PostgreSQL тохиргоогүй тул skip
болсон. Workflow-д PostgreSQL 16 ephemeral service холбосон; pull request CI
үр дүнг энэ файлд дараа нь тусгана. Production Supabase болон Discord-т
холбогдоогүй.

Combat regression нь seeded turn determinism, status-аар дууссан тулаан,
PvP consent/turn permission, expired session хадгалалт, service recreate-ийн
дараах resume, action replay болон restart үеийн XP outbox delivery-г хамарна.
`test_command_responses.py` нь шинэ combat командуудыг бодит service ба SQLite
fixture дээр ажиллуулна.
