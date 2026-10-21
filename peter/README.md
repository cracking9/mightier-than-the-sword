# Peter's wrapper (branch `peter-app`)

Serves the game on port 42200 for Peter's iPad over Tailscale (tailnet only, never Funnel), as a home-screen app.
Upstream code stays as it is apart from one autosave effect in `src/ChapterApp.tsx`; everything else lives here,
so Update can merge the designer's `main` cleanly.

| Piece | Where |
|---|---|
| Server (stdlib Python 3.13, 127.0.0.1:42200) | `peter/server.py` |
| Launch agent `blue.beard.mightier-than-the-sword` + tailnet serve | `peter/macos/install-server.sh` |
| Window app (Dock) | `peter/macos/install-app.sh` → `~/Applications/Mightier than the Sword.app` |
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
- **Offline:** the service worker keeps the last version, so the iPad plays on while the Mac sleeps; backups
  catch up when the Mac is back.
