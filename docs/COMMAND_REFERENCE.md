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
- Games: `a!adventure [dungeon]`, `a!boss`, `a!duel [@хүн] [бооцоо]`,
  `a!hunt`, `a!fish`.
- Casino: `a!slots`, `a!blackjack`, `a!roulette`, `a!minefield`,
  `a!coinflip <дүн> <heads|tails>`, `a!crash`, `a!lottery`.
- Reactions: `a!kill`, `a!hug`, `a!pat`, `a!slap`, `a!punch`, `a!kiss`,
  `a!cuddle`, `a!blush`, `a!cry`, `a!dance`, `a!smile`, `a!smug`, `a!wave`,
  `a!scared`, `a!sleep`, `a!stare`, `a!bite`, `a!mad`, `a!pout`, `a!wink`.

## Admin

`/admin economy`, `/admin jail`, `/admin shop`, `/admin skill`,
`/admin config`. Discord administrator permission required.

World map, class сонголт, profile хадгалалт, travel, explore/NPC/story/material
discovery ажиллана; enemy encounter нь одоогоор мөр илрүүлж, тулаан үүсгэхгүй.
Combat, quest, profession, player
guild/party/trade нь цаашдын үе шатанд байна. `a!start` нь өмнө help-ийн alias
байсан; цэс нээхэд `a!menu` эсвэл `a!help` ашиглана.
