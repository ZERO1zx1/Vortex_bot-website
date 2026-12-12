# Өгөгдлийн сан ба migration

## Хөдөлгүүр

Үйлдвэрлэлийн зам нь Supabase PostgreSQL + asyncpg TLS pool. Runtime pool нь
1–10 connection авч, repository placeholder-уудыг `$n` болгож хувиргана.
Domain service transaction дотор ажиллах үед repository call-ууд нэг connection
хуваалцдаг. Шинэ schema өөрчлөлт бүр хувилбартай SQL файл байна.

## Schema-ийн үндсэн бүлэг

| Бүлэг | Хүснэгтүүд | Агуулга |
|---|---|---|
| Тоглогч | `users`, `user_skills`, `inventory`, `user_effects`, `cooldowns` | Үлдэгдэл, progression, бараа, cooldown |
| Эдийн засаг | `transactions` | Append-only wallet audit |
| Тоглоом | `casino_logs`, `game_logs`, `lottery_tickets` | Үр дүн, шагнал, тасралтгүй сугалаа |
| Сервер | `guild_settings` | Prefix, татвар, log channel |
| Collection | `character_collection`, `character_wishes`, `character_rolls`, `character_gifts` | Цуглуулга ба шилжүүлгийн түүх |
| Restart recovery | `open_game_wagers` | Interactive тоглоомын held stake, төлөв, хаалтын цаг |
| Migration | `schema_migrations` | Version, нэр, SHA-256 checksum |

`001_baseline.sql` нь суурь schema, seed, RLS болон immutable audit trigger;
`002_anime_collection.sql` нь collection; `003_open_game_wagers.sql` нь шинэ
wager ledger нэмнэ. Өмнө хэрэглэсэн migration засварлагдахгүй.

## `open_game_wagers`

Composite primary key нь `(game_type, game_id, user_id)`. `amount > 0`;
`game_type` нь `duel`, `blackjack`, `minefield`, `crash`-ийн нэг; төлөв нь
`open`, `settled`, `refunded`. `open` мөр `closed_at IS NULL`, хаагдсан мөр
`closed_at IS NOT NULL` байх constraint-тэй. Open индекс recovery-г хурдан
болгоно. RLS асаалттай, `anon`/`authenticated` эрхийг цуцалж,
`aether_runtime` role-д зөвхөн SELECT/INSERT/UPDATE өгсөн.

Тоглолт эхлэх үеийн wallet debit болон open мөр нэг transaction-д орно.
Settlement нь payout/log-той хамт `settled` болгоно. Restart үед recovery нь
нэг тоглоомын бүх мөрийг `refunded` болгож, wallet credit-үүдийг нэг
transaction-д хийнэ. Эдгээр service нь одоогийн нэг-runtime deployment
таамаглалтай; олон replica-д leader lease/fencing хийгдээгүй.

## Test орчин

Unit suite-д SQLite test double ашигладаг. CI нь тусдаа ephemeral PostgreSQL 16
service үүсгэж, role-уудыг тухайн job дотор бэлтгээд бүх migration-ийг хоосон
сан дээр replay хийнэ. Integration test нь DB host-ийг localhost-аар
хязгаарладаг, production URL-г ашиглахыг зөвшөөрөхгүй. Production Supabase-д
энэ салбараас холбогдоогүй.
