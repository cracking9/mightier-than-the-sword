# Twist cards, 30 November 2026

The 56 twists (60 cards) on the sheet's Twists tab. Built in Print Shop (Chapters game, design "Twists (30 Nov)").

- **Size:** mini euro, 44 × 68 mm (595 × 878 px at 300 dpi with 1/8 in bleed).
- **Look:** white card (no background colour). The effect text fills the safe area with inline icons.
- **Printing:** [twists-mini-euro-cutlines.pdf](twists-mini-euro-cutlines.pdf) has 12 cards per Letter page, 5 pages, with cut lines.
- **Tabletop Simulator:** [tts-face.png](tts-face.png) is the face sheet (10 × 7).
- **Icons ([icons/](icons/)):**
  - `twist`: a card with a capital T.
  - `buff`: a meeple flexing its biceps.
  - `inkling`, `page`, `face_down_twist`, `anysubplot`, `subplot` (a card with an S), `completesubplot`.
  - Names use underscores, not hyphens: CS3 renames hyphens, which would break the text tags.
  - [twist_icons.py](twist_icons.py) draws all of them.
- **Scripts:**
  - [twists_2026_11_30.py](twists_2026_11_30.py) reloads the card data from the sheet.
  - [twists_minieuro.py](twists_minieuro.py) sets the size and the plain look.
  - Both talk to Print Shop's local API (127.0.0.1:42590).
- **Component Studio:** CS3 has no mini euro size. There the design maps to the Mini Deck, 1.75 × 2.5 in. The text reflows to fit.
