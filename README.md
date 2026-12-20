# Bandleader

Steer a piece of music by talking to it.

Bandleader plays a piece written in [Strudel](https://strudel.cc) (a pattern language for music), shows it as a
timeline of parts and sections, and lets you change it in plain words while it plays: mark the kick in the intro and
type "needs a different drum, more 80s, across the song". A language model rewrites the code, the new version swaps
in without stopping, and every request is one step you can undo.

**Status: an experiment.** It was built in a day to find out whether this way of working is any good. It runs on one
machine for one person. Expect rough edges.
<img src="docs/images/main-page.png" alt="Main page" style="width:50%; height:auto;">

## What it does

- **Timeline.** One row per part (kick, bass, keys…), one cell per bar, with section names across the top and a
  playhead. Part names come from the code itself, so no naming scheme has to be followed.
- **Point, then say.** Click or drag cells, click a part name for the whole part, or double-click for a part's whole
  section. Your words decide how far the change reaches ("here", "in the intro", "across the song").
- **Plain language.** You do not need Strudel's names or the sound engine's names. The model is given the list of
  available sounds and is told to work out what you mean and pick the closest match.
- **Live rewrite.** The changed lines are marked in the code view and the music keeps playing.
- **Versions.** Each request makes one version, labelled with the request and the section. Undo, redo, or click any
  version to hear it.
- **Loop a section, mute or solo a part, jump anywhere.** Space bar plays and pauses.
- **New tune.** Give a genre and a mood; the model writes a whole piece in named sections. Tempo and key are
  optional: leave them empty and the model picks, and you steer from there.
  The form can load a saved style prompt from `prompts/` (28 are included) and save the current one back there.
- **Lyrics.** Ask for words and the model writes them into the piece, fitted to a tune bar by bar. The server
  counts syllables against notes, and the page shows the lyrics and lights the line being sung.
- **Export.** Renders the playing version offline and saves flac, mp3, ogg or wav. Use Chrome or Chromium for
  exports where you can (see [Export and Firefox](#export-and-firefox)).
- **Sample packs.** Point it at a repository of samples and it installs them: type `github:user/repo` into the
  Sample packs box, or just name the pack in a request ("add some breaks from github:user/repo").

## Requirements

- Python 3.10 or later (standard library only)
- Node.js 25 or later (pieces are checked under Node's permission mode, which needs a recent version)
- ffmpeg, for export
- A model to make the changes, one or both of:
  - the [Claude Code](https://claude.com/claude-code) command (`claude`), signed in
  - [LM Studio](https://lmstudio.ai) with its local server running and a model downloaded
- A browser with Web Audio. Chrome or Chromium is the better choice; Firefox plays fine but exports slowly
- An internet connection the first time each sound is used: drum machines and instruments are fetched from their
  public repositories when played

## Quick start

```bash
python3 install.py          # on Windows: python install.py
python3 server.py --open
```

`install.py` uses only Python's standard library. It checks Python, Node, ffmpeg and the model drivers, runs
`npm install`, confirms an example piece evaluates, and for anything missing prints the command to install it on
your system (apt, Homebrew or winget). `--open` opens the page in your browser; otherwise open
<http://127.0.0.1:8765/player.html>. Pick a piece and press Play.

The code looks its programs up on the PATH and uses no shell commands, so it is meant to run the same on Linux,
macOS and Windows. **It has only been run on Linux.**

Set `BANDLEADER_PORT` to use another port.

## Choosing the model

The dropdown next to Send lists the available drivers.

| Driver         | How it works                                                                                                                                                                                    | Notes                                                                            |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Claude (cloud) | Runs `claude -p` in the project folder, allowed to read files in this folder, edit the one piece being worked on and run `steer.py`. Everything else, including other shell commands, is refused | Fastest and most reliable in testing. Uses your Claude account for every request |
| local: _model_ | "Plain mode": sends the rules, the file and the request to LM Studio; the model replies with search-and-replace blocks, which the server applies, checks and pushes, retrying up to three times | No tool use needed, 16k context                                                  |
| DeepSeek _model_ (cloud) | The same plain mode as the local models, sent to DeepSeek's API | Needs `DEEPSEEK_API_KEY`. No tool use; fast |
| DeepSeek _model_ (cloud, with tools) | The same locked-down `claude -p` worker as Claude, pointed at DeepSeek's Anthropic-style address | Needs `DEEPSEEK_API_KEY` and Claude Code installed |

One run each of the same request, on an RTX 4070 Ti (12 GB). This is a first look, not a benchmark:

| Model       | Driver | Time  | Result                             |
| ----------- | ------ | ----- | ---------------------------------- |
| Claude      | cloud  | 12 s  | Correct, in the right section only |
| Qwen 3.5 9B | plain  | 28 s  | Correct, in the right section only |
| Gemma 4 12B | plain  | 290 s | Correct on the second attempt      |
| Ouro 2.6B   | plain  | 289 s | No usable edit                     |

Composing a whole new piece is much weaker on the small local models than steering is.

Environment variables:

| Variable          | Meaning                                                                   |
| ----------------- | ------------------------------------------------------------------------- |
| `STEER_MODEL`     | Model name passed to `claude` (default: your Claude Code default)         |
| `STEER_BASE_URL`  | Point the `claude` worker at another server that speaks the Anthropic API |
| `STEER_LOCAL_URL` | The LM Studio server (default `http://localhost:1234`)                    |
| `GITHUB_TOKEN` | Optional; lets pack search look inside sample indexes |
| `STEER_TOKEN`     | Token sent to `STEER_BASE_URL`, if that server wants one                  |
| `DEEPSEEK_API_KEY` | Optional; adds the DeepSeek drivers. The models offered are whatever DeepSeek lists for the key |
| `DEEPSEEK_URL` | DeepSeek's address (default `https://api.deepseek.com`) |

The DeepSeek drivers appear only when `DEEPSEEK_API_KEY` is set in the environment the server starts in. They send the piece's code, your request and the list of installed sounds to DeepSeek's servers; the "with tools" driver is a Claude Code run, so it also sends whatever Claude Code normally includes (its own instructions and your user-level Claude settings and memory files) and any project file it reads, and each request is charged to that key. One steering request on `deepseek-flash` took 3 s in plain mode and 12 s with tools; both made the right change.

Choosing a local model unloads whatever LM Studio has loaded (`lms unload --all`) and loads the chosen model with
a 16k context on the GPU.

## How it works

```
player.html  ── every second: where the listener is, what is marked ──▶  server.py
     ▲                                                                       │
     │  new version (code)                              request + context    ▼
     └──────────────────────────────  push  ◀── model edits sessions/<piece>/work.js
```

- `server.py` serves the page, keeps `sessions/<piece>/` (numbered versions, `work.js`, `meta.json`), and hands
  requests to the model.
- `steer.py` is the command-line side: `status`, `sheet <from>-<to>` (the events in those bars), `push`, `undo`,
  `redo`, `goto`. It is what the Claude worker uses, and you can use it by hand.
- `dump.mjs` evaluates a piece with Strudel in Node and lists its events: bar, beat, length, sound, note, gain and
  the code line each one comes from. This is how a model that cannot hear checks its work, and it is the gate on
  every push, enforced by the server: code that does not evaluate, or plays nothing, is refused, so the playing session cannot be broken.
- `export.html` renders in a hidden frame with Strudel's offline renderer; the server encodes the result with
  ffmpeg into `exports/`.

- `sounds.txt` lists what the player can play (regenerate with `python3 tools/make_sounds.py`).
- `packs/` holds two genre profiles with snippets that were each checked against a rule over their events
  (`node check.mjs`). The composer reads one as an example of form.
- `prompts/` holds style prompts for new tunes: one `.txt` per style and `index.tsv` (file, bpm, key, characters).
  The folder is tracked, so prompts you save are yours to commit.
- `pieces/` holds four example pieces from the first test (deep house and industrial rock; "A" was written from a
  brief alone, "B" with the genre pack).

### Export and Firefox

Firefox cannot pause an offline audio render, so Strudel has to queue every sound of the piece before rendering
starts, and the render then takes far longer than the piece itself. To get an export out at all, Bandleader renders
eight bars at a time in Firefox (each with four extra bars so reverb and delay tails ring out) and adds the slices
together. All effects are kept. A three-minute piece took about two minutes this way, against one minute in
Chromium, and the two results matched to within half a decibel with no jumps at the joins.

The stitched render is not guaranteed to be identical: an effect that reacts to the overall level across a join
(a compressor, for example) can differ slightly there. Chrome or Chromium renders the piece in one pass and is the
better choice for exports.

### Lyrics

Lyrics live inside the piece, in one block comment above `arrange(...)`, so they are versioned and undone with it:

```
/* lyrics
[verse1: verseMel]
Sher-ry on the side-board | tur-key in the tin
[chorus1, chorus2: hookMel]
Crack-ers at half past | three, oh
*/
```

A heading names the sections the words are sung in and the constant holding the tune they follow. `|` separates
bars. In a bar every note takes one syllable: hyphens join the syllables of a word, and `_` holds a syllable over
one more note. Words that cover fewer bars than a section, and divide it evenly, repeat.

Ask in the prompt box ("write lyrics for the verses and choruses, about ..."). The model is shown, for every sung
bar, how many notes there are and where the beats fall; `python3 steer.py vocal` prints the same table. `lyrics.py`
then checks the result and lists each bar where syllables and notes differ. A misfit is reported, not refused: the
version is still pushed, with the problem bars shown in red under the lyrics, so you can ask for a fix to the
words or to the tune.

The count is of written units, not of real syllables: an unsplit "turkey" counts as one. Words that look
unsplit are pointed out in amber as a guess, which misses some and is not treated as a problem.

Nothing sings the lyrics yet. Turning them into a sung voice is being tried separately.

### Sample packs

A pack is a GitHub repository (`github:user/repo`, optionally `/branch`), a github.com address, or the https address
of a Strudel sample map (`.json`). Installing one records its sounds in `samplepacks/index.json`; the page and the
exporter load every installed pack, and the models are told the sound names (and file names, for small packs).
Three ways in: the Sample packs box in the page, naming a pack in a request, or `python3 steer.py pack <pack>`.

**Search GitHub** (the button beside the box, or `python3 steer.py packsearch <words>`) looks for packs by a word or
two and lists only repositories that carry a Strudel index. Without a token GitHub only searches repository names
and descriptions, so common words ("breaks", "choir") find packs and specific ones ("oboe") often find nothing.
With `GITHUB_TOKEN` set it also searches inside the indexes for a sound name; that path is written but untested.
The Claude worker may run the search itself when no available sound fits a request.

When a model asks to install a pack, the page shows the pack's name with Approve and Decline, and nothing is
installed until you approve. Packs you add yourself, or name in your own request, install straight away.

This approval covers what a model does through its commands. It is not a hard barrier against hostile piece code:
a piece is JavaScript that runs in the player page, and code in the page can do whatever the page can, including
answering an approval. Closing that would mean running pieces in an isolated frame, which is not done yet.

If a repository has no `strudel.json` index, or its index points at files that are not there, an index is built
from the repository's audio files: one sound per folder, with top-level files under the repository's name.

The samples themselves are not downloaded; the browser fetches them from the repository when they play. Pieces do
not contain `samples(...)` calls, so a piece that uses a pack will need that line added before it runs elsewhere.

Conventions a piece must follow: `setcpm(bpm/4)` first, so one cycle is one 4/4 bar; named constants; one final
`arrange([bars, section], …)` call.

## Risks, stated plainly

- **Model-written code is run.** Strudel pieces are JavaScript. Every candidate version is evaluated in Node by
  `dump.mjs`, and then in your browser. The Node step runs under Node's permission mode: it can read the piece and
  Strudel's own files and nothing else, sees none of your environment variables, and cannot write files, start
  programs or use the network. The browser step is ordinary page
  JavaScript with access to this server. Only use models and prompts you trust.
- **Sample packs are other people's files.** Their indexes are fetched by the server (public https addresses only)
  and their sound names are shown to the model, so a hostile pack could try to steer the model through its names.
  Names are limited to plain name characters; install packs you have looked at.
- **No authentication.** The server listens on 127.0.0.1 only and refuses requests that come from other web pages
  (it checks the Host and Origin headers), but any program on the machine can push code to the page or start a
  model run.
- **The Claude driver spends your account.** Each request in the page starts a `claude -p` run.
- **The model cannot hear.** It works from the code and the event list. Whether a change sounds right is for you
  to judge; Undo is the safety net.
- **Steady 4/4 only.** Pieces without a regular bar (rubato, ambient, orchestral) do not fit the timeline.

## Tests

```bash
python3 -m unittest discover -s tests   # needs npm install
node check.mjs                          # the genre-pack snippets against their rules
```

The browser side was checked by hand-written headless Chromium runs during development; those scripts are not in
the repository.

## Licence and credits

Bandleader is licensed under the GNU Affero General Public License, version 3 or later (see `LICENSE`). It depends
on Strudel, which is AGPL-3.0, and that licence asks projects built on it to be shared the same way.

- [Strudel](https://codeberg.org/uzu/strudel) by the Strudel and TidalCycles contributors does all the music: the
  pattern engine, the synths, the sampler and the offline renderer. It is installed from npm, not copied here.
- Sounds are fetched at run time from their own repositories and are not redistributed here: the
  [uzu drum kit](https://github.com/tidalcycles/uzu-drumkit), [tidal-drum-machines](https://github.com/ritchse/tidal-drum-machines),
  [VCSL](https://github.com/sgossner/VCSL) and the piano and mridangam sets indexed by
  [dough-samples](https://github.com/felixroos/dough-samples). Each has its own licence.

## How this was made

The code, the example pieces and this README were written by Claude (Anthropic's model, in Claude Code), directed
and listened to by Martin Barnard. `docs/lab-notes.md` is the running notebook from the day it was built, including
what was tried, what failed and what was only measured and never heard.
