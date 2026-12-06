import os
import sys

ROOT = os.path.abspath("upstream")
sys.path.insert(0, ROOT)
from rbx import fetch, rbxm, model

ASSETS = [
    ("town", 14823232878),
    ("kip", 140471849933649),
    ("dad", 2128423326),
    ("mom", 110736695123655),
    ("grandmother", 102799138912422),
    ("milo", 4904844800),
    ("leo", 9897396789),
    ("mayor", 5933044292),
    ("dante", 16132707525),
    ("police", 75973767),
    ("nurse", 4456239730),
]

lines = []
for name, aid in ASSETS:
    lines.append(f"=== {name} ({aid}) ===")
    try:
        data = fetch.fetch(aid)
        k = fetch.kind(data)
        lines.append(f"  bytes={len(data)} kind={k}")
        if k == "model":
            roots = rbxm.load(data)
            counts = {}
            extras = []
            for r in roots:
                for d in [r] + list(r.descendants()):
                    counts[d.class_name] = counts.get(d.class_name, 0) + 1
                    if d.class_name in ("Shirt", "Pants", "ShirtGraphic", "Accessory", "BodyColors", "Humanoid"):
                        extras.append((d.class_name, d.name, {k2: v2 for k2, v2 in d.props.items() if "Template" in k2 or "Id" in k2 or "Color" in k2 or "RigType" in k2}))
            lines.append(f"  classes={counts}")
            for ex in extras[:20]:
                lines.append(f"  extra: {ex}")
            if name != "town":
                try:
                    out, meta = model.convert(aid)
                    lines.append(f"  model.convert OK: size={meta.get('size_studs')} stats={meta.get('stats')}")
                except Exception as me:
                    lines.append(f"  model.convert ERR: {me}")
    except Exception as e:
        lines.append(f"  ERR: {e}")

report = "\n".join(lines)
print(report)
with open("assets_report.txt", "w") as f:
    f.write(report)
