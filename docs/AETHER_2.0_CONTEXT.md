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
6. Hub entry нь existing help/profile view-ийг alias-аар дахин ашиглаж,
   `a!cooldowns` олон key-г нэг query-д уншина.
7. Казино in-memory state settle DB commit-аас өмнө устахгүй байх өөрчлөлт
   оруулсан.

## Баталгаатай үлдсэн ажил

- CI-ийн PostgreSQL migration replay-г GitHub Actions дээр баталгаажуулах.
- `TEST_REPORT.md`-ийн эцсийн локал/remote үр дүнг бөглөх.
- `aether_bot/docs/ARCHITECTURE.md` хуучин architecture snapshot байж магадгүй;
  root `docs/ARCHITECTURE.md`-г canonical баримт болгох.
- Complete session persistence/restart resume болон олон replica leader
  fencing.
- 6 class, 10 region, combat engine, quest, 8 profession/crafting, guild/party,
  trade, collection 100+, achievements 60+.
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
