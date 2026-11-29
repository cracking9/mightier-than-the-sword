"""Save every tab of the playtest sheet as CSV under docs/sheet-snapshot/ (a dated record of the canon sheet).
Usage: /opt/homebrew/bin/python3.13 scripts/snapshot-sheet.py"""
import urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ID = "1BTtI27_6SqO6YJhufK1WaawX9lgafQbZwg-X9Dz1pJY"
OUT = ROOT / "docs" / "sheet-snapshot"
OUT.mkdir(parents=True, exist_ok=True)
for name in ["Books", "Characters", "Twists", "Subplots", "Bookmarks"]:
    url = f"https://docs.google.com/spreadsheets/d/{ID}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote(name)}"
    text = urllib.request.urlopen(url, timeout=30).read().decode("utf8")
    (OUT / f"{name.lower()}.csv").write_text(text)
    print(name, len(text.splitlines()), "lines")
