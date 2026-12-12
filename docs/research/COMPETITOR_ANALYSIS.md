# Өрсөлдөгч бүтээгдэхүүний судалгаа

Судалгааг 2026-12-12-нд хийв. Доорх нь нийтийн эх сурвалжаас харагдсан
бүтээгдэхүүний боломжууд; хэрэглэгчийн тоо, дотоод архитектур, ашиг орлогын
талаар баталгаагүй таамаг оруулаагүй.

| Бүтээгдэхүүн | Баталгаатай ажиглалт | Aether-д авах санаа | Хязгаар |
|---|---|---|---|
| EPIC RPG | Discord-ийн албан ёсны сервер нь тоглоомын мэдээ, community event, санал хүсэлт, балансын хэлэлцүүлгийг дэмждэг. [Албан ёсны сервер](https://discord.com/servers/epic-rpg-official-segger-555971084415926272). | Тоглоомын тэнцвэр, шинэ контентын санал авах тодорхой community сувагтай байх. | Албан ёсны эх сурвалжаас бүх команд, кодын архитектурыг шалгаж чадсангүй; wiki мэдээллийг техникийн баримт гэж үзээгүй. |
| IdleRPG | Нээлттэй эхтэй MMORPG бот; Python, discord.py, shard/cluster launcher, `classes/`, `cogs/`, `units/`, `utils/`, Postgres schema ашигладаг. Repository нь archived, AGPL-3.0 лицензтэй. [Repository](https://github.com/Gelbpunkt/IdleRPG). | Том тоглоомын домэйныг модульчилж, классууд болон контентыг тусгаарлах. | AGPL-3.0 нь үүсмэл кодод нийцлийн үүрэг үүсгэнэ; upstream 2024 онд archived болсон. Кодыг хуулж ашиглахгүй. |
| Mudae | Албан ёсны каталог нь anime/game/media, series, tags, bundles, genre зэрэг олон шүүлтүүр болон public/custom lists-тэй. [Албан ёсны сайт](https://mudae.net/). | Collection-д хайлт, шүүлтүүр, цуглуулгын зорилго болон showcase-ийг эхнээс нь тооцох. | Anime каталог өөрөө gameplay engine биш; character art, metadata-г зөвшөөрөлгүй дахин ашиглахгүй. |
| Tatsu | Албан ёсны сайт нь chat/game-ээр currency авах, item худалдаж авах/солилцох, pets, home decoration болон profile cards харуулдаг. [Албан ёсны сайт](https://tatsu.gg/). | Эдийн засгийн гадна cosmetic болон community ахицтай байх. | Aether-д бодит мөнгөний randomized reward, pay-to-win эсвэл тоглох дарамт нэмэхгүй. Нийтийн кодын лиценз илрээгүй тул архитектурын баримт гэж ашиглаагүй. |
| Pokétwo | Албан ёсны сайт нь чатанд spawn үүсгэж цуглуулах, trade/marketplace, 3v3 тулаан, filter-үүдийг тайлбарладаг бөгөөд free/open-source гэж мэдэгддэг. [Албан ёсны сайт](https://poketwo.net/). | Хамтын серверийн үйл ажиллагааг collection, trade, тактикийн тулаантай холбох. | Pokémon IP, нэр, move set болон дүрс ашиглахгүй. Албан ёсны engine repository, license scope-ийг тусад нь шалгаагүй тул кодын дүгнэлт хийхгүй. |

## Бүтээгдэхүүний шийдвэр

- `a!menu` нь профайл, inventory, skill tree рүү нэг цэгээс орох эхлэл байна.
- Collection нь owner-only filter, wishlist, duplicate policy, showcase, audit log-той өргөжинө.
- Guild/party/trade-ийг тусдаа зөвшөөрөл, эзэмшил, атомик шилжүүлгийн дүрмээр хэрэгжүүлнэ.
- Контентын нэр, параметрийг JSON catalog-д хадгалж, service түвшинд шалгана.
- Өрсөлдөгчийн эх код, тоглоомын өгөгдөл, дүрслэлийг шууд хуулж авахгүй.
