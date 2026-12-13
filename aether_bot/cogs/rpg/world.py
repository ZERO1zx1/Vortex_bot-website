"""Character onboarding and the persistent world map."""

from __future__ import annotations

from discord.ext import commands

from cogs._bot_types import AetherBotProtocol
from cogs._helpers import maybe_error, send_embed
from core.exceptions import AetherError
from services.rpg.world_service import (
    CLASS_BY_ID,
    CONTENT_BY_REGION,
    REGION_BY_ID,
)
from ui.embeds import base_embed


def _class_lines() -> list[str]:
    lines: list[str] = []
    for item in CLASS_BY_ID.values():
        stats = item.stats
        lines.append(
            f"{item.icon} **{item.name}** · `{item.id}` · {item.role}\n"
            f"{item.description}\n"
            f"STR {stats['strength']} · AGI {stats['agility']} · INT {stats['intelligence']} · "
            f"DEF {stats['defense']} · HP {stats['max_hp']} · MP {stats['max_mana']}"
        )
    return lines


class World(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot: AetherBotProtocol = bot  # type: ignore[assignment]

    @commands.command(name="classes")
    async def classes(self, ctx: commands.Context) -> None:
        embed = base_embed(
            "🌌 Aether классууд",
            "Class сонголт одоогоор байнгын. Шинэ дүрээ `a!start <class_id>` гэж үүсгэнэ.",
        )
        for line in _class_lines():
            title, _, body = line.partition("\n")
            embed.add_field(name=title, value=body, inline=False)
        await send_embed(ctx, embed)

    @commands.command(name="character", aliases=["class"])
    async def character(self, ctx: commands.Context) -> None:
        profile = await self.bot.world.profile(ctx.author.id)
        if profile is None:
            embed = base_embed(
                "🧭 Дүрээ эхлүүл",
                "Эхлээд class сонгоно уу. Одоогийн economy, level, skill-ийн ахиц хэвээр үлдэнэ.\n"
                "`a!classes` · `a!start <class_id> [region_id]`",
            )
            for line in _class_lines():
                title, _, body = line.partition("\n")
                embed.add_field(name=title, value=body, inline=False)
            await send_embed(ctx, embed)
            return
        selected_class = CLASS_BY_ID[profile.class_id]
        region = REGION_BY_ID[profile.region_id]
        stats = selected_class.stats
        embed = base_embed(
            f"{selected_class.icon} {ctx.author.display_name} · {selected_class.name}",
            f"{selected_class.description}\n\nОдоогийн бүс · {region.icon} **{region.name}**",
        )
        embed.add_field(
            name="Үндсэн үзүүлэлт",
            value=(
                f"STR **{stats['strength']}** · AGI **{stats['agility']}** · "
                f"INT **{stats['intelligence']}** · DEF **{stats['defense']}**\n"
                f"HP **{stats['max_hp']}** · MP **{stats['max_mana']}** · "
                f"Critical **{stats['critical_chance_pct']}%** · "
                f"Resistance **{stats['resistance_pct']}%**"
            ),
            inline=False,
        )
        embed.set_footer(text="Class-ийг сонгосны дараа одоогоор өөрчлөх боломжгүй.")
        await send_embed(ctx, embed)

    @commands.command(name="start")
    async def start(
        self,
        ctx: commands.Context,
        class_id: str | None = None,
        region_id: str = "neon-district",
    ) -> None:
        if class_id is None:
            embed = base_embed(
                "🌠 Aether-ийн аяллаа эхлүүл",
                "Class-аа сонгоод эхний бүсэд орно. Өмнөх wallet, level, XP, skill point-д өөрчлөлт орохгүй.\n"
                "Жишээ: `a!start vanguard` эсвэл `a!start arcanist neon-district`",
            )
            for line in _class_lines():
                title, _, body = line.partition("\n")
                embed.add_field(name=title, value=body, inline=False)
            await send_embed(ctx, embed)
            return
        try:
            profile = await self.bot.world.start(ctx.author.id, class_id, region_id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        selected_class = CLASS_BY_ID[profile.class_id]
        region = REGION_BY_ID[profile.region_id]
        embed = base_embed(
            f"{selected_class.icon} Аялал эхэллээ",
            f"**{selected_class.name}** class · {region.icon} **{region.name}** бүс\n"
            f"`a!world` газрын зураг · `a!character` дүр · `a!travel <region_id>` аялах",
        )
        await send_embed(ctx, embed)

    @commands.command(name="world", aliases=["map", "regions"])
    async def world(self, ctx: commands.Context) -> None:
        profile = await self.bot.world.profile(ctx.author.id)
        user = await self.bot.user_repo.get(ctx.author.id)
        level = user.level if user is not None else 1
        discovered = set(await self.bot.world.discoveries(ctx.author.id))
        rows: list[str] = []
        for region in self.bot.world.regions():
            if level < region.min_level:
                state = f"🔒 Lv.{region.min_level}"
            elif profile is not None and profile.region_id == region.id:
                state = "📍 Та энд байна"
            elif region.id in discovered:
                state = "✓ Нээгдсэн"
            else:
                state = "◇ Нээлттэй"
            rows.append(f"{region.icon} **{region.name}** · `{region.id}` · {state}")
        description = "\n".join(rows)
        if profile is None:
            description += "\n\nClass сонгож аяллаа эхлүүлэх: `a!start <class_id>`"
        else:
            selected_class = CLASS_BY_ID[profile.class_id]
            description = (
                f"{selected_class.icon} {selected_class.name} · **Lv.{level}**\n\n"
                + description
            )
        embed = base_embed("🗺️ Aether World", description)
        if profile is not None:
            embed.add_field(
                name="Орчны нөлөө",
                value=CONTENT_BY_REGION[profile.region_id].environment,
                inline=False,
            )
        await send_embed(ctx, embed)

    @commands.command(name="travel")
    async def travel(self, ctx: commands.Context, region_id: str) -> None:
        try:
            profile = await self.bot.world.travel(ctx.author.id, region_id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        region = REGION_BY_ID[profile.region_id]
        await send_embed(
            ctx,
            base_embed(
                f"{region.icon} {region.name}",
                f"{region.description}\n\nТүвшин нээх шаардлага · Lv.{region.min_level} · `a!world`",
            ),
        )

    @commands.command(name="discover")
    async def discover(self, ctx: commands.Context) -> None:
        profile = await self.bot.world.profile(ctx.author.id)
        if profile is None:
            await send_embed(
                ctx,
                base_embed(
                    "🔎 Нээлтүүд",
                    "Дүр үүсгэсний дараа бүсээр аялахад шинэ нээлтүүд энд бүртгэгдэнэ. `a!start <class_id>`",
                ),
            )
            return
        found = await self.bot.world.discoveries(ctx.author.id)
        names = [
            f"{REGION_BY_ID[item].icon} **{REGION_BY_ID[item].name}**"
            if item in REGION_BY_ID
            else f"◇ `{item}`"
            for item in found
        ]
        await send_embed(
            ctx,
            base_embed(
                "🔎 Нээлтүүд",
                "\n".join(names) if names else "Одоогоор нээлт байхгүй.",
            ),
        )

    @commands.command(name="explore")
    async def explore(self, ctx: commands.Context) -> None:
        try:
            result = await self.bot.world.explore(ctx.author.id, ctx.message.id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        region = REGION_BY_ID[result.region_id]
        content = CONTENT_BY_REGION[result.region_id]
        embed = base_embed(
            f"{region.icon} {region.name} · Судалгаа",
            f"{content.environment}\n\n{result.text}",
        )
        if result.story_scene:
            embed.add_field(
                name="Түүхийн хэсэг", value=result.story_scene, inline=False
            )
        if result.xp_awarded:
            embed.add_field(name="Ахиц", value=f"+{result.xp_awarded} XP", inline=True)
        if result.replayed:
            embed.set_footer(
                text="Энэ Discord мессежийн exploration өмнө боловсруулагдсан."
            )
        else:
            embed.set_footer(text="Дараагийн судалгаа 5 минутын дараа боломжтой.")
        await send_embed(ctx, embed)

    @commands.command(name="npc")
    async def npc(self, ctx: commands.Context) -> None:
        try:
            region, character = await self.bot.world.local_npc(ctx.author.id)
        except AetherError as exc:
            await maybe_error(ctx, exc)
            return
        await send_embed(
            ctx,
            base_embed(
                f"{region.icon} {character.name} · {region.name}",
                f"“{character.greeting}”\n\n**Сэжүүр** · {character.clue}",
            ),
        )

    @commands.command(name="story")
    async def story(self, ctx: commands.Context) -> None:
        scenes = await self.bot.world.story_scenes(ctx.author.id)
        embed = base_embed(
            "📖 Aether Story",
            "\n\n".join(f"**{region.name}**\n{scene}" for region, scene in scenes)
            if scenes
            else "Эхний түүхийн хэсгийг нээхийн тулд `a!start <class_id>` дараа `a!explore` ашиглана.",
        )
        await send_embed(ctx, embed)

    @commands.command(name="materials")
    async def materials(self, ctx: commands.Context) -> None:
        materials = await self.bot.world.materials(ctx.author.id)
        description = (
            "\n".join(
                f"{item.icon} **{item.name}** ×{quantity}"
                for item, quantity in materials
            )
            if materials
            else "Одоогоор материал алга. Бүсээ судалж, нөөц олно уу: `a!explore`."
        )
        await send_embed(ctx, base_embed("🎒 Материал", description))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(World(bot))
