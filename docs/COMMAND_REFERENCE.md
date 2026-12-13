# Командын лавлах

Player команд prefix ашиглана (`a!` default; guild админ өөрчилж болно).
Админ тохиргоо slash-only хэвээр.

## Player Hub

| Команд | Үйлдэл |
|---|---|
| `a!menu`, `a!help` | Ангилалтай командын цэс нээнэ |
| `a!start <class_id> [region_id]` | Class сонгож дүр үүсгэнэ; хуучин эдийн засаг/progression хадгалагдана |
| `a!classes`, `a!character` | Class-ууд эсвэл өөрийн сонгосон class-ийг харна |
| `a!world`, `a!map`, `a!regions` | 10 бүс, level gate, байршил болон нээлтүүдийг харна |
| `a!travel <region_id>` | Түвшин хүрсэн бүс рүү аялж, анхны нээлтийг бүртгэнэ |
| `a!discover` | Нээсэн бүсүүдээ харна |
| `a!explore` | Cooldown-той exploration; resource, NPC, enemy мөр, hidden location, story |
| `a!npc` | Одоогийн бүсийн NPC-тэй ярьж сэжүүр сонсох |
| `a!story` | Нээсэн story scene-үүдээ унших |
| `a!materials` | Судалгаагаар олсон материалыг харах |
| `a!enemies` | Одоогийн бүсэд нээгдсэн enemy ID-уудыг харах |
| `a!profile`, `a!status`, `a!dashboard` | Өөрийн интерактив profile; profile нь Skills, Inventory, Bio руу орно |
| `a!profile @member` | Бусдын нийтэд харагдах profile |
| `a!cooldowns` | Daily, work, crime, rob, adventure, boss, hunt, fish, collection cooldown |
| `a!rank` | Түвшин/XP-г товч харуулна |
| `a!ping` | Gateway latency |
| `a!settings` | Серверийн prefix/tax/log channel |

## Эдийн засаг ба дүр

`a!balance`, `a!deposit <дүн>`, `a!withdraw <дүн>`, `a!transfer @хүн <дүн>`,
`a!daily`, `a!work`, `a!crime`, `a!rob @хүн`, `a!jail`, `a!bail`, `a!skills`,
`a!upgrade <skill>`, `a!activate <skill>`, `a!shop`, `a!buy <item> <тоо>`,
`a!inventory`, `a!use <item>`, `a!equip <title>`, `a!leaderboard [level|wealth|casino]`.

## Collection, тоглоом, casino

- Collection: `a!characters`, `a!roll`, `a!dailyroll`, `a!collection`,
  `a!wish <character_id>`, `a!giftchar @хүн <character_id>`, `a!collectiontop`.
- Games: `a!adventure [dungeon_id]`, `a!boss [boss_id]`,
  `a!duel [@хүн] [бооцоо]`, `a!hunt`, `a!fish`.
- Persistent combat: `a!enemies`, `a!fight <enemy_id>`, `a!combat [session_id]`,
  `a!attack [session_id]`, `a!defend [session_id]`, `a!ability [session_id]`,
  `a!flee [session_id]`, `a!challenge @хүн`, `a!accept <session_id>`,
  `a!combatlog <session_id>`.
- Dungeon catalog: 20 entries; `a!adventure` shows level-unlocked entries,
  and `a!adventure <dungeon_id>` starts a selected run. The info panel lists
  every unlocked entry; the selector offers its first 12 entries.
- World boss catalog: 15 entries; the selector includes only bosses unlocked
  for the player's level.
- Casino: `a!slots`, `a!blackjack`, `a!roulette`, `a!minefield`,
  `a!coinflip <дүн> <heads|tails>`, `a!crash`, `a!lottery`.
- Reactions: `a!kill`, `a!hug`, `a!pat`, `a!slap`, `a!punch`, `a!kiss`,
  `a!cuddle`, `a!blush`, `a!cry`, `a!dance`, `a!smile`, `a!smug`, `a!wave`,
  `a!scared`, `a!sleep`, `a!stare`, `a!bite`, `a!mad`, `a!pout`, `a!wink`.

## Admin

`/admin economy`, `/admin jail`, `/admin shop`, `/admin skill`,
`/admin config`. Discord administrator permission required.

World map, class сонголт, profile хадгалалт, travel, explore/NPC/story/material
discovery, region enemy catalog, persistent PvE болон consensual PvP combat
ажиллана. `a!start` нь өмнө help-ийн alias байсан; цэс нээхэд `a!menu` эсвэл
`a!help` ашиглана.

Combat session 15 минут үйлдэлгүй бол хугацаа дуусна; идэвхтэй session-ууд
процесс restart-ийн дараа үргэлжилнэ. Reward нь XP outbox болон idempotency
key ашиглана. Шинэ dungeon болон boss coin rewards economy simulation-аар
хараахан баталгаажаагүй. Quest, profession, player guild/party/trade, 100+
collection, 60+ achievements болон production rollout нь үлдсэн үе шат юм.
