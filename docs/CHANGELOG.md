# Өөрчлөлтийн түүх

## 2026-12-12 — `codex/aether-nextgen`

### Нэмсэн

- Aether 2.0 судалгаа, кодын аудит, шаталсан implementation roadmap.
- PostgreSQL 16 disposable migration test CI тохиргоо болон localhost-only
  integration guard.
- `open_game_wagers` additive migration; Duel, Blackjack, Minefield, Crash
  stake ledger болон startup-ийн exactly-once refund.
- Guild prefix-д 30 сек TTL, 4096 entry LRU, per-guild miss coalescing,
  шууд prefix write refresh.
- Player Hub alias (`a!menu`, `a!status`, `a!dashboard`) болон
  `a!cooldowns` batch query команд.
- Сонгож үүсгэдэг 6 class, level 200 cap, JSON-д шалгагддаг 10 бүс, хадгалагдах
  `a!world`/`a!travel`/`a!discover` profile суурь; хуучин users-ийн progress-д
  backfill хийхгүй, аяллын анхны нээлт `RegionDiscovered` event нийтэлнэ.
- Бүс тус бүрийн NPC, story scene, 20 resource, 20 enemy definition, hidden
  location; cooldown-той, message ID-аар давтагдахгүй `a!explore`, `a!npc`,
  `a!story`, `a!materials`.
- Үндсэн `docs/` deliverables ба research баримтууд.

### Зассан

- Ruff формат ба импортын шалгалтын суурь зөрчлүүд.
- Interactive session settle үед DB commit-оос өмнө in-memory state-ийг устгаж
  болзошгүй Blackjack, Minefield, Crash урсгалуудыг commit-ын дараа state
  нийтэлдэг болгосон.

### Хийгдээгүй

Class-specific combat, quest/profession/guild/party/marketplace/achievement
хөдөлгүүр, full combat session persistence, media optimization болон
production rollout.
