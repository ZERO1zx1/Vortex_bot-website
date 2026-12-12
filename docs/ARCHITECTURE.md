# Aether — Архитектур

## Одоогийн бүтэц

`aether_bot/` нь Python 3.13, discord.py, asyncpg, Supabase PostgreSQL дээр
ажилладаг нэг gateway runtime. Давхаргын чиглэл:

```text
cogs → ui → services → repositories → core/database
```

- `cogs/` — prefix команд, Discord эрх/контекст, хариу илгээх.
- `ui/` — embed, view, товч, select, modal.
- `services/` — тоглоомын болон эдийн засгийн дүрэм; Discord SDK-ээс салангид.
- `repositories/` — параметртэй SQL ба мөрийг domain хэлбэрт хувиргах.
- `core/database.py` — asyncpg pool, shared transaction, migration checksum.
- `migrations/` — өөрчлөгдөшгүй, дараалсан PostgreSQL schema migration.
- `data/rpg/` — class, region, enemy, ability, dungeon, boss catalog.

## Runtime эхлэх урсгал

1. `Database.connect()` TLS pool үүсгэж, шинэ migration-уудыг advisory lock дор
   нэг нэгээр нь хэрэглэнэ.
2. `CombatService` хугацаа дууссан session-уудыг хааж, хүлээгдэж буй XP reward
   outbox-ийг idempotency key-гаар хүргэнэ. `WorldService` exploration XP outbox-ийг
   мөн сэргээнэ.
3. `WagerRecoveryService` нээлттэй interactive wager-уудыг тоглоомоор нь
   бүлэглэж, тухайн бүлгийн бүх тоглогчид refund болон ledger төлөвийн шинэчлэлийг
   нэг transaction-д хийнэ.
4. HTTP rate guard, cog-ууд ачаалагдаж, slash admin group sync хийгдэнэ.
5. `AetherBot.close()` DB pool-ийг хаана.

## Transaction ба санхүүгийн бүртгэл

Үйлдлийн түвшний `user_lock`/`multi_user_lock` нь нэг process доторх зөрчлийг
зохицуулна. PostgreSQL transaction нь wallet-ийн өөрчлөлт, append-only
`transactions`/`game_logs` болон wager ledger-ийн төлөвийг атомик болгоно.
Хоёр хэрэглэгчтэй duel refund нь аль нэг талын credit бүтэлгүйтсэн тохиолдолд
бүхэлдээ rollback хийнэ. DB-д байгаа төлөв болон audit log нь гол үнэн эх сурвалж.

Blackjack, Minefield, Crash, Duel-ийн тоглох төлөв одоогоор process memory-д
байна. `open_game_wagers` нь бүх session-ийг хадгалж сэргээхгүй: процесс дахин
эхлэхэд үлдсэн stake-ийг буцаана. Шинэ RPG combat нь Discord-оос тусгаарласан
`CombatEngine`, JSON state хадгалдаг `CombatRepository`, session удирддаг
`CombatService`-тэй. PvE болон зөвшилцсөн PvP session, ээлжийн үйлдэл, action
message ID, XP reward outbox нэг PostgreSQL transaction-д хадгалагдана.
15 минут идэвхгүй үед session хугацаа дуусч, оролцогчийн түгжээг суллана.
Restart хийсний дараа хугацаа дуусаагүй session-ийг үргэлжлүүлж болно.
Одоогийн зохиомж нэг runtime
байхыг таамаглана; олон replica/rolling overlap-д leader fencing нэмээгүй.

## Prefix ба DB ачаалал

Guild prefix санах ой нь LRU, 30 секундийн TTL, дээд тал нь 4096 guild-тэй.
Нэг guild-ийн зэрэгцээ cache miss-ийг per-guild lock нэгтгэнэ. `set_prefix`
амжилттай хадгалсны дараа cache-ийг шууд шинэчилнэ; гаднын DB update TTL
дуусахад харагдана.

## Character ба world-ийн суурь

`character_profiles` хүснэгтэд тоглогч өөрөө сонгосон class болон одоогийн
region хадгалагдана. Migration хуучин `users` мөрүүдэд profile нөхөж оруулахгүй;
хуучин тоглогч `a!start <class_id>` гэж сонголтоо баталгаажуулах хүртэл class,
region-гүй хэвээр байна. Шинэ profile үүсгэх нь users wallet, level, XP, SP-д
өөрчлөлт оруулахгүй. Class болон level-ээр нээгдэх 10 region нь
`data/rpg/classes.json`, `data/rpg/regions.json` дотор тодорхойлогдож,
startup үед бүтэц ба ID давхардлыг шалгана. `a!travel` шинэ region-д анх очиход
`player_discoveries`-д нэг л удаа бичиж, transaction commit-ын дараа
`RegionDiscovered` event нийтэлнэ.

## Migration жагсаалт

| Migration | Өөрчлөлт |
|---|---|
| `001_baseline.sql` | Одоогийн үндсэн schema, seed, RLS, append-only audit triggers |
| `002_anime_collection.sql` | Collection, wish, roll, gift хүснэгтүүд |
| `003_open_game_wagers.sql` | Interactive wager-ийн open/settled/refunded ledger |
| `004_world_profiles.sql` | Сонгосон дүрийн class/region ба нээлтийн бүртгэл; хуучин дүрийг backfill хийхгүй |
| `005_world_exploration.sql` | Encounter-ийн давталтын хамгаалалт, story, бүсийн материалын бүртгэл |
| `006_combat_engine.sql` | XP idempotency ledger, combat session/action/active participant/reward outbox |

Аль хэдийн хэрэглэсэн migration-ийг засахгүй. Сүүлийн өөрчлөлт нь additive,
шинэ файл. `schema_migrations` checksum зөрвөл startup зориуд алдаа өгнө.

## Холбогдох баримтууд

- [Өгөгдлийн сан](DATABASE_SCHEMA.md)
- [Тоглоомын дизайн](GAME_DESIGN.md)
- [Ажиллуулах заавар](DEPLOYMENT.md)
- [Үргэлжлүүлэх контекст](AETHER_2.0_CONTEXT.md)
