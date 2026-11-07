# Mightier than the Sword: guide for AI agents

Peter's local copy of the hotseat board game "Mightier than the Sword" (Chapters edition), designed by the repo
owner (github.com/mbancha). Peter plays it on his iPad over Tailscale. Owner: the "Mightier than the Sword (MS)" chat.

- Address: http://127.0.0.1:42200 on the Mac; https://mightier.tailc02ac4.ts.net (or https://jaunt.tailc02ac4.ts.net:42200) on the tailnet (never public).
- Every endpoint: `GET /api` (method, path, what it does, example body).
- Writes need `Content-Type: application/json`; a browser must send an allowed Origin. Add `X-Peter-UI: 1` only
  when acting for Peter's own click, so usage records stay honest.

## What the game is

A React page that runs entirely in the browser: the rules, the bot players and the game state live in the page,
and the game saves itself to the browser's localStorage under `mtts-chapters-1` after every move. There is no
server-side game, so an agent cannot play a move through the API. What the API can do:

- **Saves:** the page copies every changed save to the Mac about every 20 s (`GET /api/saves`, newest first;
  `GET /api/saves/<id>` returns the game's own save JSON in `data`). Files live in
  `~/Library/Application Support/Mightier than the Sword/saves/`, a ring of 30 per device and save key (changes
  within 2 minutes replace the newest; after 30 the oldest is overwritten, nothing is deleted). To give Peter a save, `POST /api/saves` with
  `{"device": "...", "key": "mtts-chapters-1", "data": "<save JSON as a string>"}`; it then shows under
  ⚙ → Saved games → Restore.
- **Update:** `POST /api/update` pulls the designer's latest `main`, merges it into Peter's branch `peter-app`
  (never forced; a clash stops with nothing changed), runs the game's tests and builds. The old build keeps
  running until the new one passes. When the designers changed the cards (`src/data/content.json`) the job says so
  in `note`: saves made before it carry the old content hash and the game refuses to continue them. Watch it with `GET /api/jobs/<id>`; stop with `POST /api/jobs/<id>/stop`.
  `GET /api/update/check?fresh=1` says how many upstream commits are waiting.
- **Who may call:** anything on the Mac itself. Over the tailnet the API answers only Peter's own devices:
  `tailscale serve` adds `Tailscale-User-Login` and it must be `peter@beard.blue` (tagged devices and other users
  get 403). `GET /api/whoami` shows what the server sees.
- **Shared kit:** pages load `/_kit/kit.js`, served live from ~/Projects/ranch-kit-stable/web (AW's; never copy it in).
  It runs the iPad keyboard gap (`--kb`) and the purple light; a promoted kit change lights the dot by itself.
- **Health:** `GET /api/health` → `footprint_mb` plus the purple light's answer (ranch-kit code light, top right of the page):
  `code_waiting` + `code_changes` (server code changed; it restarts itself between update jobs; solid dot, click lists the changes),
  `page_hash` + `page_log` (a newer page or game build; pulsing dot, click reloads). Before saving an uncommitted change into the
  running app, write its note with `CodeLight.note(file, "what it does")` (ranch-kit-stable/python/code_light.py); commit subjects are list items.
- **Requests:** `GET/POST /api/requests` (Peter's change requests to the MS chat; Inbox queue
  `~/Second Brain/.inbox/requests.jsonl`).
- **Settings:** `GET/PATCH /api/settings` → `hide_from_alttab` (the Mac window app in Alt-Tab).
- **Errors:** every error the wrapper shows stays up (stack top centre, at most 3 plus "+N more", repeats ×N) until closed
  with × or Escape. Tapping one sends `POST /api/errors/report {message, details}`, which files an `Error: …` Request to
  this chat (last click, endpoint/status, page, device, version, time, stack ≤ 2 KB); the same error within 10 min only
  adds a "seen again ×N" line. Unsent reports wait in localStorage `peter-error-queue`. Server 500s are logged in the same words.
- **iPad keyboard:** head.html sets `--kb` (height of the on-screen keyboard bar, ≥ 76 px while typing on touch screens);
  the gear, menu and toasts sit above it. Test by setting `--kb` on `<html>` by hand.

## Code

- Upstream game: `src/` (owner's code; `AGENTS.md` and `docs/` are the owner's notes). Peter's only change in
  `src/` is the autosave effect in `src/ChapterApp.tsx`, marked `peter-app`.
- Wrapper: `peter/server.py` (stdlib Python 3.13), `peter/web/` (⚙ menu: Update is its one green default button and Enter does it, PWA manifest, offline service worker,
  icons), `peter/macos/` (launch agent `blue.beard.mightier-than-the-sword`, window app). Notes: `peter/README.md`.
- Never push to the owner's GitHub repo unless Peter asks. `main` tracks upstream; work goes on `peter-app`.
