# Ажиллуулах ба rollout

## Орон нутгийн bot

`aether_bot/` дотор `pip install -r requirements-dev.txt` хийж `.env.example`-
ийг `.env` болгож, `DISCORD_TOKEN` болон Supabase Session pooler-ийн TLS
`DATABASE_URL` тохируулна. Локал bot нь тусдаа Discord token ашиглах ёстой;
production token-той зэрэг ажиллуулж болохгүй.

## Migration

Startup `migrations/NNN_*.sql`-г checksum-аар шалгана. `003_open_game_wagers.sql`
нь хэрэглэгчийн үлдэгдлийг өөрчлөхгүй, additive table/index/RLS өөрчлөлт.
Үйлдвэрлэлд түрүүлж нэг backup-аас сэргээх боломжийг баталгаажуулж, дараа нь
reviewed migration-ийг тусгай deployment ажлаар хэрэглэх хэрэгтэй. Энэ branch
өөрөө production migration, deploy хийгээгүй.

## CI

GitHub Actions нь нэг job-д PostgreSQL 16 disposable database үүсгэж,
`AETHER_TEST_DATABASE_URL`-ийг зөвхөн localhost руу чиглүүлэн migrations replay
хийдэг. Local PostgreSQL хэрэглэх бол ижилхэн хоосон санг ашиглана. Интеграцийн
тест production URL болон local бус host-оос татгалзана.

## Хязгаарлалт ба cutover

Bot одоогоор нэг Discord gateway runtime гэсэн deployment загвартай. Process
restart хийхэд active session state сэргээгдэхгүй, харин бүртгэлтэй open stake
буцаагдана. Олон replica/rolling overlap-д leader lock/fencing хэрэгжүүлсний
дараа л runtime-ыг scale хийнэ. Railway deploy, bot restart болон live DB
шалгалтыг хэрэглэгчийн тусдаа зөвшөөрөлгүйгээр энэ ажил хийхгүй.
