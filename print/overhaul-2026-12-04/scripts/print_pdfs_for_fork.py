"""Make Print Shop's print PDFs (backs, cut marks) for every "Overhaul:" design and copy them, with the TTS face
renders, into the GitHub fork's print/overhaul-2026-12-04/ folder (4 Dec 2026)."""
import json, re, shutil, urllib.request, pathlib

PS = "http://127.0.0.1:42590"
GID = "kx7etfzq7cqwd9b0zf8n35mdzh8j5x1n"
OUT = pathlib.Path("/Users/peterhayward/Projects/mightier-than-the-sword/print/overhaul-2026-12-04")
(OUT / "pdf").mkdir(parents=True, exist_ok=True)


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(PS + path, data=data, method=method,
                               headers={"X-PrintShop": "1", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))


g = call("GET", f"/api/games/{GID}")
rows = []
for d in g["designs"]:
    if not d["name"].startswith("Overhaul:"):
        continue
    slug = re.sub(r"[^a-z0-9]+", "-", d["name"].split(":", 1)[1].lower()).strip("-")
    r = call("POST", f"/api/games/{GID}/print-pdf", {"design": d["id"], "backs": True, "marks": True, "open": False})
    dst = OUT / "pdf" / f"{slug}-cutlines.pdf"
    shutil.copy2(r["pdf"], dst)
    rows.append((d["name"].split(":", 1)[1].strip(), dst.name, r["pages"], r["bytes"]))
    print(rows[-1], flush=True)
json.dump(rows, open(OUT.parent.parent / ".overhaul-pdfs.json", "w"))
