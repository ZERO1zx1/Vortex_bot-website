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
тест production URL болон local бус host-оос татгалзана. Validation амжилттай
болсон `main` push болон гар ажиллагаатай workflow ажиллуулалтад Railway deploy
job ажиллана.

## Хязгаарлалт ба cutover

Bot нэг Discord gateway runtime гэсэн deployment загвартай. Олон replica/rolling
overlap-д leader lock/fencing хэрэгжүүлсний дараа л runtime-ыг scale хийнэ.

## Railway CI/CD

GitHub Actions нь pull request, `main` руу хийсэн push болон гараар эхлүүлсэн
`workflow_dispatch` бүрд код, PostgreSQL migration болон тестүүдийг шалгана.
Шалгалтыг дахин ажиллуулахад deploy эхлэхгүй. GitHub Actions-д Railway token
тохируулах шаардлагагүй.

Production deploy-ийг зөвхөн Railway-ийн GitHub холболт хариуцна. Эх үүсвэр нь
`main` салбар, build файл нь төслийн үндсэн хавтас дахь `Dockerfile`.
Нэг commit хоёр удаа deploy болохоос сэргийлж GitHub Actions-д тусдаа deploy
алхам нэмж болохгүй.

Railway-ийн production service дээр **Wait for CI** тохиргоог асаалттай байлгана.
Railway тухайн commit-ийн GitHub Actions шалгалтууд амжилттай дууссаны дараа
build эхлүүлнэ. Шалгалт амжилтгүй бол өмнөх хувилбар ажилласаар байна.
GitHub Actions болон Railway-ийн төлөвийг commit-ийн SHA-аар тулгаж шалгана.

`DISCORD_TOKEN`, `DATABASE_URL` болон `aether_bot/.env.example`-д заасан бусад
тохиргоог Railway Variables-д хадгална. Нууц утгыг репозитор эсвэл workflow
файлд оруулахгүй. Production өгөгдлийн санд migration хийхийн өмнө түр
PostgreSQL орчинд migration болон staging орчинд ботын ажиллагааг шалгана.
