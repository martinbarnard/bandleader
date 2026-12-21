# Notes for coding agents

Bandleader is a small local tool: a Python standard-library server (`server.py`), one page (`player.html`), an
export worker page (`export.html`), a command-line tool (`steer.py`) and a Node script (`dump.mjs`). No build step.

- Keep it portable: standard-library Python, programs found with `shutil.which`, `pathlib` paths, no shell commands.
- Run: `python3 install.py`, then `python3 server.py`. Tests: `python3 -m unittest discover -s tests` and `node check.mjs`.
- Do not copy Strudel source into this repository; it stays an npm dependency. The project is AGPL-3.0-or-later.
- Do not commit `sessions/`, `exports/` or `node_modules/`.
- `up.py` (standard library, same file on every system) starts the engines with `compose.yaml` and then the server
  on the machine itself, so the signed-in `claude` is used and no login goes into a container. Bandleader itself
  has no container. `compose.yaml` builds the engines from their own repositories and repeats
  their compose settings; keep those in step with each engine's `docker-compose.yml`, and copy none of their files here.
- The server must stay bound to 127.0.0.1. It runs model-written JavaScript; see "Risks" in the README before
  widening anything.
- Piece code is only ever evaluated through `node --permission` (see `NODE` in `server.py`). Do not add a path that
  evaluates it any other way.
- Every version of a piece must pass `check_code` (it evaluates and plays something) before it is pushed. Keep
  that gate on any new way of changing a piece.
- A piece must keep its shape: `setcpm(bpm/4)` first, named constants, one final `arrange([bars, section], …)`.
  The page derives sections and parts from that shape.
- Strudel's web bundle (1.4.0) closes the audio context it creates during setup, so both pages pass their own
  `AudioContext` to `initStrudel`. The offline renderer also closes the context it finds, which is why export runs
  in its own frame.
- Browser behaviour cannot be tested from the unit tests. Check page changes in a real browser (headless Chromium
  works; pass `--mute-audio`).
- You cannot hear the music. Report what was measured and say plainly that it was not listened to.

## Lyrics

Lyrics are a `/* lyrics ... */` block inside the piece, checked by `lyrics.py` against the tune each heading names
(format and rules: the module's docstring). Keep the check a report, never a reason to refuse a push: an unrelated
edit to the music must not be blocked because a tune changed under its words. `lyrics.py` stays standard-library
only and never runs code; callers pass it the event rows from `dump.mjs`.

## Singing

Bandleader does not sing. `sing.py` (standard library) writes the song sheet (`song-sheet/1`) from the lyrics block
and the tune, sends it with a voice id to the singing engine named in `singer.json`, fetches the audio, and places it
in the piece as a `sung` block. The engine is another program; the documents exchanged with it are defined in its
repository (docs/contracts.md and JSON Schemas) and must not drift: change the contract there first, then here.
Who sings a line is written in the lyrics (`@name`, parsed in `lyrics.py`); which voices a part has is kept in the piece's `meta.json` as `cast`, not in the code. Each voice is one request to the engine for that voice's parts. `voicebox.py` makes a new voice through the voice maker's MCP tools and knows nothing else about it.
Nothing heavy belongs in this repository: no torch, no model, no engine command. Singing is optional: without
`singer.json` the server and page behave as before, the song sheet is still available, and the tests need no engine.
Sung audio is named by the engine's key for it, so a version's code always finds its audio and undo works. A sing job
runs in its own thread and never under `LOCK`. The `sung` block must stay above the final `arrange(`, because the
section list is read from the last one.
