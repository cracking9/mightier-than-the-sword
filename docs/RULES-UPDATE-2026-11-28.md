# Mightier than the Sword · rules update, 28 November 2026

Peter's rules changes of 28 Nov 2026. They override the older Chapters rules in [RULES.md](RULES.md) and [PLAYTEST_RULES.md](PLAYTEST_RULES.md) wherever they disagree (those files are generated from the old build and not yet rewritten). Card content is the sheet, snapshotted the same day in [sheet-snapshot/](sheet-snapshot/).

## Terms
- `<page/>` (in the sheet also `<pageinkling/>`): one of your inklings on a page space.
- `<backstory/>`: one of your inklings in a book's backstory, the area that used to be called the overflow. Sometimes it means the backstory area itself.
- "Overflow" is retired: read it as backstory wherever it still appears.

## 1. The Shelf (central book)
- Every game has a central book, **the Shelf**. It carries the Central Space actions (sheet, Books tab, "Central Space" row):
  1. backstory ≠ backstory (place 2 backstory on different books)
  2. twist + backstory
  3. a subplot of any genre
  4. twist + twist
- One book of each genre is always attached to the Shelf.

## 2. Winning a book
- When you win a book, take a **book token** and return that book to the bottom of its stack.

## 3. Movement
- Your one move: from any book to any other book, or to or from the Shelf.
- Characters no longer have their own movement values.

## 4. Epics characters
- Each Epics character (Achilles, Odysseus, Epeius) starts with its 3 special power cards face down in front of its owner.
- Flip 1 each time that player completes an Epics subplot. (Sheet: Achilles cards, Odysseus cards, Trojan Horse cards.)

## 5. Plotlines track
- Completing a subplot moves you 1 space along a branching **Plotlines** path (like the between-systems map in FTL): a binary choice each time, always moving right.
- Rewards on the path can include:
  - twist cards
  - **buff meeples**: +1 in conflict by default; some powers and bookmarks buff them further
  - bookmarks
  - book tokens: at most 2 per track, and the paths re-connect at these points so they can't be skipped
- Not yet designed: the track layout itself, and which rewards sit where.

## 6. Twist cards replace ink
- What the sheet called "ink" is now **twist cards**. Page spaces in the sheet's Books tab were updated to match on 28 Nov.
- Twist cards come from a face-up market of 3, refilled at once.
- Face-down twist cards (drawn blind from the deck) are a rare reward only, the Plotlines track included.

## 7. Hand size
- No maximum and no minimum hand size.
- Each player starts with 1 twist card and 1 subplot of their genre.

## 8. Decks
- All twist cards are shuffled into one deck.
- Subplots are shuffled into one deck per genre.
- A subplot gained from a page space is of that book's genre unless the space says "any". In the sheet, "[1 cards]" spaces now read as "[1 <genre> subplot]".

## Sheet changes made with this update
- Books tab, page spaces: "[N ink]" became "[N twist card(s)]"; "[N cards]" and Journey's "[N subplot(s)]" became "[N <book's genre> subplot(s)]". "[N overflow inklings]" became "[N backstory]". Special ◇ and place book are unchanged.

## Still to line up (not changed yet)
- Twists tab still has an "ink cost" column, and two unnamed rows below its main list (one marked future idea) still say ink: "if you have 0 ink after paying for this" and "Gain X ink". No Characters or Bookmarks text mentions ink.
- scripts/sync-sheet.py expects columns the sheet no longer has (ability type, ability cost), so it can't rebuild the app data until it's updated.
- The digital build and simulator still play the old rules.
