"""Help view — StringSelect категорий."""

from __future__ import annotations

from typing import Any

import discord

from ui.common.base import AetherView, refresh_panel
from ui.embeds import base_embed

CATEGORY_ORDER: tuple[str, ...] = (
    "start",
    "economy",
    "rpg",
    "anime",
    "casino",
    "games",
    "system",
)

CATEGORY_TITLES: dict[str, str] = {
    "start": "🌠 Эхний аялал",
    "economy": "💠 Зоос ба банк",
    "rpg": "🌌 Дүр ба чадвар",
    "anime": "🎴 Анимэ дүр ба reaction",
    "casino": "🎰 Казино",
    "games": "🎮 Аялал ба тулаан",
    "system": "🔧 Тохиргоо",
}

CATEGORY_COMMANDS: dict[str, list[tuple[str, str]]] = {
    "start": [
        (
            "a!start <class_id>",
            "Class сонгож дүрээ үүсгэх; хуучин progress хэвээр үлдэнэ.",
        ),
        ("a!menu", "Аяллын цэс нээх."),
        ("a!world", "Бүсүүд, түвшний шаардлага, одоогийн байршил харах."),
        ("a!travel <region_id>", "Нээгдсэн бүс рүү аялах."),
        ("a!discover", "Нээсэн бүсүүдээ харах."),
        ("a!explore", "Бүсийн нөөц, enemy-ийн мөр, NPC болон story судлах."),
        ("a!npc", "Одоогийн бүсийн NPC-ээс сэжүүр сонсох."),
        ("a!story", "Нээсэн story хэсгүүдээ унших."),
        ("a!materials", "Цуглуулсан дэлхийн материалыг харах."),
        ("a!enemies", "Одоогийн бүсэд тулалдаж болох enemy, ID-г харах."),
        ("a!status", "Түвшин, XP, зоос болон чадвараа харах."),
        ("a!cooldowns", "Тоглох үйлдлүүдийн үлдсэн хугацааг харах."),
        ("a!profile", "Дүрийнхээ түвшин, XP-г хар."),
        ("a!daily", "Өдрийн шагналаа ав."),
        ("a!adventure", "Neon Cavern руу орж тулааны аргаа сонго."),
        ("a!boss", "3-р түвшинд Chrome Wyrm-тэй тулалд."),
    ],
    "economy": [
        ("a!balance", "Хэтэвч, банкны үлдэгдэл харах"),
        ("a!deposit 100", "Банкинд 100 зоос хийх"),
        ("a!withdraw 100", "Банкнаас 100 зоос авах"),
        ("a!transfer @хүн 100", "Тоглогчид 100 зоос илгээх"),
        ("a!daily", "Өдрийн шагнал авах"),
        ("a!work", "Ажлаа сонгоод зоос олох"),
        ("a!crime", "Эрсдэлтэй даалгавар сонгох"),
        ("a!rob @хүн", "Өөр тоглогчоос зоос хулгайлахыг оролдох"),
        ("a!jail", "Хоригдсон хугацаагаа харах"),
        ("a!bail", "Барьцаа төлж суллагдах"),
    ],
    "rpg": [
        ("a!profile", "Дүрийн үзүүлэлт"),
        ("a!leaderboard", "Тоглогчдын жагсаалт"),
        ("a!skills", "Чадвараа сонгож хөгжүүлэх"),
        ("a!shop", "Бараа сонгож авах"),
        ("a!inventory", "Цүнхээ нээх"),
        ("a!buy <бараа> 1", "Нэг ширхэг бараа авах"),
        ("a!use <бараа>", "Цүнхнээс эд зүйл хэрэглэх"),
        ("a!equip <цол>", "Цол зүүх"),
        ("a!upgrade <чадвар>", "Чадварт оноо зарцуулах"),
        ("a!activate <чадвар>", "Чадвараа идэвхжүүлэх"),
        ("a!rank", "Түвшин, XP-г товч харах"),
    ],
    "anime": [
        ("a!characters", "Сугалж болох 30 анимэ дүрийн ID"),
        ("a!roll", "150 зоосоор дүр сугалах; 15 минутын зайтай"),
        ("a!dailyroll", "Өдөр бүр нэг дүр үнэгүй сугалах"),
        ("a!collection", "Цуглуулсан дүрүүдээ харах"),
        ("a!wish <ID>", "Хүслийн дүр нэмэх эсвэл хасах (5 хүртэл)"),
        ("a!giftchar @хүн <ID>", "Цуглуулсан дүрээсээ бэлэглэх"),
        ("a!collectiontop", "Дүр цуглуулагчдын жагсаалт"),
        ("a!kill @хүн", "Анимэ тулааны GIF"),
        ("a!hug @хүн", "Тэврэх GIF"),
        ("a!pat @хүн", "Толгой илэх GIF"),
        ("a!slap @хүн", "Алгадах GIF"),
        ("a!punch @хүн", "Цохих GIF"),
        ("a!kiss @хүн", "Үнсэх GIF"),
        ("a!cuddle @хүн", "Эрхлүүлэх GIF"),
        ("a!wave @хүн", "Даллах GIF"),
        ("a!stare @хүн", "Ширтэх GIF"),
        ("a!bite @хүн", "Хазах GIF"),
        ("a!wink @хүн", "Нүд ирмэх GIF"),
        ("a!blush", "Ичингүйрэх GIF"),
        ("a!cry", "Уйлах GIF"),
        ("a!dance", "Бүжиглэх GIF"),
        ("a!smile", "Инээмсэглэх GIF"),
        ("a!smug", "Маадгар GIF"),
        ("a!scared", "Айх GIF"),
        ("a!sleep", "Унтах GIF"),
        ("a!mad", "Уурлах GIF"),
        ("a!pout", "Цорвойх GIF"),
    ],
    "casino": [
        ("a!slots", "Хүрд эргүүлэх"),
        ("a!blackjack", "Хөзөр нэмж 21-д ойртох"),
        ("a!roulette", "Рулетийн бооцоо сонгох"),
        ("a!minefield", "Минагүй нүд нээх"),
        ("a!coinflip 100 heads", "100 зоосоор сүлд буухыг таах"),
        ("a!crash", "Үржүүлэгч унахаас өмнө зоосоо авах"),
        ("a!lottery", "Сугалааны мэдээлэл харах"),
    ],
    "games": [
        ("a!adventure", "Бүс, тулааны арга сонгох"),
        ("a!boss", "Босстой хамтран тулалдах"),
        (
            "a!fight <enemy_id>",
            "Одоогийн бүсийн дайсантай хадгалагдах тулаан эхлүүлэх.",
        ),
        ("a!combat [session_id]", "Тулааны HP, MP, ээлж болон урилгыг харах."),
        ("a!attack [session_id]", "Энгийн цохилт хийх."),
        ("a!defend [session_id]", "Дараагийн цохилтын damage-ийг бууруулах."),
        ("a!ability [session_id]", "Class-ийн идэвхтэй чадвар ашиглах."),
        ("a!flee [session_id]", "PvE-ээс ухрах эсвэл PvP-д бууж өгөх."),
        ("a!challenge @тоглогч", "Бооцоо, валютгүй PvP урилга илгээх."),
        ("a!accept <session_id>", "Өөрт ирсэн PvP урилгыг зөвшөөрөх."),
        ("a!combatlog <session_id>", "Оролцсон тулааны сүүлийн үйлдлүүдийг харах."),
        ("a!duel", "Неон сэлэмчинтэй бооцоогүй бэлтгэл хийх"),
        ("a!duel @хүн 100", "100 зоосоор халз тулаанд урих"),
        ("a!hunt", "Ан хийж олз авах"),
        ("a!fish", "Загас барьж зоос олох"),
    ],
    "system": [
        ("a!help", "Командын цэс нээх"),
        ("a!ping", "Ботын хариу өгөх хугацаа"),
        ("a!settings", "Серверийн тохиргоо харах"),
    ],
}


def command_example(name: str, prefix: str) -> str:
    for entries in CATEGORY_COMMANDS.values():
        for example, _ in entries:
            usage = example.removeprefix("a!")
            if usage.split()[0] == name:
                return prefix + usage
    return prefix + name


class HelpView(AetherView):
    def __init__(
        self, author_id: int, category: str = "start", prefix: str = "a!"
    ) -> None:
        super().__init__(author_id, timeout=300.0)
        self.category = category
        self.prefix = prefix
        self.category_select: discord.ui.Select[Any] = discord.ui.Select(
            placeholder="🗂️ Категори сонгох...",
            options=self._options(),
            custom_id="help_category",
        )
        self.category_select.callback = self._select  # type: ignore[method-assign]
        self.add_item(self.category_select)
        self._sync()

    def _options(self) -> list[discord.SelectOption]:
        return [
            discord.SelectOption(
                label=CATEGORY_TITLES[key],
                value=key,
                default=key == self.category,
            )
            for key in CATEGORY_ORDER
        ]

    def _sync(self) -> None:
        self.category_select.options = self._options()

    async def _select(self, interaction: discord.Interaction) -> None:
        self.category = self.category_select.values[0]
        self._sync()
        embed = help_embed(self.category, self.prefix)
        await refresh_panel(interaction, embed=embed, view=self)

    def select(self, category: str) -> None:
        self.category = category
        self._sync()


def help_embed(category: str, prefix: str = "a!") -> discord.Embed:
    title = CATEGORY_TITLES[category]
    lines = "\n".join(
        f"`{prefix}{cmd[2:]}` — {desc}" for cmd, desc in CATEGORY_COMMANDS[category]
    )
    embed = base_embed(
        f"{title}",
        lines or "Команд нээгдээгүй.",
        color=0x8A2BE2,
    )
    return embed
