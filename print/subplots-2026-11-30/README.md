# Subplot cards, 30 November 2026

The 21 subplots on the sheet's Subplots tab. Built in Print Shop (Chapters game, design "Subplots (30 Nov)"), built from the Twists (30 Nov) layout.

- **Size:** poker, 2.5 x 3.5 in (Peter, 30 Nov: "Subplot cards need to be poker-size"). On CS3 it is the Poker Deck.
- **Look:** the effect text fills the card, with inline icons. The background is a light wash of the subplot's genre: blue for Voyages, green for Epics, purple for Gothic Horror. No name is printed, as on the twists.
- **Printing:** [subplots-poker-cutlines.pdf](subplots-poker-cutlines.pdf), with cut lines.
- **Tabletop Simulator:** [tts-face.png](tts-face.png) is the face sheet.
- **Icons ([icons/](icons/)):**
  - `vabook`, `epbook`, `ghbook`: the book icon filled with the genre's colour (Peter: "each book is just a book specifically of that genre, can be represented by color").
  - The other icons (`page`, `inkling`, `backstory`, `book`, `character`) are the game's existing ones.
- **Script:** [subplots_2026_11_30.py](subplots_2026_11_30.py) reloads the cards from the sheet and makes the genre book icons. It talks to Print Shop's local API (127.0.0.1:42590).
