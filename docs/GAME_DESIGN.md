# Aether 2.0 — Тоглоомын дизайн

## Одоогийн тоглох давталт

Одоо тоглогч `a!profile`-оор түвшин, XP, wallet, skill үзүүлэлтээ харж,
`a!skills`, `a!inventory`, `a!adventure`, `a!boss`, `a!duel`, hunt/fish болон
казино командуудаар ахина. `a!menu` нь searchable биш боловч ангилалтай Help
view нээнэ; profile view нь Inventory, Skills, Bio руу шилжинэ. `a!cooldowns`
боломжтой үйлдэл болон үлдсэн хугацааг харуулна.

## Дизайны зарчим

- Эдийн засгийн өөрчлөлт transaction болон аудитын мөртэй байна.
- Нэг тоглогчийн удирдлага өөрийн session-ээр хязгаарлагдана; PvP нь зөвшөөрөлтэй.
- Тоглоомын үр дүн deterministic seed-тэй test хийх боломжтой байна.
- Өдөр тутмын ахиц нь урамшуулал өгнө, алгассан өдрөөр торгохгүй.
- Санамсаргүй шагнал нь зөвхөн тоглоомын виртуал currency ашиглана; бодит
  мөнгөний мөрий, хөрвүүлэлт, paid randomized reward нэмэхгүй.
- Anime collection-ийн лицензтэй өгөгдөл, эх сурвалжийг хадгална; шинэ дүр/asset
  зөвшөөрөлгүйгээр хуулж нэмэхгүй.

## Aether 2.0 зорилтот системүүд

Доорх хүснэгтэд хэрэгжсэн суурь болон дараагийн босгыг ялгав.

| Систем | Дизайны чиглэл | Дуусгах босго |
|---|---|---|
| World | **Ажиллана:** 10 JSON region, түвшний unlock, хадгалагдах travel, cooldown/idempotency-тэй explore, NPC/story, hidden location, 50 region enemy, 20 resource | Region story-г quest chain-д үргэлжлүүлэх, environment effects |
| Character | **Суурь ажиллана:** 6 class JSON, stats, profile selection, level 200 cap; legacy profile backfill хийхгүй | Equipment-derived stats, builds, prestige, class balance simulator |
| Combat | **Ажиллана:** Discord-оос тусгаарласан PvE/consensual PvP engine, 6 class ability, status/elements, enemy AI, persistent state, restart resume, timeout, action/reward idempotency | Co-op encounter, equipment modifiers, PostgreSQL live concurrency benchmark |
| Dungeons/Bosses | **Каталогт байна:** 20 dungeon ба 15 original world boss, level gate-тэй | Turn-based wave/raid encounter хэрэгжүүлэх; шинэ coin reward-ын economy simulation |
| Quests | Story/daily/weekly болон event-driven progress, chain, claim | 50 контент, duplicate claim concurrency test |
| Profession | 8 profession, gathering, recipe, equipment, upgrade | Atomic inventory/currency, material/source/sink balance tests |
| Social | Guild, party, raid, friendship, safe trade | Role/ownership, paired transaction, audit history tests |
| Collection | 100+ licensed/original entries, filter, wishlist, showcase | Metadata source/license manifest, legacy copy preservation |
| Achievement | 60+ category/milestone/title rewards | Exactly-once unlock, legacy state, cosmetic reward tests |

## Combat content ба balance-ийн хязгаар

`data/rpg/enemies.json` нь 50 region-linked enemy; class ability catalog нь 6
ангид тус бүр нэг active ability өгнө. `a!enemies` одоогийн бүсийн ID-г харуулж,
`a!fight <enemy_id>` PvE session эхлүүлнэ. PvP зөвхөн `a!challenge` урилга ба
зорьсон тоглогчийн `a!accept`-аар эхэлдэг; wager эсвэл валют оролцохгүй.

20 dungeon болон 15 boss-ийн catalog original нэр, түвшний шаардлага, reward-ын
утгатай. Coin reward-ын өсөлтийг economy simulation-аар хэмжиж баталгаажуулаагүй;
production-д эдийн засгийн balance гэж үзэхгүй. Dungeon нь одоогоор existing
cooldown-той adventure roll ашиглана, boss нь existing shared-world boss service
ашиглана. Эдгээр catalog нь turn-based wave/raid combat болохгүй.

`a!start <class_id> [region_id]` нь урьд help alias байсан `a!start`-ийн үүргийг
onboarding болгон өөрчилсөн; менюний хуучин үүрэг `a!menu` болон `a!help`-д
үлдсэн. Өмнөх wallet, level, XP, skill point-д onboarding хүрэхгүй.

## Economy guardrails

Уламжлалт wallet/bank үлдэгдлийг дахин эхлүүлэхгүй. Аливаа шинэ resource,
NPC shop, crafting, player marketplace эхлээд үнэ, source/sink болон инфляцын
simulator-той байна. Дараах шатанд энэ simulator болон балансын өгөгдөл байхгүй;
шинэ худалдаа эсвэл шилжүүлэг одоогоор нэмээгүй.
