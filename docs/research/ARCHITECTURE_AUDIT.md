# Аrchitecture audit — суурь төлөв

Snapshot: `origin/main` commit `e368b4645b9bb7ae6a8cad68bb25f7ec89ff719c`,
2026-12-12. `codex/aether-nextgen` салбарыг энэ commit-оос цэвэр worktree-д
эхлүүлсэн. Өмнөх `codex/supabase-postgres` worktree нь 13 commit-оор хоцорсон,
олон өөрчлөлттэй байсан тул хэвээр үлдээсэн.

## Баталгаажсан ажиглалт

1. GitHub Actions-ийн main дээрх run [47649439266](https://github.com/ZERO1zx1/Vortex_bot-website/actions/runs/47649439266)
   `Check formatting` дээр зогссон. Цэвэр worktree дээр `ruff format --check .`
   яг 25 файл формат шаардсан; `ruff check .` нэг import-order алдаа илрүүлэв.
2. Суурь `compileall` амжилттай; mypy 143 source file-д алдаагүй; SQLite-д
   суурилсан suite `322 passed, 1 skipped`.
3. `test_supabase_integration.py` нь `AETHER_TEST_DATABASE_URL` хоосон үед
   skip хийдэг. Одоогийн workflow-д PostgreSQL server асаах эсвэл migration
   replay хийх алхам байхгүй.
4. `bot.get_prefix()` бүх guild message бүрд `GuildRepository.prefix()`-г
   дуудаж, repository DB query хийдэг; bounded cache байхгүй.
5. `DuelService._duels` болон `MinefieldService._games` process memory-д байна.
   Duel accept, Minefield start үед stake debit хийгдсэн ч restart-safe open
   wager ledger байхгүй.
6. Бодит world, class build, quest, profession, guild/party/trade service байхгүй.
   Одоогийн RPG нь level, 7 skill болон anime collection-оор хязгаарлагддаг.
7. `aether_bot/README.md` migration жагсаалтад 001-ийг л дурдсан боловч
   `002_anime_collection.sql` бий. `aether_bot/docs/ARCHITECTURE.md` нь
   одоогийн 143-source / 322-test бүтэцтэй нийцүүлэх шаардлагатай.
8. Media хавтас 541 файл, 415 MB. Source жагсаалт байгаа ч хослолын licence,
   GIF compression, Discord attachment хэмжээнд нөлөөлөх туршилт хийгдээгүй.

## Ангилал ба дараагийн шалгалт

| Олдвор | Ангилал | Дараагийн алхам |
|---|---|---|
| 25 формат + 1 lint | CI-ийн баталгаатай зөрчил | Ruff-аар source formatting засаж, бүх check-ийг дахин ажиллуулах |
| PostgreSQL migration replay CI-д байхгүй | Баталгаатай coverage gap | Disposable TLS cluster harness нэмэх; production URL-ийг хориглох |
| Guild prefix query бүр message дээр | Баталгаатай давтагдсан query | Бounded TTL cache + update invalidation, query-count regression test |
| Duel/Minefield crash үед үргэлжлүүлэх төлөвгүй | Баталгаатай статик эрсдэл | Open wager ledger-аар exactly-once refund; full combat session persistence дараагийн хүрээ |
| 415 MB media | Хэмжээ баталгаатай, үр нөлөө хэмжээгүй | Hash/codec/attachment benchmark хийхээс өмнө asset өөрчлөхгүй |
| Production schema/runtime | Шалгах боломжгүй, санаатайгаар хүрээгүй | Owner cutover-ийг зөвшөөрөх хүртэл production test/deploy хийхгүй |

`pg_config`, `initdb`, `pg_ctl` локал орчинд байхгүй; Docker CLI байгаа боловч
daemon ажиллахгүй. Тиймээс PostgreSQL integration тестийг энэ host дээр ажиллуулж
чадаагүй. Production Supabase болон Discord-т холбогдоогүй.
