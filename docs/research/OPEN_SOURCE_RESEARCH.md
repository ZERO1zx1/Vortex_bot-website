# Нээлттэй эхийн repository судалгаа

Эх сурвалжуудыг 2026-12-12-нд шалгав. Код, asset хуулж оруулаагүй.

## Gelbpunkt/IdleRPG

- URL: https://github.com/Gelbpunkt/IdleRPG
- Лиценз: AGPL-3.0.
- Засвар үйлчилгээ: GitHub repository archived; хамгийн сүүлд push 2024-06-20.
- Бүтэц: Python entry point (`idlerpg.py`), `classes/`, `cogs/`, `units/`,
  `locales/`, `utils/`, PostgreSQL `schema.sql`, launcher болон Docker.
- Технологи: discord.py, asyncpg, Redis, shard/cluster launcher; шаардлагын
  файлд хувилбарын pin харагдахгүй.
- Ашигтай хэв маяг: cogs-оор UI салгах, domain class/data тусгаарлах,
  localization, shard lifecycle.
- Интеграц: зөвхөн ерөнхий архитектурын санааг харгалзана. Aether одоогоор
  нэг gateway runtime-тэй тул Redis/sharding нэмэх үндэслэл хэмжилтээр гараагүй.
- Эрсдэл: archived, dependency version-ууд pin хийгдээгүй, AGPL-3.0-ийн
  copyleft шаардлагатай. Аль ч кодыг хуулж ашиглахгүй.

## ruw1n/seer-bfrpg

- URL: https://github.com/ruw1n/seer-bfrpg
- Лиценз: Python source MIT; Basic Fantasy-аас уламжилсан game data болон
  documentation CC BY-SA 4.0 гэж repository мэдэгддэг. [LICENSE](https://github.com/ruw1n/seer-bfrpg/blob/main/LICENSE)
- Засвар үйлчилгээ: README нь 2025-11-09 шинэчлэгдсэн; repository 2026-04-29
  хүртэл push авсан бөгөөд archived биш.
- Бүтэц: `cogs/` дахь combat, initiative, spells, crafting; `data/` дахь
  monsters, item/spell catalog; launcher болон player/GM guide.
- Технологи: Nextcord, python-dotenv; README нь Python 3.10–3.12 туршилт
  тэмдэглэсэн. [requirements](https://github.com/ruw1n/seer-bfrpg/blob/main/requirements.txt)
- Ашигтай хэв маяг: combat, content catalog, admin/GM permission-ийг
  тусад нь байлгах; data catalog-ийг шалгах tools-той холбох.
- Интеграц: цэсний үйлдлүүд ба static data-ийн хил заагийг судална. Nextcord
  эсвэл BFRPG дүрэм, өгөгдлийг Aether-д оруулахгүй.
- Эрсдэл: дүрмийн өгөгдөл CC BY-SA бөгөөд Aether-ийн өөр тоглоомын IP-д
  хамаарахгүй; dependency/production security audit хийгдээгүй. Кодын MIT
  лиценз өөрөө game data-г хамрахгүй.

## Шалгалтын хязгаар

GitHub connector-оор source, README, license, requirements файлуудыг уншсан.
Local clone хийх оролдлого хэрэглэгчийн `/tmp` quota-д тулж дууссан тул бүтэн
dependency audit эсвэл ажиллуулалтын туршилт хийгээгүй. Repository-ийн
“open source” гэсэн өөрийн тайлбарыг тусгай лицензийн нотолгоо гэж үзээгүй.
