# Peter's wrapper (branch `peter-app`)

Serves the game on port 42200 for Peter's iPad over Tailscale (tailnet only, never Funnel), as a home-screen app.
Upstream code is changed only where the 21 Oct 2026 code review asked: `src/ChapterApp.tsx` (autosave, Undo,
save check, random seed), `src/game/chapterSave.ts` (new), `playerView` in `src/game/chapters.ts`, the dev port
in `vite.config.ts`, and the old tests moved to `tests/legacy/`. Everything else lives here, so Update can merge
the designers' `main` cleanly.

| Piece | Where |
|---|---|
| Server (stdlib Python 3.13, 127.0.0.1:42200) | `peter/server.py` |
| Launch agent `blue.beard.mightier-than-the-sword` + tailnet serve | `peter/macos/install-server.sh` |
| Window app (Dock) | `peter/macos/install-app.sh` → `/Applications/Mightier than the Sword.app` |
| ⚙ menu, backups, purple light, PWA, offline cache | `peter/web/` (injected into the built page at serve time) |
| Builds | `.peter-build/a` and `b` (git-excluded); `build.json` in the state folder says which is live |
| State | `~/Library/Application Support/Mightier than the Sword/` (saves/, usage.json, build.json, jobs.log) |
| Log | `~/Library/Logs/mightier-than-the-sword/server.log` |
| Guide for AI agents | `docs/FOR-AI.md`, served at `/for-ai` |

## House plumbing skipped or changed, and why

- **Inbox tray:** skipped. A hotseat game has nothing to ask Peter; Requests sit in the ⚙ menu instead.
- **Playing through the API:** not possible. The game runs entirely in the page, so the API covers saves,
  Update, settings, Requests and health. Every ⚙ action has its endpoint (`GET /api`).
- **Save export/import:** the page backs up every changed save to the Mac by itself, and ⚙ → Saved games
  restores any copy or opens a save file. The game's own "Download/Load private save" buttons still work too.
- **Offline:** on install, `sw.js` stores every file of the version (list from `offline_files()` in server.py,
  injected as `__PRECACHE__`), so after one visit the iPad plays with no network at all; online it is network first,
  falling back to the stored copy after 3 s. The ⚙ menu says "Ready to play offline on this device". Saves stay in the
  iPad's storage; backups catch up when the Mac is back. Test: headless Chrome via Playwright with `context.setOffline(true)`.
- **Who may call:** over the tailnet only Peter's login (`Tailscale-User-Login`, set by `tailscale serve`) may
  read `/api*` or write; `GET /api/whoami` says who the server sees. Calls from the Mac itself are always allowed.
- **Backups:** a ring of 30 slots per device and save key; a change within 2 minutes overwrites the newest slot.
  Nothing is ever deleted (old files stay; removals go through UT).
- **Saves and Undo:** a save carries a hash of the card list. A save whose hash differs ("the designers changed
  the cards") or that fails the shape/card/rules check is refused with a message instead of crashing the game.
  Undo goes back up to 10 steps, only within the current human player's turn, and never past a move that drew a
  card, rolled, or revealed anything (a bot move clears it). A failed browser save shows an error.
- **New story:** the seed starts random; Begin story asks before replacing a saved game.
- **Dev and smoke tests:** port 42201 (`npm run dev`, `preview`, the smoke scripts). Server tests:
  `python3.13 -I -m unittest discover -s peter/tests`. The pre-chapters tests live in `tests/legacy/`.
