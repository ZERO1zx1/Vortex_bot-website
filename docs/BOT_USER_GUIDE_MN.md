# Aether Bot хэрэглэгчийн гарын авлага

Энэ баримт нь Discord сервер дээр Aether MMORPG bot-ийг анх удаа ашиглах тоглогчид болон серверийн админуудад зориулсан Монгол хэл дээрх товч боловч бүрэн гарын авлага юм.

## 1. Эхлэхийн өмнө

Bot ажиллаж байгаа серверийн тоглогч bot-ийн командын prefix-ийг ашиглана. Анхдагч prefix нь `a!`. Серверийн админ prefix-ийг өөрчилсөн бол `a!`-ийн оронд тухайн prefix-ийг хэрэглэнэ.

Командын цэсийг харах:

```text
a!help
a!menu
```

Тусламжийн цэсний ангиллыг сонгоход эхлэх аялал, эдийн засаг, дүр, collection, казино, тоглоом, тохиргооны командууд гарна.

## 2. Анхны дүр үүсгэх дараалал

Шинэ тоглогч дараах дарааллаар эхэлбэл хамгийн ойлгомжтой.

```text
a!classes
a!start vanguard
a!profile
a!world
a!explore
```

`a!classes` нь зургаан class-ийн үүрэг болон үндсэн үзүүлэлтийг харуулна. `a!start <class_id>` нь дүрийг нэг удаа үүсгэнэ. Class сонголт хийсний дараа хуучин wallet, level, XP, skill point устахгүй. Хэрэв бүс зааж өгөх бол `a!start ranger neon-district` хэлбэр хэрэглэнэ.

Үндсэн class-ууд нь `vanguard`, `assassin`, `arcanist`, `guardian`, `ranger`, `technomancer` юм.

## 3. Дүр ба дэлхийн командууд

| Команд | Үүрэг | Жишээ |
|---|---|---|
| `a!profile` | Өөрийн level, XP, class, бүс, үзүүлэлтийг харах | `a!profile` |
| `a!status` | Profile-ийн alias | `a!status` |
| `a!dashboard` | Profile-ийн dashboard alias | `a!dashboard` |
| `a!rank` | Level болон XP-г товч харах | `a!rank` |
| `a!world` | Бүсүүд, level-ийн шаардлага, одоогийн байрлал | `a!world` |
| `a!travel <region_id>` | Нээгдсэн, level хүрсэн бүс рүү аялах | `a!travel cyber-ruins` |
| `a!discover` | Нээсэн бүс, байршлын жагсаалт | `a!discover` |
| `a!explore` | Одоогийн бүсийг судлах, resource, NPC, enemy, story илрүүлэх | `a!explore` |
| `a!npc` | Одоогийн бүсийн NPC-ийн яриа, сэжүүр | `a!npc` |
| `a!story` | Нээсэн story хэсгүүд | `a!story` |
| `a!materials` | Цуглуулсан материал | `a!materials` |
| `a!cooldowns` | Үлдсэн cooldown-ууд | `a!cooldowns` |

Бүс бүр level-ийн босготой. `a!world`-ийг ашиглан дараагийн бүс, шаардлагатай level-ээ шалгана.

## 4. XP, skill ба inventory

```text
a!skills
a!upgrade <skill_id>
a!activate <skill_id>
a!shop
a!buy <item_id> [тоо]
a!inventory
a!use <item_id>
a!equip <item_id>
```

`a!skills` нь skill tree-г харуулна. Upgrade хийхэд Skill Point зарцуулагдана. Active skill-ийг `a!activate` ашиглан cooldown-той идэвхжүүлнэ. Shop-ийн item-ийг `a!buy`-аар авч, inventory-оос `a!use`-аар хэрэглэнэ. Title төрлийн item-ийг `a!equip`-аар зүүнэ.

## 5. Wallet ба эдийн засаг

| Команд | Үүрэг |
|---|---|
| `a!balance` | Wallet болон банкны үлдэгдэл |
| `a!deposit <дүн>` | Wallet-оос банк руу хийх |
| `a!withdraw <дүн>` | Банкнаас wallet руу авах |
| `a!transfer @хүн <дүн>` | Өөр тоглогч руу зоос шилжүүлэх |
| `a!daily` | Өдрийн шагнал авах |
| `a!work [ажил]` | Ажил хийж зоос олох |
| `a!crime [crime_id]` | Эрсдэлтэй гэмт хэргийн үйлдэл сонгох |
| `a!rob @хүн` | Өөр тоглогчоос зоос авахыг оролдох |
| `a!jail` | Хоригийн төлөв харах |
| `a!bail` | Боломжтой бол барьцаа төлж суллагдах |
| `a!leaderboard [level\|wealth\|casino]` | Тэргүүлэгчдийн жагсаалт |

Дүнг эерэг бүхэл тоогоор оруулна. Wallet, bank, transfer-ийн үйлдэл atomic байдлаар хийгддэг.

## 6. Persistent combat

Эхлээд `a!enemies` ашиглаж тухайн бүсийн нээлттэй enemy болон ID-г харна.

```text
a!fight <enemy_id>
a!combat [session_id]
a!attack [session_id]
a!defend [session_id]
a!ability [session_id]
a!flee [session_id]
a!combatlog <session_id>
```

Session ID-г орхивол bot таны идэвхтэй тулааныг сонгоно. Тулаан 15 минутын хугацаатай бөгөөд bot дахин ассан ч хадгалагдсан төлөвөөс үргэлжилнэ. PvP нь бооцоогүй, хоёр тал зөвшөөрсөн хэлбэртэй.

```text
a!challenge @тоглогч
a!accept <session_id>
```

Урилгыг зөвшөөрсний дараа ээлжээр `attack`, `defend`, `ability`, `flee` командын аль нэгийг хэрэглэнэ. Нэг Discord мессежийг дахин илгээсэн тохиолдолд action болон XP давхар тооцогдохгүй.

## 7. Adventure, boss, hunt ба fish

```text
a!adventure [dungeon_id]
a!boss [boss_id]
a!duel [@тоглогч] [бооцоо]
a!hunt
a!fish
```

`a!adventure` нь нээгдсэн dungeon-уудыг харуулна. `a!boss` нь level хүрсэн boss-уудыг харуулна. `duel` нь хуучин PvP/wager горимд хамаарна. `hunt` болон `fish` нь cooldown-той resource/economy үйлдлүүд юм.

## 8. Anime collection

```text
a!characters
a!roll
a!dailyroll
a!collection
a!wish <character_id>
a!giftchar @хүн <character_id>
a!collectiontop
```

`a!characters` нь боломжтой дүрүүдийн ID-г харуулна. `a!roll` нь төлбөртэй сугалаа, `a!dailyroll` нь өдөр тутмын сугалаа. `a!wish` нь хүссэн дүрээ нэмэх эсвэл хасахад хэрэглэгдэнэ. Бэлэглэхийн өмнө тухайн дүр collection-д байгаа эсэхийг шалгана.

## 9. Казино

```text
a!slots
a!blackjack
a!roulette
a!minefield
a!coinflip <дүн> <heads|tails>
a!crash
a!lottery
```

Казино командууд виртуал Aether Coin ашигладаг. Бодит мөнгө, мөнгө буцаан авах, бодит валют руу хөрвүүлэх функц байхгүй. Бооцоо хийхийн өмнө `a!balance`-аар wallet-ээ шалгана.

## 10. Даалгавар, мэргэжил, guild ба урт хугацааны ахиц

Эдгээр командууд нь энэ development branch-д нэмэгдэж буй Aether 2.0 системүүдэд хамаарна.

```text
a!quests
a!quest <quest_id>
a!accept <quest_id>
a!claim <quest_id>
a!story

a!profession [profession]
a!gather [resource]
a!craft <recipe_id>
a!recipes
a!upgradegear <gear_id>

a!guild [create|invite|join|leave|storage]
a!party [create|invite|join|leave]
a!raid
a!friends [add|remove|list] [@хүн]
a!trade [offer|accept|cancel] ...

a!achievements
a!title [title_id]
a!season
a!playerstats
```

Эдгээрийн харагдах команд, зөвшөөрөл, database migration нь тухайн release-ийн тестээр баталгаажсан үед хэрэглэгчдэд нээгдэнэ. Quest-ийн reward claim нь idempotent. Guild storage, trade зэрэгт эзэмшил болон зөвшөөрлийн шалгалт хийгдэнэ.

## 11. Серверийн админд

Админ командууд нь prefix биш slash command хэлбэртэй бөгөөд Discord Administrator permission шаарддаг.

```text
/admin economy
/admin jail
/admin shop
/admin skill
/admin config
```

`/admin config` дотор серверийн prefix, татвар, log channel зэрэг тохиргоо бий. Prefix өөрчилсний дараа тоглогчид шинэ prefix-ээр `help` эсвэл `menu` дуудах ёстой.

## 12. Түгээмэл асуудал

`Unknown command` гарвал prefix буруу эсвэл bot тухайн серверт командын permission-гүй байна. `a!settings` болон `a!help`-ийг шалгана.

`Эхлээд дүрээ үүсгэнэ үү` гарвал `a!start <class_id>` ажиллуулна.

`Cooldown` гарвал `a!cooldowns` ашиглаж үлдсэн хугацааг харна.

`Түвшин хүрээгүй` гарвал `a!profile`, `a!world` ашиглаж шаардлагатай level-ээ шалгаад exploration, adventure, combat-аар ахина.

Тулаан тасарсан мэт харагдвал `a!combat` ажиллуулна. Session хугацаа дууссан бол шинэ `a!fight` эхлүүлнэ.

Bot хариу өгөхгүй байвал `a!ping` ажиллуулж, дараа нь Discord channel permission болон bot-ийн online төлөвийг серверийн админаас шалгуулна.

## 13. Хурдан эхлэх жишээ

```text
a!help
a!classes
a!start ranger
a!profile
a!explore
a!materials
a!enemies
a!fight street-drone
a!attack
a!combat
a!world
```

Энэ дараалал нь тусламж харах, дүр үүсгэх, дэлхий судлах, материал цуглуулах, enemy сонгох, хадгалагдах PvE тулаан эхлүүлэх, явцаа харах үндсэн урсгалыг үзүүлнэ.

## 14. Аюулгүй хэрэглээний санамж

Bot-д Discord token, database URL, нууц түлхүүр, төлбөрийн мэдээлэл илгээх шаардлагагүй. Админ командын үр дүнг зөвхөн эрх бүхий сувгаар ашиглана. Тоглогчийн хувийн мессежийн агуулгыг bot тоглоомын progress-д шаардлагагүй бол хадгалдаггүй.

Энэ гарын авлага нь bot-ийн prefix командын хэрэглээнд зориулагдсан. Production-д нээхээс өмнө тухайн release-ийн `docs/COMMAND_REFERENCE.md`, `docs/TEST_REPORT.md` болон серверийн тохиргоог хамт шалгана.
