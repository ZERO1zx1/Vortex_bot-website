# Командын лавлах

Player команд prefix ашиглана (`a!` default; guild админ өөрчилж болно).
Админ тохиргоо slash-only хэвээр.

## Player Hub

| Команд | Үйлдэл |
|---|---|
| `a!menu`, `a!start`, `a!help` | Ангилалтай командын цэс нээнэ |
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

World, quest, profession, player guild/party/trade болон class selection
командууд одоогоор **төлөвлөгдсөн**, ашиглах боломжгүй.
