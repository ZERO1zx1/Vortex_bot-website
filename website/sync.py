import json
from pathlib import Path

root = Path(__file__).resolve().parent
data = root.parent / "aether_bot/data/rpg"
catalog = {key: json.loads((data / f"{key}.json").read_text(encoding="utf8"))
           for key in ("classes", "regions")}
(root / "catalog.js").write_text("export const catalog = " + json.dumps(
    catalog, ensure_ascii=False, indent=2) + ";\n", encoding="utf8")
