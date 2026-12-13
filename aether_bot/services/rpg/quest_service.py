"""Persistent quest journal. Domain events advance stages after an action commits."""

from dataclasses import dataclass
from datetime import UTC, datetime

from core.database import Database, Row
from core.event_bus import EventBus, QuestProgress
from core.exceptions import ValidationError
from core.locks import user_lock
from services.rpg.level_service import LevelService
from services.rpg.world_service import CONTENT_BY_REGION, REGION_BY_ID
from utils.time_utils import utcnow


@dataclass(frozen=True)
class Stage:
    key: str
    description: str
    count: int = 1


@dataclass(frozen=True)
class Quest:
    id: str
    title: str
    kind: str
    level: int
    stages: tuple[Stage, ...]
    dialogue: str
    xp: int
    prerequisite: str = ""
    discovery: str = ""

    def period(self, moment: datetime) -> str:
        date = moment.astimezone(UTC).date()
        if self.kind == "daily":
            return date.isoformat()
        if self.kind == "weekly":
            return date.strftime("%G-W%V")
        return "once"


def catalog() -> dict[str, Quest]:
    result = {}
    previous = ""
    for region in REGION_BY_ID.values():
        rid = region.id
        area = CONTENT_BY_REGION[rid]
        raw, salvage = area.resources[:2]
        enemy = area.enemies[0]
        explore = Stage(f"explore:{rid}", f"{region.name} бүсийг судлах", 2)
        resource = Stage(f"item:{raw.id}", f"{raw.name} олох")
        defeat = Stage(f"win:{enemy.id}", f"{enemy.name}-ийг ялах")
        npc = Stage(f"meet:{area.npc.id}", f"{area.npc.name}-тэй хайгуулын үеэр уулзах")
        assignments = [
            ("story", area.npc.clue, (explore, npc), previous, ""),
            ("daily", f"{region.name} · Замын эргүүл", (explore,), "", ""),
            ("weekly", f"{region.name} · Хангамжийн цуваа", (resource, defeat), "", ""),
            (
                "collection",
                f"{salvage.name} · Дээж авах",
                (Stage(f"item:{salvage.id}", salvage.name, 2),),
                "",
                "",
            ),
            ("combat", f"{enemy.name} · Харуулын захиалга", (defeat,), "", ""),
            (
                "hidden",
                area.hidden_location.name,
                (npc, resource),
                "",
                area.hidden_location.id,
            ),
            (
                "exploration",
                f"{region.name} · Тандалтын тайлан",
                (npc, explore),
                "",
                "",
            ),
        ]
        for kind, title, stages, prerequisite, discovery in assignments:
            qid = f"{rid}-{kind}"
            result[qid] = Quest(
                qid,
                title,
                kind,
                region.min_level,
                stages,
                area.npc.greeting,
                12 + region.min_level,
                prerequisite,
                discovery,
            )
        previous = f"{rid}-story"
    for job in (
        "miner",
        "blacksmith",
        "alchemist",
        "engineer",
        "hunter",
        "fisher",
        "enchanter",
        "explorer",
    ):
        qid = f"training-{job}"
        result[qid] = Quest(
            qid,
            f"{job} · Дадлага",
            "profession",
            1,
            (Stage(f"profession:{job}", f"{job} мэргэжлээр ажиллах", 3),),
            "Гурван удаа дадлага хийгээд эргэж ирээрэй.",
            25,
        )
    result["guild-vanguard"] = Quest(
        "guild-vanguard",
        "Хамтын ялалт",
        "guild",
        1,
        (Stage("guild:raid", "Гильдийн дайралтад амжилт гаргах"),),
        "Багаа бүрдүүлээд дайралтад ор.",
        35,
    )
    return result


QUESTS = catalog()


class QuestService:
    def __init__(self, db: Database, levels: LevelService, bus: EventBus) -> None:
        self.db = db
        self.levels = levels
        bus.subscribe(QuestProgress, self.advance)

    async def state(self, uid: int, qid: str) -> Row | None:
        q = self.definition(qid)
        return await self.db.fetchone(
            "SELECT * FROM quest_journal WHERE user_id=? AND quest_id=? AND period=?",
            (uid, qid, q.period(utcnow())),
        )

    @staticmethod
    def definition(qid: str) -> Quest:
        if qid not in QUESTS:
            raise ValidationError("Ийм даалгавар олдсонгүй.")
        return QUESTS[qid]

    async def available(self, uid: int) -> list[tuple[Quest, str]]:
        user = await self.levels.users.get(uid)
        level = user.level if user else 1
        rows = await self.db.fetchall(
            "SELECT quest_id,period,status FROM quest_journal WHERE user_id=?", (uid,)
        )
        current = {(r["quest_id"], r["period"]): str(r["status"]) for r in rows}
        claimed = {r["quest_id"] for r in rows if r["status"] == "claimed"}
        discoveries = {
            r["discovery_id"]
            for r in await self.db.fetchall(
                "SELECT discovery_id FROM player_discoveries WHERE user_id=? AND discovery_type='location'",
                (uid,),
            )
        }
        moment = utcnow()
        return [
            (q, current.get((q.id, q.period(moment)), "available"))
            for q in QUESTS.values()
            if q.level <= level
            and (not q.prerequisite or q.prerequisite in claimed)
            and (not q.discovery or q.discovery in discoveries)
        ]

    async def accept(self, uid: int, qid: str) -> None:
        q = self.definition(qid)
        async with user_lock(uid), self.db.transaction():
            await self.db.advisory_xact_lock(uid)
            await self.levels.users.get_or_create(uid)
            if q not in [entry for entry, _ in await self.available(uid)]:
                raise ValidationError("Даалгаврын урьдчилсан нөхцөл биелээгүй.")
            await self.db.execute(
                "INSERT INTO quest_journal(user_id,quest_id,period,reward_xp) VALUES(?,?,?,?) ON CONFLICT DO NOTHING",
                (uid, qid, q.period(utcnow()), q.xp),
            )

    async def advance(self, event: QuestProgress) -> None:
        uid = event.user_id
        if not event.idempotency_key or event.increment <= 0:
            return
        async with user_lock(uid), self.db.transaction():
            await self.db.advisory_xact_lock(uid)
            rows = await self.db.fetchall(
                "SELECT * FROM quest_journal WHERE user_id=? AND status='active'",
                (uid,),
            )
            if not rows:
                return
            inserted = await self.db.execute(
                "INSERT INTO quest_receipts(user_id,event_id,objective) VALUES(?,?,?) ON CONFLICT DO NOTHING",
                (uid, event.idempotency_key, event.quest_key),
            )
            if not inserted:
                return
            for row in rows:
                q = QUESTS[str(row["quest_id"])]
                if q.period(event.occurred_at) != row["period"]:
                    continue
                index = int(row["stage"])
                stage = q.stages[index]
                if stage.key != event.quest_key:
                    continue
                progress = int(row["progress"]) + event.increment
                if progress >= stage.count:
                    index += 1
                    progress = 0
                status = "ready" if index == len(q.stages) else "active"
                await self.db.execute(
                    "UPDATE quest_journal SET stage=?,progress=?,status=? WHERE user_id=? AND quest_id=? AND period=?",
                    (index, progress, status, uid, q.id, row["period"]),
                )

    async def claim(self, uid: int, qid: str) -> None:
        self.definition(qid)
        async with user_lock(uid), self.db.transaction():
            await self.db.advisory_xact_lock(uid)
            row = await self.db.fetchone(
                "SELECT * FROM quest_journal WHERE user_id=? AND quest_id=? AND status IN ('ready','claimed') ORDER BY CASE WHEN status='ready' THEN 0 ELSE 1 END, period DESC LIMIT 1",
                (uid, qid),
            )
            if row is None:
                raise ValidationError("Шагнал авахад бэлэн даалгавар алга.")
            await self.db.execute(
                "UPDATE quest_journal SET status='claimed' WHERE user_id=? AND quest_id=? AND period=?",
                (uid, qid, row["period"]),
            )
        await self.deliver(row)

    async def deliver(self, row: Row) -> None:
        if row["delivered"]:
            return
        uid, qid, period = int(row["user_id"]), str(row["quest_id"]), str(row["period"])
        await self.levels.award_xp(
            uid,
            int(row["reward_xp"]),
            source="quest",
            idempotency_key=f"quest:{uid}:{qid}:{period}",
        )
        await self.db.execute(
            "UPDATE quest_journal SET delivered=1 WHERE user_id=? AND quest_id=? AND period=?",
            (uid, qid, period),
        )

    async def recover(self) -> None:
        for row in await self.db.fetchall(
            "SELECT * FROM quest_journal WHERE status='claimed' AND delivered=0"
        ):
            await self.deliver(row)
