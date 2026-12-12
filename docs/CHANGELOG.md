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
- Player Hub alias (`a!menu`, `a!start`, `a!status`, `a!dashboard`) болон
  `a!cooldowns` batch query команд.
- Үндсэн `docs/` deliverables ба research баримтууд.

### Зассан

- Ruff формат ба импортын шалгалтын суурь зөрчлүүд.
- Interactive session settle үед DB commit-оос өмнө in-memory state-ийг устгаж
  болзошгүй Blackjack, Minefield, Crash урсгалуудыг commit-ын дараа state
  нийтэлдэг болгосон.

### Хийгдээгүй

World/class/quest/profession/guild/party/marketplace/achievement хөдөлгүүр,
full combat session persistence, media optimization болон production rollout.
