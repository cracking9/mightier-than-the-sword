"""Copy the overhaul's boards, style guide and build scripts into the fork's print/overhaul-2026-12-04/ (4 Dec 2026)."""
import shutil, pathlib

SRC = pathlib.Path("/Users/peterhayward/Ranch/mightier/overhaul-2026-12-04")
OUT = pathlib.Path("/Users/peterhayward/Projects/mightier-than-the-sword/print/overhaul-2026-12-04")
(OUT / "boards").mkdir(exist_ok=True)
(OUT / "scripts").mkdir(exist_ok=True)
shutil.copy2(SRC / "renders/bookshelf/01-the-bookshelf.png", OUT / "boards/the-bookshelf.png")
shutil.copy2(SRC / "renders/plotline/01-plotline.png", OUT / "boards/plotline-track.png")
shutil.copy2(SRC / "STYLE-GUIDE.md", OUT / "STYLE-GUIDE.md")
for n in ["oh_lib.py", "build_art.py", "build_backs.py", "build_boards.py", "build_book.py", "build_cards.py",
          "print_pdfs_for_fork.py", "fill_fork_folder.py"]:
    shutil.copy2(SRC / "scripts" / n, OUT / "scripts" / n)
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(p.relative_to(OUT), p.stat().st_size)
