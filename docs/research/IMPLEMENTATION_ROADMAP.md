# Aether 2.0 хэрэгжүүлэлтийн дараалал

Энэ roadmap нь user-ийн өгсөн 12 үе шаттай дарааллыг хадгална. Бүх том feature-д
unit, migration/integration, permission болон idempotency regression шаардана.

| Үе | Агуулга | Үр дүнгийн босго | Төлөв |
|---|---|---|---|
| 0. Audit + research | Суурь архитектур, CI, Postgres, API, competitor, media шалгалт | Эх сурвалжтай audit, baseline шалгалт | Дууссан; Postgres орчны хязгаар тэмдэглэсэн |
| 1. CI stabilization | Формат, lint, type, disposable PostgreSQL migration replay | Workflow бүх шалгалтыг эхлүүлж, бүх шалгалт pass | Энэ салбарт засаж байна |
| 2. Shared core | Guild prefix TTL cache, transaction/idempotency болон recovery суурь | Нэг message тутмын DB query багасах; crash refund давхцахгүй | Эхний хэсэг хэрэгжинэ |
| 3. Player Hub | `a!menu`, `a!start`, `a!status`, `a!dashboard`; profile → skills/inventory | Owner check, тесттэй навигаци, хуучин command хэвээр | Эхний slice хэрэгжинэ |
| 4. Character + world | 6 class, level 200, validated 10-region catalog, travel/discovery | Additive migration, character data хадгалах, data-driven balancing | Төлөвлөсөн |
| 5. Combat | UI-гүй engine, enemy AI, status, combat log, persisted recovery | Seeded deterministic result, double reward үгүй, restart tests | Төлөвлөсөн; wager refund нь session continuation биш |
| 6. Quest | EventBus progress, chain, prerequisites, claim idempotency | Эхний story/daily/weekly set + duplicate claim concurrency test | Төлөвлөсөн |
| 7. Profession/crafting | 8 profession, resource, recipes, atomic inventory/currency | Recipe catalog validation, rollback, source/sink model | Төлөвлөсөн |
| 8. Social | Guild, party, raid, friendship, safe trade | Role/ownership checks, paired transaction, audit history | Төлөвлөсөн |
| 9. Collection/achievement | Collection filters/showcase, 60 achievements, titles | 100+ licensed/original definitions, legacy state preserved | Төлөвлөсөн |
| 10. Performance/observability | p50/p95, query count, RAM, active session, startup, image size | Reproducible before/after report | Хэмжилт дутуу |
| 11. Release | Localization, security, regression, deployment runbook | PR review; production rollout separate owner approval | Төлөвлөсөн |

Эхний салбарын ажлын хязгаар нь audit-ийн баталгаатай CI болон reliability
асуудлыг засах, мөн одоо байгаа profile view-ийг нэг Hub command-оор нээх явдал.
Бүх Aether 2.0 системийг хэрэгжүүлсэн гэж энэ roadmap үзүүлэхгүй.
