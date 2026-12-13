"""Help view — StringSelect категорий + Search + Pagination + Localization."""

from __future__ import annotations

from typing import Any

import discord

from ui.common.base import AetherView
from ui.common.modals import SearchModal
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


# Localization support
LOCALES = {
    "mn": {
        "search": "🔍 Хайх",
        "search_placeholder": "Командын нэр эсвэл түлхүүр үг бичнэ үү...",
        "pagination_prev": "◀ Өмнөх",
        "pagination_next": "Дараахи ▶",
        "page_info": "Хуудас {current}/{total}",
        "no_results": "Тухайн хайлтаар команд олдсонгүй.",
        "all_commands": "Бүх команд",
    },
    "en": {
        "search": "🔍 Search",
        "search_placeholder": "Type command name or keyword...",
        "pagination_prev": "◀ Prev",
        "pagination_next": "Next ▶",
        "page_info": "Page {current}/{total}",
        "no_results": "No commands found for this search.",
        "all_commands": "All Commands",
    },
}


def get_locale(interaction: discord.Interaction) -> str:
    """Determine user's locale from interaction."""
    # Check user's locale preference (could be stored in DB)
    # For now, use Discord's locale
    locale = str(interaction.locale or "en")
    if locale.startswith("mn"):
        return "mn"
    return "en"


def t(interaction: discord.Interaction, key: str) -> str:
    """Translate key for interaction's locale."""
    locale = get_locale(interaction)
    return LOCALES.get(locale, LOCALES["en"]).get(key, key)


class HelpView(AetherView):
    def __init__(
        self,
        author_id: int,
        category: str = "start",
        prefix: str = "a!",
        locale: str = "en",
    ) -> None:
        super().__init__(author_id, timeout=300.0)
        self.category = category
        self.prefix = prefix
        self.locale = locale
        self.search_mode = False
        self.search_results: list[tuple[str, str, str]] = []
        self.search_page = 0

        # Category select
        self.category_select: discord.ui.Select[Any] = discord.ui.Select(
            placeholder="🗂️ Категори сонгох...",
            options=self._options(),
            custom_id="help_category",
        )
        self.category_select.callback = self._select_category  # type: ignore[method-assign]
        self.add_item(self.category_select)

        # Search button
        self.search_button: discord.ui.Button[Any] = discord.ui.Button(
            label=t(self._dummy_interaction(), "search"),
            style=discord.ButtonStyle.secondary,
            custom_id="help_search",
        )
        self.search_button.callback = self._search_callback  # type: ignore[method-assign]
        self.add_item(self.search_button)

        self._sync()

    def _dummy_interaction(self) -> discord.Interaction:
        """Create a dummy interaction for translation in __init__."""

        class DummyInteraction:
            locale = "en"

        return DummyInteraction()  # type: ignore[return-value]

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
        # Update search button label
        self.search_button.label = t(self._dummy_interaction(), "search")

    def _get_all_commands(self) -> list[tuple[str, str, str]]:
        """Get all commands as (category, command, description) tuples."""
        results = []
        for cat in CATEGORY_ORDER:
            for cmd, desc in CATEGORY_COMMANDS[cat]:
                results.append((cat, cmd, desc))
        return results

    def _search(self, query: str) -> list[tuple[str, str, str]]:
        """Search commands by name or description."""
        query = query.lower().strip()
        if not query:
            return self._get_all_commands()
        results = []
        for cat, cmd, desc in self._get_all_commands():
            if query in cmd.lower() or query in desc.lower():
                results.append((cat, cmd, desc))
        return results

    async def _search_callback(self, interaction: discord.Interaction) -> None:
        """Open search modal."""
        modal = SearchModal(
            title=t(interaction, "search"),
            placeholder=t(interaction, "search_placeholder"),
            on_submit=self._on_search_submit,
        )
        await interaction.response.send_modal(modal)

    async def _on_search_submit(
        self, interaction: discord.Interaction, query: str
    ) -> None:
        """Handle search results."""
        self.search_mode = True
        self.search_results = self._search(query)
        self.search_page = 0
        self._sync_search_view()
        embed = self._build_search_embed(interaction)
        await interaction.response.edit_message(embed=embed, view=self)

    def _sync_search_view(self) -> None:
        """Update view for search mode."""
        # Remove category select, add pagination
        if self.category_select in self.children:
            self.remove_item(self.category_select)
        if self.search_button in self.children:
            self.remove_item(self.search_button)

        # Add pagination buttons
        if self.search_results:
            total_pages = (len(self.search_results) + 9) // 10
            if total_pages > 1:
                prev_btn: discord.ui.Button[Any] = discord.ui.Button(
                    label=t(self._dummy_interaction(), "pagination_prev"),
                    style=discord.ButtonStyle.secondary,
                    custom_id="help_prev",
                    disabled=self.search_page == 0,
                )
                prev_btn.callback = self._prev_page  # type: ignore[method-assign]
                self.add_item(prev_btn)

                next_btn: discord.ui.Button[Any] = discord.ui.Button(
                    label=t(self._dummy_interaction(), "pagination_next"),
                    style=discord.ButtonStyle.secondary,
                    custom_id="help_next",
                    disabled=self.search_page >= total_pages - 1,
                )
                next_btn.callback = self._next_page  # type: ignore[method-assign]
                self.add_item(next_btn)

                # Page indicator
                page_btn: discord.ui.Button[Any] = discord.ui.Button(
                    label=t(self._dummy_interaction(), "page_info").format(
                        current=self.search_page + 1, total=total_pages
                    ),
                    style=discord.ButtonStyle.secondary,
                    disabled=True,
                )
                self.add_item(page_btn)

        # Back button
        back_btn: discord.ui.Button[Any] = discord.ui.Button(
            label="⬅ Back to Categories",
            style=discord.ButtonStyle.primary,
            custom_id="help_back",
        )
        back_btn.callback = self._back_to_categories  # type: ignore[method-assign]
        self.add_item(back_btn)

    async def _prev_page(self, interaction: discord.Interaction) -> None:
        if self.search_page > 0:
            self.search_page -= 1
            self._sync_search_view()
            embed = self._build_search_embed(interaction)
            await interaction.response.edit_message(embed=embed, view=self)

    async def _next_page(self, interaction: discord.Interaction) -> None:
        total_pages = (len(self.search_results) + 9) // 10
        if self.search_page < total_pages - 1:
            self.search_page += 1
            self._sync_search_view()
            embed = self._build_search_embed(interaction)
            await interaction.response.edit_message(embed=embed, view=self)

    async def _back_to_categories(self, interaction: discord.Interaction) -> None:
        self.search_mode = False
        self.search_results = []
        self.search_page = 0
        self.add_item(self.category_select)
        self.add_item(self.search_button)
        # Remove pagination buttons
        for child in list(self.children):
            if getattr(child, "custom_id", None) in {
                "help_prev",
                "help_next",
                "help_back",
            }:
                self.remove_item(child)
        self._sync()
        embed = help_embed(self.category, self.prefix, self.locale)
        await interaction.response.edit_message(embed=embed, view=self)

    def _build_search_embed(self, interaction: discord.Interaction) -> discord.Embed:
        if not self.search_results:
            embed = base_embed(
                t(interaction, "all_commands"),
                t(interaction, "no_results"),
                color=0x8A2BE2,
            )
            return embed

        start = self.search_page * 10
        end = min(start + 10, len(self.search_results))
        page_results = self.search_results[start:end]

        lines = []
        for cat, cmd, desc in page_results:
            cat_title = CATEGORY_TITLES.get(cat, cat)
            lines.append(f"**[{cat_title}]** `{self.prefix}{cmd[2:]}` — {desc}")

        total_pages = (len(self.search_results) + 9) // 10
        embed = base_embed(
            f"🔍 Search Results ({len(self.search_results)} found)",
            "\n".join(lines) or t(interaction, "no_results"),
            color=0x8A2BE2,
        )
        embed.set_footer(text=f"Page {self.search_page + 1}/{total_pages}")
        return embed

    async def _select_category(self, interaction: discord.Interaction) -> None:
        self.category = self.category_select.values[0]
        self.search_mode = False
        self.search_results = []
        self._sync()
        embed = help_embed(self.category, self.prefix, self.locale)
        await interaction.response.edit_message(embed=embed, view=self)


def help_embed(category: str, prefix: str = "a!", locale: str = "en") -> discord.Embed:
    title = CATEGORY_TITLES[category]
    lines = "\n".join(
        f"`{prefix}{cmd[2:]}` — {desc}" for cmd, desc in CATEGORY_COMMANDS[category]
    )
    embed = base_embed(
        f"{title}",
        lines or "Команд нээгдээгүй.",
        color=0x8A2BE2,
    )
    # Add locale indicator
    locale_name = "Монгол" if locale == "mn" else "English"
    # Use the locale directly for the footer
    all_commands_text = LOCALES.get(locale, LOCALES["en"]).get(
        "all_commands", "All Commands"
    )
    embed.set_footer(text=f"Language: {locale_name} | {all_commands_text}")
    return embed
