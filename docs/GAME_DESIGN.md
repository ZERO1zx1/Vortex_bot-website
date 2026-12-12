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

Доорх нь дизайн болон ажлын backlog; энэ branch-д хэрэгжсэн гэж тооцохгүй.

| Систем | Дизайны чиглэл | Дуусгах босго |
|---|---|---|
| World | 10 бүс, unlock/travel/explore, NPC, encounter; JSON catalog validation | Бүсийн prerequisite, resource/enemy холбоос шалгах тест |
| Character | Vanguard, Assassin, Arcanist, Guardian, Ranger, Technomancer; level 200 | Legacy users/skills хадгалсан additive migration, class balance test |
| Combat | UI-гүй deterministic engine, ability, status, enemy AI, log | Session persistence/restart, duplicate reward, turn permission tests |
| Quests | Story/daily/weekly болон event-driven progress, chain, claim | 50 контент, duplicate claim concurrency test |
| Profession | 8 profession, gathering, recipe, equipment, upgrade | Atomic inventory/currency, material/source/sink balance tests |
| Social | Guild, party, raid, friendship, safe trade | Role/ownership, paired transaction, audit history tests |
| Collection | 100+ licensed/original entries, filter, wishlist, showcase | Metadata source/license manifest, legacy copy preservation |
| Achievement | 60+ category/milestone/title rewards | Exactly-once unlock, legacy state, cosmetic reward tests |

## Economy guardrails

Уламжлалт wallet/bank үлдэгдлийг дахин эхлүүлэхгүй. Аливаа шинэ resource,
NPC shop, crafting, player marketplace эхлээд үнэ, source/sink болон инфляцын
simulator-той байна. Дараах шатанд энэ simulator болон балансын өгөгдөл байхгүй;
шинэ худалдаа эсвэл шилжүүлэг одоогоор нэмээгүй.
