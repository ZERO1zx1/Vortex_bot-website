# Техникийн судалгаа

2026-12-12-нд албан ёсны баримт бичиг болон package docs-ийг шалгав.

## Discord API ба discord.py

- Aether нь Python 3.13, discord.py 2.7.1, prefix commands, `discord.ui.View`
  ашигладаг. Традиц embed+buttons интерфейсийг энэ үе шатанд хэвээр үлдээнэ.
- Discord Components V2-д `IS_COMPONENTS_V2` flag заавал бөгөөд энэ flag
  message content болон уламжлалт embeds-ийг хаадаг. Энэ нь одоогийн embed
  интерфейст шууд сольж тавих зүйл биш. Шинэ самбарын UI-г турших тусдаа
  ажлын хүрээ хэрэгтэй. [Components overview](https://discord.com/developers/docs/components/overview)
- Interaction-д 3 секундийн дотор эхний response өгөх ёстой; дараагийн
  follow-up token 15 минут хүчинтэй. Удаан DB үйлдэлтэй шинэ interaction
  `defer` хийж, UI-г дараа шинэчилнэ. [Receiving and responding](https://discord.com/developers/docs/interactions/receiving-and-responding)
- `discord.py`-ийн persistent view нь `timeout=None`, бүх item-д тогтмол
  `custom_id`, startup бүрт `add_view()` шаарддаг. Одоогийн Aether views
  богино timeout-той тул permanent game session мэт ашиглаж болохгүй.
  [discord.py persistent view example](https://github.com/Rapptz/discord.py/blob/master/examples/views/persistent.py)
- Discord-ийн route limit-ийг bucket header-аар, 429 хариуг `Retry-After`/
  `retry_after`-аар дагах ёстой. Global хязгаар одоогоор 50 request/s;
  Aether тохиргоо 45/s гэж cap хийдэг. [Rate limits](https://discord.com/developers/docs/topics/rate-limits)

## PostgreSQL, asyncpg, Supabase

- asyncpg-ийн зөв хэв маяг: pool-оос connection acquire хийх, domain өөрчлөлтийг
  `async with connection.transaction()`-оор бүлэглэх; exception үед rollback.
  Nested transaction нь savepoint semantics-тэй.
  [asyncpg usage](https://magicstack.github.io/asyncpg/current/usage.html)
- PostgreSQL row-level lock нь зэрэг update хийх үед тухайн row дээрх write
  өрсөлдөөнийг зохицуулна; аппын process lock дангаараа олон runtime-д хүрэхгүй.
  Money settlement-д unique idempotency key болон DB transaction-ийг хамтад нь
  хэрэглэхээр төлөвлөнө. [Explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html)
- Supabase-ийн 2026-12-04 шинэчилсэн connection guide-д persistent backend
  IPv6-тэй бол direct connection, IPv4-only бол shared session pooler санал
  болгосон. Transaction pooler нь serverless/short connection-д зориулагдаж,
  prepared statements дэмждэггүй. Railway-ийн одоогийн egress/IP горимыг энэ
  судалгаагаар баталгаажуулаагүй; холболтын аргыг өөрчлөөгүй.
  [Connect to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres)
  · [Supavisor](https://supabase.com/docs/guides/database/supavisor)
- Supabase changelog-ийг шалгасан. Тухайн bot-ийн raw Postgres/asyncpg урсгалд
  нөлөөлөх шинэ breaking change олдсонгүй. Self-hosted gateway болон Data API-
  д хамаарах өөрчлөлтийг энд хамааралтай гэж үзээгүй.
  [Supabase changelog](https://supabase.com/changelog.md)

## Тоглоомын системийн зарчим

- Discord UI нь домэйн тооцооллыг хийхгүй; `cogs → ui/services → repositories`
  давхаргыг хадгална.
- Combat тооцоог Discord импортгүй service-д байлгаж, seedable RNG болон
  immutable combat log ашиглан deterministic тест хийнэ.
- Reward claim, trade, wager refund нь transaction дотор idempotent байна.
- Өдөр тутмын/долоо хоногийн зорилт нь урамшуулалтай боловч тасалдсан streak-ээр
  шийтгэх эсвэл тоглох дарамт үүсгэхгүй.
- 10x сайжралтыг нийт тоглоомд амлаагүй; query count, latency, memory болон
  asset footprint хэмжиж тус тусад нь нотлох шаардлагатай.
