# Aether 2.0 хэрэгжүүлэлтийн дараалал

Энэ roadmap нь user-ийн өгсөн 12 үе шат, дарааллыг яг хадгална. Төлөв нь
production rollout гэсэн утга агуулахгүй; зөвхөн энэ салбарын баталгаатай
хэрэгжилтийг тэмдэглэнэ.

| Үе | Агуулга | Үр дүнгийн босго | Төлөв |
|---|---|---|---|
| 1. Audit + research | Бүтэн repository, CI, Postgres, Discord API, competitor, asset шалгалт | Эх сурвалжтай audit, baseline үр дүн | Хэрэгжүүлсэн; audit/research docs нэмсэн |
| 2. CI stabilization | Формат, lint, type, disposable PostgreSQL migration replay | Workflow бүх quality check-ийг эхлүүлнэ | Workflow локалд бэлэн; GitHub CI хараахан баталгаажаагүй |
| 3. Shared core | Wager recovery, prefix TTL cache, XP idempotency, transaction/recovery | Давхар refund/reward үгүй | Wager болон XP outbox хэсэг хэрэгжсэн; олон replica fencing үлдсэн |
| 4. Player Hub | `a!menu`, `a!start`, `a!status`, `a!dashboard`; profile shortcuts | Owner check, legacy command хадгалах | Одоогийн help/profile view дээр суурилсан эхний slice хэрэгжсэн |
| 5. Character + world | 6 class, level 200, 10 region, persistent discovery | Additive migration, хуучин ахиц хадгалах | Суурь хэрэгжсэн; equipment/build/prestige үлдсэн |
| 6. Combat | PvE/PvP turn engine, enemy AI, status, action log, persistence | Timeout/restart recovery, duplicate reward, deterministic unit tests | Нэг enemy/хоёр тоглогчийн engine хэрэгжсэн; co-op, gear modifiers, wave/raid үлдсэн |
| 7. Quest | EventBus progress, chain, prerequisite, claim idempotency | 50 quest, concurrency tests | Хийгдээгүй |
| 8. Profession/crafting | 8 profession, resource, recipe, atomic inventory/currency | Catalog validation, rollback, source/sink model | Хийгдээгүй |
| 9. Guild/social | Guild, party, raid, friendship, safe trade | Role/ownership checks, paired transaction, audit | Хийгдээгүй |
| 10. Collection/achievement | 100+ licensed/original collection, 60 achievements, titles | Source manifest, legacy state, exactly-once unlock | Existing collection сайжруулалт болон achievement хөдөлгүүр хийгдээгүй |
| 11. Performance/observability | p50/p95, query, RAM, active session, startup, image size | Давтагдах benchmark report | Хийх хэмжилт үлдсэн; одоогийн report-д missing гэж тэмдэглэсэн |
| 12. Regression + docs + release | Localization, security, regression, deployment notes | Review хийх draft PR; production өөрчлөлт тусдаа зөвшөөрөлтэй | Локал validation/документ дуусах, draft PR үүсгэх ажил үргэлжилж байна |

Combat болон dungeon/boss каталогийн reward values нь economy simulation-аар
хараахан тэнцвэржээгүй. PostgreSQL migration replay нь зөвхөн disposable CI
service-д ажиллах зориулалттай; production database руу энэ салбараас холбогдохгүй.
