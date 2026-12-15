# Writing a "Game ideas" edition

Editions are fixed snapshots of game ideas for Rahul, who wants to pick a Roblox game to make.
They must not change after publishing. A new edition is written only when the market shifts enough.

## When to write one (checked daily)

Read `shift.json` on the `data` branch (written by the collector every ~10 minutes):

| `level`  | Write a new edition when…                                      |
|----------|-----------------------------------------------------------------|
| `large`  | the current edition is at least 2 days old                       |
| `decent` | the current edition is at least 7 days old                       |
| `small`  | never: do nothing                                               |

Also do nothing if the newest edition in `ideas/index.json` is from today.

## How to write it

1. Get the data: `git clone --depth 1 --branch data https://github.com/RahulDesai1178/Blockwatch.git /tmp/bwdata`
2. Market summary: `python3 collector/ideas_tools.py stats /tmp/bwdata/latest.json`
3. Read the previous edition (`ideas/index.json` → newest file) and `shift.json` reasons, so you know what changed.
4. Write `ideas/YYYY-MM-DD.json` (today's date, America/Toronto) with the **same structure as the previous edition**:
   - `edition`, `title` ("Ideas · Mon D, YYYY"), `dataAsOf` (ISO time of latest.json), `headline` (1–2 sentences), `method`, `changes` (NEW: 2–4 short bullets on what changed since the previous edition and which ideas were added, kept or dropped), `ideas` (5–7), `avoid` (2–4), `baseline`.
   - Each idea: `id`, `rank`, `title`, `workingName` (original; never use real games' names, brands or copyrighted characters), `cats` (BLOCKWATCH category keys), `hook` (comma-separated words for the Idea checker), `pitch`, `loop` (4 steps), `confidence` (High/Medium), `build` ("Easy · 1–2 weeks" etc.), `target`, `evidence` (3–4 bullets with real numbers from the data), `risks` (2), `tips` (2–3), `competitors`.
   - `competitors`: `python3 collector/ideas_tools.py comp /tmp/bwdata/latest.json ID ID ...` (frozen snapshot of those games).
   - `baseline`: `python3 collector/ideas_tools.py baseline /tmp/bwdata/latest.json` (the collector measures future shifts against this, so it is required).
   - Ideas that still hold can carry over (update their numbers). Drop ones whose evidence collapsed and say so in `changes`.
5. Add the edition to the **top** of `ideas/index.json` → `editions` (`edition`, `title`, `file`). Never edit or delete older editions.
6. Validate: `python3 -c "import json;json.load(open('ideas/YYYY-MM-DD.json'));json.load(open('ideas/index.json'))"`.
7. Commit on `main` with a message like `Ideas edition YYYY-MM-DD` and push.

## Style
Plain, short sentences a teenager can follow. Every claim backed by a number from the data. No hype. Players are "players", not "CCU".
