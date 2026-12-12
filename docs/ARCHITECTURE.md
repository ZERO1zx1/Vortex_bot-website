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

## Runtime эхлэх урсгал

1. `Database.connect()` TLS pool үүсгэж, шинэ migration-уудыг advisory lock дор
   нэг нэгээр нь хэрэглэнэ.
2. `WagerRecoveryService` нээлттэй interactive wager-уудыг тоглоомоор нь
   бүлэглэж, тухайн бүлгийн бүх тоглогчид refund болон ledger төлөвийн шинэчлэлийг
   нэг transaction-д хийнэ.
3. HTTP rate guard, cog-ууд ачаалагдаж, slash admin group sync хийгдэнэ.
4. `AetherBot.close()` DB pool-ийг хаана.

## Transaction ба санхүүгийн бүртгэл

Үйлдлийн түвшний `user_lock`/`multi_user_lock` нь нэг process доторх зөрчлийг
зохицуулна. PostgreSQL transaction нь wallet-ийн өөрчлөлт, append-only
`transactions`/`game_logs` болон wager ledger-ийн төлөвийг атомик болгоно.
Хоёр хэрэглэгчтэй duel refund нь аль нэг талын credit бүтэлгүйтсэн тохиолдолд
бүхэлдээ rollback хийнэ. DB-д байгаа төлөв болон audit log нь гол үнэн эх сурвалж.

Blackjack, Minefield, Crash, Duel-ийн тоглох төлөв одоогоор process memory-д
байна. `open_game_wagers` нь бүх session-ийг хадгалж сэргээхгүй: процесс дахин
эхлэхэд үлдсэн stake-ийг буцаана. Тулааны HP, карт, мина, crash point-ийг
үргэлжлүүлэн сэргээх нь тусдаа дараагийн шат. Одоогийн зохиомж нэг runtime
байхыг таамаглана; олон replica/rolling overlap-д leader fencing нэмээгүй.

## Prefix ба DB ачаалал

Guild prefix санах ой нь LRU, 30 секундийн TTL, дээд тал нь 4096 guild-тэй.
Нэг guild-ийн зэрэгцээ cache miss-ийг per-guild lock нэгтгэнэ. `set_prefix`
амжилттай хадгалсны дараа cache-ийг шууд шинэчилнэ; гаднын DB update TTL
дуусахад харагдана.

## Migration жагсаалт

| Migration | Өөрчлөлт |
|---|---|
| `001_baseline.sql` | Одоогийн үндсэн schema, seed, RLS, append-only audit triggers |
| `002_anime_collection.sql` | Collection, wish, roll, gift хүснэгтүүд |
| `003_open_game_wagers.sql` | Interactive wager-ийн open/settled/refunded ledger |

Аль хэдийн хэрэглэсэн migration-ийг засахгүй. Сүүлийн өөрчлөлт нь additive,
шинэ файл. `schema_migrations` checksum зөрвөл startup зориуд алдаа өгнө.

## Холбогдох баримтууд

- [Өгөгдлийн сан](DATABASE_SCHEMA.md)
- [Тоглоомын дизайн](GAME_DESIGN.md)
- [Ажиллуулах заавар](DEPLOYMENT.md)
- [Үргэлжлүүлэх контекст](AETHER_2.0_CONTEXT.md)
