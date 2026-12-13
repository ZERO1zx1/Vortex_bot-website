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
Railway production deploy нь GitHub-ийн protected `production` environment болон
шаардлагатай secrets-ээр хянагдана.
# Railway CI/CD

GitHub Actions validates every pull request and push to `main`. The Railway
deployment job runs only after validation succeeds on `main` or when started
manually with `workflow_dispatch`. It targets the protected `production`
environment and uses the repository root `Dockerfile`.

Configure these GitHub Actions secrets before enabling deployment:

| Secret | Value |
|---|---|
| `RAILWAY_TOKEN` | Railway project token scoped to the target environment |
| `RAILWAY_PROJECT_ID` | Railway project ID |
| `RAILWAY_ENVIRONMENT_ID` | Railway production environment ID |
| `RAILWAY_SERVICE_ID` | Railway bot service ID |

The workflow installs the Railway CLI and runs `railway up --ci` with explicit
project, environment, and service IDs. It does not create a project implicitly.
Railway service variables must contain `DISCORD_TOKEN`, `DATABASE_URL`, and the
other values listed in `aether_bot/.env.example`. Keep the Discord token and
database URL in Railway Variables, never in the repository or workflow file.

Use a protected GitHub `production` environment with required reviewers when a
manual approval gate is desired. Do not point the secrets at a production
database until the migration replay has passed in a disposable PostgreSQL
environment and staging runtime checks are complete.
