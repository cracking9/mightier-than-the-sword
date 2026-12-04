# Mightier than the Sword: visual overhaul style guide

Round 2, 4 Dec 2026. Mock-ups only: one of each component, real data, built as "Overhaul: …" designs in Print Shop. Nothing has gone to Component Studio. See `contact-sheet.png` for everything at one scale. Round 1 renders are in `old/round1/`.

## Top rules

1. **Nothing is explained in words.** The game is built to be intuitive, and a printed instruction undermines that. Layout, arrows, numbering, icons and shape carry the meaning. No captions, no labels, no legends, no "how this works" lines on any component.
2. **Never caption an icon with its meaning. The icon is the word.** No "POWER" under the power icon, no "BACKSTORY" beside the hourglass, no "BOOKMARK" on the bookmark slot, no names under Inklings or Inklords.
3. Words that stay: names and titles, genre names, and the ability, goal or rule text that is the card's own effect.
4. The player reference card is the one place rules may be summarised in words, and the one place an icon key may appear.
5. Readability first. Art is big, but nothing a player has to read sits on top of art without a solid plate behind it.

A slot that waits for a piece shows a faint ghost of that piece, never its name.

## Palette

| Use | Colour | Hex |
|---|---|---|
| Ink (text, outlines, dark plates) | deep blue-black | `#1B2A38` |
| Paper (text plates, card bodies) | warm cream | `#F7EFE6` |
| Paper shade (borders, ruled lines) | tan | `#EADCC6` |
| Gold (Epic frames, trims, end spaces) | antique gold | `#C9A24B` |
| Bookmark / warnings / hop arrows | oxblood red | `#8E2C2C` |
| Twist cards | maroon | `#6B1F3A` |

Genre colours (dark for ribbons and frames, tint for backgrounds):

| Genre | Dark | Tint | Title font style |
|---|---|---|---|
| Voyages Extraordinaire | `#245887` | `#D6E6F2` | `h100_Voyages` (script) |
| Epics | `#4A7428` | `#E1ECD3` | `h100_Epics` (Greek-cut) |
| Gothic Horror | `#4A3A55` | `#DCD5E0` | `h100_Gothic_Horror` |

Player colours (Inklings, Inklords): Blue `#2F7FD1`, Green `#43A047`, Purple `#8E4EC6`, Red `#D8362B`, Yellow `#F2B705`. Each piece keeps a black outline and white eyes, so the five stay distinct for colour-blind players by position on the table rather than hue alone; Inklords add a crown and cape.

## Type

- Rules text, numbers, labels: Arimo (Regular, Bold, Italic). Never the genre fonts.
- Names of books, characters and genre markers: the genre's own display font, on a solid genre-colour ribbon.
- Text is fitted to its box in Print Shop (`h100`), with a size cap where a short line would otherwise balloon.

## Icons

- The existing house icon set stays, used by tag in sheet text (`<twist/>`, `<subplot/>`, `<backstory/>` …). Final conflict, power and move-to-book icons are in use.
- New this round: a bookmark icon and an Inklord figure (Chatty), both in the same flat, black-outlined manner.
- Icons always sit on Paper or white, never straight on art.
- A faint (about 22%) ghost icon marks where a piece goes: an Inkling ghost in every page space, an hourglass ghost in every backstory area.

## Components, sizes and grids

All sizes are CS3 / Game Crafter standard.

| Component | Size | Layout |
|---|---|---|
| Book tile | Domino Board, 4 x 8 in, landscape | Art full bleed. Top left: genre ribbon with icon badge, title in genre font, genre tab under it. Top right: bookmark slot. Bottom third: the page strip. |
| The Bookshelf | Large Hex Mat, 9.5 x 8.25 in | Three identical corner bands on alternate edges; centre panel with title, one shared rule and 7 pages; own backstory area below it. |
| Plotline track | Half Board, 5 x 10 in, landscape | Matt's three-lane layout, redrawn with house icons. No legend: each space shows its reward, chevrons on the lines show direction, red dashed arrows show hops, gold-ringed books mark the ends. |
| Genre marker | Small Square Tile, 2 in | Genre-colour frame, name ribbon, one rule on a paper plate. |
| Character card | Poker | Art full bleed, name ribbon top, power plate and subplot-limit plate down the left, ability box across the bottom third. Epics get a gold frame. One shared back. |
| Character token | Mini Circle Tile, 1.25 in | Face art, genre-colour ring, power number on a paper plate at the bottom. |
| Epic power-up card | Mini card | Dark start side showing the trigger and bonus in icons; gold flipped side showing the bonus only. |
| Trojan horse tokens | Large Circle Chit, 1 in | Same horse front on all three; one back shows two Inklings, two backs are blank. |
| Twist card | Poker | Maroon header with name, art window, rules box, dashed circle top right where the order number lands. |
| Subplot card | Poker, landscape | Dark header with name, art left, goal right. |
| Bookmark | Domino card, 1.75 x 3.5 in | Red ribbon with punched-hole top and V-notched tail. |
| Order numbers 1-6 | Large Circle Chit, 1 in | Big numeral, red ring, underline so 6 never reads as 9. |
| Inklings / Inklords | Medium / Large Circle Chit, 0.75 / 1 in | Figure in player colour inside a ring of the same colour. |
| Jekyll / Hyde coin | Mini Circle Tile, 1.25 in | Jekyll's face on one side, Hyde's on the other. |
| Player reference card | Poker | Side 1: your turn. Side 2: icon key. The only component with rules in words. |

## How pages read on a Book

- Pages are cream slots in one row along the bottom of the tile, on a dark band so they separate from any art.
- One arrow runs the full width above them, left to right. No words.
- Each slot has a numbered dot at its top left (1, 2, 3 …) and a small chevron pointing to the next slot.
- Top half of a slot: what the page gives. Bottom half: a dashed circle with a ghost Inkling, the footprint where the Inkling stands, so the reward is never covered.
- The strip is the same width whatever the page count; 4 pages just get wider slots. Frames exist for 4, 5 and 6 pages.

## The bookmark slot

- Top right of every Book: a dashed outline in the shape of the bookmark's tail, holding the bookmark icon and nothing else.
- The bookmark card is taller than the slot on purpose: its lower half sits on the tile and its top hangs off the edge, as a real bookmark sticks out of a book.
- A book with no bookmark shows the empty slot, which is the cue to take the book itself.

## The Bookshelf's 7 identical pages

- The effect is printed once, large, with no caption.
- One bracket drops from it to seven identical numbered sockets drawn as book spines standing on a shelf plank. Each has the same Inkling footprint as a Book page.
- Each corner band faces the player sitting at that edge and holds a dashed 2 in square with a ghost of a genre marker in it, and a backstory area marked only by the hourglass. The bands are neutral, so any genre can sit at any corner.

## Order numbers on twists

Every twist card has an empty dashed circle in its header, the size of the 1 in number chit. The chit drops onto it, covering nothing.

## Power

- Token: base power, large, on a paper plate at the bottom edge with the power icon beside it, so it reads across the table.
- Character card: power icon and number on one plate, subplot icon and limit on the plate below. No labels.
- Epics: token and card show base power; the power-up card in front of the player shows the bonus as "+2" and the power icon.

## Known gaps

- Print Shop has no way to add fonts or text styles through its API, so the mock-ups use only the styles already in the game.
- The Gothic Horror genre marker reads the sheet's `<combat/>` as `<conflict/>` and `<pageinklings/>` as `<pageinkling/>`; the sheet itself still has the old tags.
- The hex mat is crowded: three 2 in marker slots, three backstory areas, the centre panel and the Bookshelf's own backstory only just fit, and the centre panel touches two corner bands.
