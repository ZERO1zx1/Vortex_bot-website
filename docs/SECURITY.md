# Аюулгүй байдлын тэмдэглэл

## Хамгаалалтын хил

- `.env`, bot token, DB password-ийг уншиж/хэвлэж/commit хийгээгүй.
- Production Discord application болон Supabase-д холбогдоогүй; live өгөгдөл
  өөрчлөөгүй.
- PostgreSQL integration test зөвхөн `localhost`, `127.0.0.1` эсвэл `::1`
  host хүлээн авна. CI өөрийн disposable PostgreSQL ашиглана.
- `Database` production default TLS `require` хэвээр. CI localhost тест TLS-г
  ил тод `AETHER_TEST_DATABASE_SSL=disable` тохиргоогоор унтраана.

## Санхүүгийн integrity

Wallet debit, wager record, payout/refund, audit log нь transaction дотор.
`transactions`, `casino_logs`, `game_logs` нь өмнөх schema дахь append-only
trigger-ээ хадгална. Recovery нь `open → refunded` шилжилт болон бүх credit-ийг
нэг transaction-д хийх тул давтан эхлүүлэхэд төлсөн дүн дахин олдохгүй.

## PostgreSQL access

`open_game_wagers` нь RLS-тэй. `anon` болон `authenticated` role эрхгүй;
`aether_runtime` нь SELECT/INSERT/UPDATE эрхтэй. Production role, secret,
RLS-тэй бодит Supabase project дээр энэ migration-г ажиллуулж шалгаагүй.

## Хязгаар

- Session state бүрэн persistence болоогүй; restart нь open stake refund хийнэ,
  тулалдааныг үргэлжлүүлэхгүй.
- Startup recovery нь ганц active bot runtime гэсэн одоогийн архитектурын
  таамаглалтай. Олон instance зэрэг ажиллуулахаас өмнө runtime leader lock,
  lease/fencing хэрэгтэй.
- Dependency audit болон production security assessment хийгдээгүй.
