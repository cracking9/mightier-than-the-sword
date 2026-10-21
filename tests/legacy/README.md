# Legacy engine tests

These cover the earlier engine (`src/game/engine.ts`, `session.ts`, `views.ts`, `bot.ts`), not the Chapters
edition the app plays (`src/game/chapters.ts`, `chapterFlow.ts`, `chapterBot.ts`, `chapterSave.ts`), whose tests
are in `tests/` directly. They still run with `npx vitest run`. Moved here on `peter-app` after the
21 Oct 2026 code review.

Not covered by unit tests: the "Pass to <player>" hand-off screens (React UI); the smoke scripts in `scripts/`
drive the built page on port 42201.
