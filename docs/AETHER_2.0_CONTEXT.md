# Aether 2.0 — Ажлаа үргэлжлүүлэх контекст

## Repo ба ажлын салбар

- Repository: `ZERO1zx1/Vortex_bot-website`.
- Working tree: `/home/light/Projects/project/aether-nextgen`.
- Branch: `codex/aether-nextgen`, эхлэл `origin/main` commit
  `e368b4645b9bb7ae6a8cad68bb25f7ec89ff719c`.
- Өмнөх checkout `/home/light/Projects/project/aether` нь user-ийн өмнөх dirty
  өөрчлөлттэй байсан тул untouched үлдээсэн. Тэндээс код эсвэл файл copy хийгээгүй.
- Landing page, production DB, live bot-д хүрээгүй.

## Энэ ажлаар хийгдсэн хүрээ

1. Research-д заасан таван файлыг `docs/research/` дотор үүсгэсэн.
2. Ruff formatting/import baseline-ийг засах ажлыг эхлүүлсэн; эцсийн CI чек
   `TEST_REPORT.md`-д шинэчилнэ.
3. Workflow-д PostgreSQL 16 disposable service холбож, integration test-ийг
   localhost host-аар хязгаарласан.
4. `003_open_game_wagers.sql` нэмсэн. Одоо interactive Duel, Blackjack,
   Minefield, Crash stake transaction-оор бүртгэгдэж; шинэ bot startup дээр
   нээлттэй үлдсэн мөнгийг нэг тоглоомын бүлгээр атомик refund хийнэ.
5. Prefix нь 30 секунд TTL, 4096-entry LRU cache; `set_prefix` амжилттай
   write хийсний дараа шууд шинэчлэгдэнэ.
6. Hub entry нь existing help/profile view-ийг ашиглаж, `a!cooldowns` олон
   key-г нэг query-д уншина.
7. Казино in-memory state settle DB commit-аас өмнө устахгүй байх өөрчлөлт
   оруулсан.
8. Additive `004_world_profiles.sql`, `005_world_exploration.sql` migration;
   хуучин users-д profile/class оноохгүй.
9. Зургаан JSON class, 10 түвшинтэй region, persistent travel/discovery,
   NPC/story/hidden location, 20 enemy/resource definition, idempotent explore.
10. `a!start` нь class сонгох onboarding; меню `a!menu`/`a!help` дээр хэвээр.
11. Persistent combat engine: 50 enemy, 6 class ability, PvE, зөвшилцсөн PvP,
    turn/status/element/AI/log, action message idempotency, 15 минутын timeout,
    restart resume, exactly-once XP outbox. `a!enemies`, `a!fight`, `a!combat`,
    `a!attack`, `a!defend`, `a!ability`, `a!flee`, `a!challenge`, `a!accept`,
    `a!combatlog`.
12. Dungeon catalog 20, world boss catalog 15; unlocked boss-уудын selector.
    Эдгээр нь existing adventure roll ба shared boss service-ээр тоглоно.

## Баталгаатай үлдсэн ажил

- CI-ийн PostgreSQL migration replay-г GitHub Actions дээр баталгаажуулах.
- `TEST_REPORT.md`-ийн эцсийн локал/remote үр дүнг бөглөх.
- Co-op/multi-enemy combat, equipment modifiers, multi-wave dungeon/raid,
  PostgreSQL cross-process contention and leader fencing.
- Quest (50+), 8 profession/crafting, guild/party/trade, collection 100+,
  achievements 60+, economy simulation, performance/media benchmarks.
- Performance report-д command latency, RAM, startup, Docker хэмжээ болон
  media compression benchmark нэмэх.
- Draft PR нээж, review/CI-ийн хариуг баримтжуулах; merge/deploy хийхгүй.

## Хэрэгтэй файлууд

- Архитектур: [`ARCHITECTURE.md`](ARCHITECTURE.md)
- Шаталсан төлөвлөгөө: [`research/IMPLEMENTATION_ROADMAP.md`](research/IMPLEMENTATION_ROADMAP.md)
- Schema: [`DATABASE_SCHEMA.md`](DATABASE_SCHEMA.md)
- Команд: [`COMMAND_REFERENCE.md`](COMMAND_REFERENCE.md)
- Туршилт: [`TEST_REPORT.md`](TEST_REPORT.md)
- Production boundary: [`SECURITY.md`](SECURITY.md), [`DEPLOYMENT.md`](DEPLOYMENT.md)
