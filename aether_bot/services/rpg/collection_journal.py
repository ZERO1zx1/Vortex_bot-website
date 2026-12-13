"""Permanent achievements derived from recorded gameplay and consensual card swaps."""

from __future__ import annotations

from dataclasses import dataclass

from core.database import Database
from core.exceptions import ValidationError
from core.locks import user_lock
from services.rpg.character_service import CHARACTER_BY_ID, CharacterService


@dataclass(frozen=True)
class Track:
    name: str
    title: str
    badge: str
    thresholds: tuple[int, ...]


TRACKS = {
    "album": Track(
        "Өөрөө сугалсан ялгаатай дүр",
        "Цуглуулагч",
        "📚",
        (1, 3, 5, 10, 20, 35, 60, 100),
    ),
    "rolls": Track(
        "Нийт сугалалт", "Дүр судлаач", "🎴", (1, 3, 6, 10, 20, 35, 60, 100)
    ),
    "gifts": Track(
        "Бэлэглэсэн дүр", "Өгөөмөр аялагч", "🎁", (1, 2, 3, 5, 8, 12, 18, 25)
    ),
    "journey": Track("Аяллын учрал", "Замч", "🥾", (1, 3, 6, 10, 15, 25, 40, 60)),
    "discovery": Track(
        "Тэмдэглэсэн нээлт", "Газрын зурагч", "🗺️", (1, 2, 3, 4, 5, 6, 8, 10)
    ),
    "combat": Track(
        "Тулаанд хийсэн үйлдэл", "Тулаанч", "⚔️", (1, 3, 6, 10, 20, 35, 55, 80)
    ),
    "level": Track(
        "Тоглогчийн түвшин", "Ахмад аялагч", "🌟", (2, 3, 4, 5, 7, 10, 15, 20)
    ),
    "legacy": Track(
        "Анхны цувралуудаас сугалсан ялгаатай дүр",
        "Өв хадгалагч",
        "📜",
        (1, 2, 4, 6, 10, 15, 20, 30),
    ),
}
LEGACY_IDS = tuple(card.id for card in CHARACTER_BY_ID.values() if not card.bio)
CHAPTERS = (
    (
        "Хавар",
        "Усны чимээ",
        (
            "Цас хайлахад булгаас зэс хонх цухуйв.",
            "Газрын зураг дээр хонхны дүрс голын эхийг заав.",
            "Аялагчид голын эхэнд хаврын анхны гүүрийг босгов.",
        ),
    ),
    (
        "Зун",
        "Шөнийн шуудан",
        (
            "Цаасан шувуу боомтод хоосон дугтуй унагав.",
            "Сарны гэрэлд дугтуйн дээр арлын нэр тодров.",
            "Шууданчид арал дээрх гэрэлт цамхагт захиаг хүргэв.",
        ),
    ),
    (
        "Намар",
        "Зэс үр",
        (
            "Цэцэрлэгийн сүүлчийн мод зэс үр унагав.",
            "Дархчууд үрийн доторх бяцхан түлхүүрийг олжээ.",
            "Түлхүүрээр үрийн санг нээж дараа хаврын тариаг хадгалав.",
        ),
    ),
    (
        "Өвөл",
        "Мөсөн архив",
        (
            "Мөсөн хананд мартагдсан замын тэмдэг гэрэлтэв.",
            "Архивын бичээч тэмдгүүдийг одны зурагтай тулгав.",
            "Тэнгэр цэлмэхэд тосгоны гэрлүүд хуучин замын дагуу асав.",
        ),
    ),
)


class CollectionJournal:
    def __init__(self, db: Database, cards: CharacterService):
        self.db = db
        self.cards = cards

    async def progress(self, user_id: int) -> tuple[dict[str, int], set[str]]:
        legacy_marks = ",".join("?" for _ in LEGACY_IDS)
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            await self.cards.users.get_or_create(user_id)
            row = await self.db.fetchone(
                "SELECT level, "
                "(SELECT COUNT(DISTINCT character_id) FROM character_rolls WHERE user_id=u.user_id) AS album, "
                "(SELECT COUNT(*) FROM character_rolls WHERE user_id=u.user_id) AS rolls, "
                "(SELECT COUNT(*) FROM character_gifts WHERE sender_id=u.user_id) AS gifts, "
                "(SELECT COUNT(*) FROM world_encounters WHERE user_id=u.user_id) AS journey, "
                "(SELECT COUNT(*) FROM player_discoveries WHERE user_id=u.user_id) AS discovery, "
                "(SELECT COUNT(*) FROM combat_actions WHERE actor_user_id=u.user_id) AS combat, "
                "(SELECT COUNT(DISTINCT character_id) FROM character_rolls WHERE user_id=u.user_id "
                f"AND character_id IN ({legacy_marks})) AS legacy FROM users u WHERE user_id=?",
                (*LEGACY_IDS, user_id),
            )
            assert row is not None
            stats = {key: int(row[key]) for key in TRACKS}
            earned = {
                str(item["award_id"])
                for item in await self.db.fetchall(
                    "SELECT award_id FROM journal_awards WHERE user_id=?", (user_id,)
                )
            }
            new = {
                f"{key}-{n}"
                for key, track in TRACKS.items()
                for n in track.thresholds
                if stats[key] >= n
            } - earned
            if new:
                await self.db.executemany(
                    "INSERT INTO journal_awards(user_id,award_id) VALUES (?,?) ON CONFLICT DO NOTHING",
                    [(user_id, award) for award in sorted(new)],
                )
            return stats, earned | new

    async def equip(self, user_id: int, award: str) -> None:
        _, earned = await self.progress(user_id)
        if award not in earned:
            raise ValidationError("Энэ амжилтыг хараахан нээгээгүй байна.")
        key, rank = award.split("-")
        track = TRACKS[key]
        async with self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            await self.db.execute(
                "UPDATE users SET active_title=? WHERE user_id=?",
                (f"{track.badge} {track.title} · {rank}", user_id),
            )
            await self.db.execute(
                "INSERT INTO journal_settings(user_id,title_id) VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET title_id=excluded.title_id",
                (user_id, award),
            )

    async def feature(self, user_id: int, card: str) -> None:
        async with user_lock(user_id), self.db.transaction():
            await self.db.advisory_xact_lock(user_id)
            if not await self.owns(user_id, card):
                raise ValidationError("Үзэсгэлэнд өөрийн эзэмшдэг дүрийг сонгоно уу.")
            await self.db.execute(
                "INSERT INTO journal_settings(user_id,featured_card) VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET featured_card=excluded.featured_card",
                (user_id, card),
            )

    async def owns(self, user_id: int, card: str) -> bool:
        return bool(
            await self.db.fetchval(
                "SELECT copies FROM character_collection WHERE user_id=? AND character_id=?",
                (user_id, card),
            )
        )

    async def offer(
        self, sender: int, recipient: int, offered: str, requested: str, offer_id: int
    ) -> None:
        if (
            sender == recipient
            or offered == requested
            or offered not in CHARACTER_BY_ID
            or requested not in CHARACTER_BY_ID
        ):
            raise ValidationError("Хоёр өөр дүр болон өөр тоглогч сонгоно уу.")
        low, high = sorted((sender, recipient))
        async with user_lock(low), user_lock(high), self.db.transaction():
            await self.db.advisory_xact_lock(low)
            await self.db.advisory_xact_lock(high)
            existing = await self.db.fetchone(
                "SELECT * FROM card_offers WHERE offer_id=?", (offer_id,)
            )
            if existing:
                if tuple(
                    existing[key]
                    for key in ("sender_id", "recipient_id", "offered", "requested")
                ) != (sender, recipient, offered, requested):
                    raise ValidationError("Саналын дугаар ашиглагдсан.")
                return
            if not await self.owns(sender, offered):
                raise ValidationError("Танд санал болгосон дүр байхгүй.")
            await self.cards.users.get_or_create(recipient)
            await self.db.execute(
                "INSERT INTO card_offers(offer_id,sender_id,recipient_id,offered,requested) VALUES (?,?,?,?,?)",
                (offer_id, sender, recipient, offered, requested),
            )

    async def resolve(self, actor: int, offer_id: int, *, cancel: bool = False) -> bool:
        row = await self.db.fetchone(
            "SELECT * FROM card_offers WHERE offer_id=?", (offer_id,)
        )
        if (
            not row
            or actor != row["recipient_id"]
            and not (cancel and actor == row["sender_id"])
        ):
            raise ValidationError("Энэ саналыг өөрчлөх эрхгүй байна.")
        sender, recipient = int(row["sender_id"]), int(row["recipient_id"])
        low, high = sorted((sender, recipient))
        status = "cancelled" if cancel else "accepted"
        async with user_lock(low), user_lock(high), self.db.transaction():
            await self.db.advisory_xact_lock(low)
            await self.db.advisory_xact_lock(high)
            changed = await self.db.execute(
                "UPDATE card_offers SET status=? WHERE offer_id=? AND status='open'",
                (status, offer_id),
            )
            if not changed:
                return False
            if not cancel:
                offered, requested = str(row["offered"]), str(row["requested"])
                for owner, card in ((sender, offered), (recipient, requested)):
                    if not await self.cards.characters.remove_copy(owner, card):
                        raise ValidationError(
                            "Солилцоонд шаардагдах дүр эзэмшигчид алга."
                        )
                await self.cards.characters.add_copy(sender, requested)
                await self.cards.characters.add_copy(recipient, offered)
            return True
