"""Rebuild src/data/chapters-content.json and print/component-studio/*.csv from the playtest sheet.
Usage: python3 scripts/sync-sheet.py   (reads the public gviz CSV export; rows with copies 0 are dropped)"""
import csv, io, json, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ID = "1BTtI27_6SqO6YJhufK1WaawX9lgafQbZwg-X9Dz1pJY"

def tab(name):
    url = f"https://docs.google.com/spreadsheets/d/{ID}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote(name)}"
    text = urllib.request.urlopen(url).read().decode("utf8")
    rows = list(csv.reader(io.StringIO(text)))
    head = [h.strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        d = {h: (r[i].strip() if i < len(r) else "") for i, h in enumerate(head) if h}
        if d.get("name") and int(d.get("copies") or 0) > 0:
            out.append(d)
    return out

def num(s): return int(s) if s != "" else None
books, chars, twists, subs, marks = (tab(n) for n in ["Books", "Characters", "Twists", "Subplots", "Bookmarks"])
content = {"source": f"https://docs.google.com/spreadsheets/d/{ID}/edit"}
content["books"], content["characters"], content["twists"], content["subplots"], content["bookmarks"] = [], [], [], [], []
bcsv = []
for b in books:
    icon, _, eff = b["ability text"].partition("\n")
    spaces = [b[f"page space {i}"] for i in range(1, 7) if b.get(f"page space {i}")]
    content["books"].append({"name": b["name"], "quantity": int(b["copies"]), "genre": b["genre"],
        "category": b["ability type (combat / arrival / special space)"], "effect": eff.strip(), "spaces": spaces})
    bcsv.append({"name": b["name"], "quantity": b["copies"], "genre": b["genre"], "icon": icon.strip(),
        "effect": eff.strip(), **{f"page_space_{i+1}": (spaces[i] if i < len(spaces) else "") for i in range(6)}})
ccsv = []
for c in chars:
    content["characters"].append({"quantity": int(c["copies"]), "name": c["name"], "power": int(c["power"]),
        "cost": num(c["ability cost"]), "type": c["ability type (ongoing / ink)"], "abilityName": c["ability name"],
        "ability": c["text"], "genre": c["genre"]})
    ccsv.append({"name": c["name"], "quantity": c["copies"], "genre": c["genre"], "power": c["power"],
        "cost": c["ability cost"], "type": c["ability type (ongoing / ink)"], "abilityName": c["ability name"], "ability": c["text"]})
tcsv = []
for t in twists:
    content["twists"].append({"quantity": int(t["copies"]), "name": t["name"], "cost": int(t["ink cost"]), "effect": t["text"], "genre": t["genre"]})
    tcsv.append({"name": t["name"], "quantity": t["copies"], "genre": t["genre"], "cost": t["ink cost"], "effect": t["text"]})
scsv = []
for s in subs:
    content["subplots"].append({"quantity": int(s["copies"]), "name": s["name"], "condition": s["text"],
        "ongoing": s["ongoing effect reward"], "instant": s["immediate reward"], "power": int(s["power"]), "genre": s["genre"]})
    scsv.append({"name": s["name"], "quantity": s["copies"], "genre": s["genre"], "condition": s["text"],
        "ongoing": s["ongoing effect reward"], "instant": s["immediate reward"], "power": s["power"]})
mcsv = []
for m in marks:
    content["bookmarks"].append({"quantity": int(m["copies"]), "name": m["name"], "effect": m["text"]})
    mcsv.append({"name": m["name"], "quantity": m["copies"], "effect": m["text"]})
(ROOT / "src/data/chapters-content.json").write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
for name, rows in [("Books", bcsv), ("Characters", ccsv), ("Twists", tcsv), ("Subplots", scsv), ("Bookmarks", mcsv)]:
    with open(ROOT / f"print/component-studio/{name}.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)
print({k: len(v) for k, v in content.items() if isinstance(v, list)})
