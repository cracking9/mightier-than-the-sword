# Visual overhaul, 4 December 2026

The new look for every component, one design per component. Built in Print Shop (Chapters game, the "Overhaul: …" designs) and tried on the Tabletop Simulator table.

- **Look:** see [STYLE-GUIDE.md](STYLE-GUIDE.md). Nothing is explained in words on the parts; layout, icons and shape carry the rules. The player reference card is the one exception.
- **Printing ([pdf/](pdf/)):** one PDF per component, real size, with cut lines and backs on mirrored pages for two-sided printing:
  - Cards: character card, epic power-up card, twist card, subplot card, player reference card.
  - Tiles and tokens: book tile, genre marker, character token, Trojan horse tokens, bookmark, order numbers, Jekyll and Hyde coin, Inklings, Inklords, plotline marker.
  - Boards: plotline track (Half Board, 5 × 10 in).
- **The Bookshelf ([boards/the-bookshelf.png](boards/the-bookshelf.png)):** Large Hex Mat, 9.5 × 8.25 in. It is wider than a Letter page, so it is here as a full-size picture instead of a PDF. [boards/plotline-track-v2.png](boards/plotline-track-v2.png) is the plotline at full size too (v2, 4 Dec: every page-Inkling reward is now a backstory Inkling; [plotline-track.png](boards/plotline-track.png) is the earlier version).
- **Plotline:** the three-icon version is the one in use.
- **Scripts ([scripts/](scripts/)):**
  - `build_cards.py`, `build_book.py`, `build_boards.py`, `build_art.py` and `build_backs.py` build the designs and pictures; `oh_lib.py` is their shared helper.
  - `print_pdfs_for_fork.py` makes the PDFs and `fill_fork_folder.py` fills this folder.
  - They talk to Print Shop's local API (127.0.0.1:42590).
- **Component Studio:** the overhaul designs are sent to CS3 as new components alongside the old ones; nothing old is replaced.
