# Lab notes

These are the working notes from the day Bandleader was built (2026-12-19), kept as written. They began as a
feasibility note inside another project (`ace-flash`, a tool for generating music with the ACE Music model), so
early sections discuss that project, and file paths such as `docs/strudel-test/` refer to where the experiment
first lived. The files are now at the top of this repository (`pieces/`, `packs/`, `server.py` and so on).

---

# Strudel as an arranger: feasibility notes

Status: a sketch for discussion, written 2026-12-19 and revised the same day with the iteration-one proposal.
Nothing here is built or tested. The section on existing work comes from web search summaries and one paper
abstract; none of those projects has been installed or read in full.

## The idea

A service that takes a short brief and returns a complete piece as Strudel code that plays by itself.

| Inputs | Outputs |
|---|---|
| genre | Strudel code for a whole piece, with sections, not one loop |
| overall tempo (bpm) | a link or page that plays it |
| theme or mood, in words | optionally a rendered audio file |
| length (optional) | a short report of what was checked |
| key (optional) | |
| sample set to draw on (optional) | |

Strudel is a pattern language for music that runs in the browser (a JavaScript port of TidalCycles). A pattern is
code, so a language model can write it. It is strong exactly where ACE Music is weak: it has explicit structure and
can run for any length. It is weak where ACE is strong: texture, production and the sound of a real band.

## Why consider it

Our tests so far say ACE makes one to two good minutes and cannot plan beyond that. Joining fresh takes ("chapters")
works, but the arrangement is a fixed plan written by hand. A pattern language is the natural place to write an
arrangement down.

Two ways to use it:

1. **Strudel alone.** The model writes drums, bass, chords and melody as patterns played by Strudel's built-in synths
   and sample packs. Clean and controllable; sounds like live-coded music, not like a produced track.
2. **Strudel arranging ACE material.** ACE takes are cut into bar-length loops on the beat grid (the chapters script
   already finds that grid). Strudel loads them as samples and decides what plays when. Clean synth lines can be
   layered on top. This keeps ACE's sound and adds the missing structure.

## Proposed approach, iteration one

This section is the user's proposal, restated. Where I filled a gap, it says so.

**Goal:** get the structures right. Rhythm, phrase lengths, section order and how parts enter and leave. Instrument
choice is the least important part for now, so iteration one uses Strudel alone with stock sounds. ACE loops come
later.

**Method:** no model training. A general coding model is given the genre's profile, a set of confirmed snippets and
worked examples in its prompt, and writes the piece. Switch Angel's published Strudel code was suggested as the
source of examples (see the licence note under "What already exists").

It rests on three artefacts.

### 1. Genre profiles

Music theory enters as data, one record per genre, not as something the model is trusted to recall. A profile says
what the genre normally does:

| Field | Example: hard rock (illustrative values, not checked) |
|---|---|
| tempo range | 110 to 140 bpm |
| metre | 4/4 |
| phrase length | 4 or 8 bars |
| drum feel | kick on 1 and 3, snare on 2 and 4, straight eighths on the hat, fills at phrase ends |
| harmony | riff on the root with power chords, minor or blues scale |
| typical form | intro 4, verse 16, chorus 8, verse 16, chorus 8, solo 16, chorus 16, end |
| rate of change | something changes every 4 to 8 bars; sharp entries, not fades |

This is the same record the chapters arranger needs for the earlier question of per-style patterns (deep house
changes slowly, industrial rock often), so one profile format should serve both. `prompts/index.tsv` already holds
tempo and key for 28 styles and is the natural seed.

### 2. A snippet library

Small pieces of Strudel code, each tied to one statement in a profile and confirmed to do what its label says.

- Example label: "backbeat, 4/4: snare on beats 2 and 4 of every bar".
- The snippet is run, its events are listed, and a rule checks them (every snare lands on beat 2 or 4; none
  elsewhere). A snippet that fails is not in the library.
- Snippets cover drum patterns, bass figures, chord progressions, fills, and the moves that build an arrangement:
  bringing a part in, dropping it out, a build, a break.

The model then composes mostly by choosing and combining confirmed snippets, which is a much smaller job than
writing Strudel from nothing.

### 3. An event sheet

Our own runner asks Strudel for every event a piece produces and writes them as a table (CSV or similar). This is
what the model reads in place of audio, and what the rules are checked against.

| bar | beat | length (beats) | section | layer | sound | note | gain | other controls | snippet | code position |
|---|---|---|---|---|---|---|---|---|---|---|
| 17 | 2 | 0.25 | verse 1 | drums | sd | | 0.9 | | backbeat-44 | line 12, col 8 |
| 17 | 2.5 | 0.5 | verse 1 | bass | sawtooth | e2 | 0.8 | lpf 400 | root-eighths | line 15, col 14 |

Piece-level facts (tempo, metre, key, length in bars) go in a header, not on every row.

Readings I took where the proposal was open:

- **"Time signature on each output"** is read as a musical position, bar and beat, on every row, with the metre
  stated once for the piece. Strudel counts in cycles, not bars, so the convention is one cycle equals one bar
  (`setcpm(bpm/4)` in 4/4), and the runner converts.
- **"Our own Strudel"** is read as our own small program that runs Strudel and dumps the events, not a rewrite of
  Strudel.
- **"Mapped back to the code"**: Strudel's reference describes each event as carrying its time span, its values
  (sound, note, gain, filter and so on) and a list of source positions that produced it. That is what the editor uses
  to highlight playing notes. If those positions turn out to be awkward to use outside the editor, the fallback is a
  label we attach to every layer and snippet, carried on each row. Not yet tried here.
- **Fades and other slow changes** are not events. A fade shows up as the gain value changing from row to row, so the
  sheet needs a per-bar summary to make it visible (my addition).

### Weak points

1. **Confirmed is not the same as good.** The checks prove a snippet does what its label says. They say nothing on
   whether the result is worth hearing. "Musically satisfying arrangements" has no test but a person listening, and
   in this project the measurements have already been overruled by the ear twice.
2. **Who writes the theory?** If a model writes the genre profiles from memory, they are assumptions with a tidy
   format. They need a person who knows the genre, or reference tracks, behind them. The hard rock row above is an
   example of exactly this: plausible, unchecked.
3. **Structure may be the easy half.** A piece can obey every rule in its profile and still be lifeless, because
   what separates genres is often feel: swing, timing pushed or pulled, dynamics, and sound. Putting instruments last
   is right for getting the form working, but early listens will sound like a demo keyboard, and that should not be
   mistaken for the structure being wrong.
4. **One artist as the example set.** Examples from one person pull every genre toward that person's style (trance
   and techno, in this case), and the experiments cited below already report models settling into habits. Other
   genres need examples from elsewhere.
5. **Switch Angel's code has no licence.** See below. Fine to learn from; not ours to copy into the repo or to
   redistribute inside a prompt library.
6. **The sheet is too big to read whole.** Three minutes of music is several thousand rows. The model should get a
   per-bar and per-section summary (which layers play, how dense, what changed) and ask for rows only where it needs
   them.
7. **Much of this has been tried.** StruSpec is the same idea of rules checked against event traces. Its abstract
   reports that 81% of 4,000 generated programs ran but only 16% met all their stated constraints, and that pointing
   the model at the exact failing events improved repairs. That supports the event sheet, and suggests reading the
   paper and looking for its code before building a runner.
8. **Licence of the runner.** A program that imports Strudel is bound by AGPL-3.0, so the runner cannot live in this
   Apache-2.0 repo as it stands. It needs its own repo or an explicit decision.
9. **Coverage.** The cycle-equals-bar convention and the bar and beat columns assume a steady metre. Rubato,
   orchestral and ambient pieces do not fit, the same limit the chapters work hit.

## What already exists

From search summaries only; each needs checking before we rely on it.

**MCP servers for Strudel** (several, all described as experimental or beta):

- williamzujkowski's server: TypeScript, AGPL-3.0, genre templates, optional AI help.
- phildougherty's bridge: MCP server to a browser extension to strudel.cc over a WebSocket. Its notes say the model
  can invent sound names that do not exist.
- bowmana's `strudel-ai` and similar: drive a headless browser with Playwright; one lists audio analysis tools.

**Models tuned for Strudel** (all small, trained mostly on machine-written examples):

- `Nanite-Labs/rhythmancer` on Ollama: Qwen2.5-Coder 3B, about 25,000 synthetic prompt and code pairs. The easiest
  to try locally.
- `amhinson/strudel-coder-0.5B-ONNX`: Qwen2.5-Coder 0.5B, about 2,000 examples, runs in the browser.
- `rish-0-0/SmolLM2-135M-Strudel-ONNX` and `hidude562/strudel-fim-5m`: very small models.

**Switch Angel's scripts** (`switchangel/strudel-scripts` on GitHub, checked 2026-12-19): a prebake file of custom
functions used in the live-coding videos, among them `trancegate`, `rlpf`, `rhpf`, `acidenv`, `fill` and
`blockArrange`. The last two are arrangement helpers, which is the part of interest here. The repo has no licence
file, so by default all rights are reserved: we can read it and learn from it, but should not commit it or ship it in
prompts without the author's permission. A third-party fork (`joemolomo/synthdreamer`) and a gist retyping one
video exist; neither changes the licence position.

**Research:**

- *Decomposer* (arXiv 2607.01849) turns MIDI into Strudel code. It reports that large general models write Strudel
  that looks plausible but does not match the intended music, and that only 688 non-trivial human-written Strudel
  programs could be found publicly. That scarcity is why every tuned model uses synthetic data.
- *StruSpec* (engrXiv preprint 7995, abstract only read) turns stated promises such as tempo, onset grid, pitch
  range and event count into checks run against the events of a Strudel subset, with exact timing and source
  positions. Of 4,000 generations, 81.03% ran and 15.98% met all hard constraints. Feedback that points at the
  failing events improved repair success by 10.83 and 14.83 points for the two models tested. The abstract mentions
  no listening study. Code availability not found.
- Informal experiments ("vibe-duet", "the Goldborg variations") have large models evolve a Strudel piece over many
  rounds and report that they settle into habitual patterns.

**Rendering to a file:** no official command was found. Community tools render in Node with `node-web-audio-api`
(one estimate: 30 to 60 seconds per minute of audio), and a separate terminal tool, Rustel, lists offline export.

**My read:** general models already write working Strudel, and the tuned models are small and trained on synthetic
data, so a large general model is probably the better writer. No one appears to have solved "does it sound good".

## The hearing problem

The model cannot hear what it wrote. Options, cheapest first:

| Method | What it catches | What it misses |
|---|---|---|
| Run the code and check it parses | syntax errors, unknown sounds | everything musical |
| Inspect the events (Strudel can list a pattern's notes and timings without making sound) | wrong tempo, empty bars, notes outside the key, sections that never change, missing parts | timbre, balance, whether it is any good |
| Render audio and measure it (the per-bar tables from the chapters work: level, bass share, brightness, kick present, phrase changes) | silence, clipping, a mix with no low end, no contrast between sections | taste |
| Show a spectrogram to a vision model | gross structure, density, frequency balance | fine detail; unproven |
| Give the audio to an audio-capable model | possibly style and mood | unproven; the audio.cpp engine lists some such models, untested here |
| A person listens | everything | does not scale |

Feeding raw waveforms to a text model is not useful: a waveform is hundreds of thousands of numbers per second with
no musical meaning the model can read. Measured features in a small table are the workable version of that idea.

The event check is the strongest cheap tool, because Strudel patterns are deterministic and can be queried exactly
(`pattern.queryArc(begin, end)` returns the events in a span, per Strudel's reference; not yet run here).
The brief can be turned into rules ("120 bpm, 4 sections, drums drop out in section 3, ends by bar 96") and checked
without rendering anything.

## Sketch of a service

MCP tools, so whichever model is driving acts as the composer:

| Tool | Does |
|---|---|
| `sounds` | lists the synths and samples that really exist, so the model cannot invent names |
| `check` | runs the code, returns errors or a summary of the events per section |
| `render` | writes an audio file for a given number of cycles |
| `measure` | returns the per-bar table for a rendered file |
| `publish` | returns a page or link that plays the piece |

Loop: brief, then a section plan, then code, then `check` until the rules pass, then `render` and `measure`, revise,
and finally a person listens.

"Plays by itself" can mean a strudel.cc link with the code embedded, or a small HTML page using Strudel's embeddable
player. A whole piece needs Strudel's arrangement functions, so that sections follow each other and the piece ends.

## How it would connect to ACE

- ACE supplies loops: takes generated with pinned tempo and key, corrected to the exact tempo, cut on bar lines.
- Sibling takes (one opening continued with several seeds) are the best source, since they share a sound and came out
  within 0.1% of each other in tempo in the boom bap test.
- Strudel loads the loops as a sample set and arranges them, optionally with synth parts on top.
- Stem separation (drums, bass, rest) would give finer parts. The engine includes separation models; untested.

## Risks and unknowns

- **Musical quality.** Models write valid code more easily than good music, and tend toward the same habits.
- **Key.** We pin a key for ACE but have never verified that takes are in it. Layering clean notes needs that check.
- **Loops cut from full mixes.** Reverb tails and held notes are chopped at the cut. Crossfades help; they do not cure.
- **Rendering.** No official offline renderer; the community ones are unverified, and browser playback is real time.
- **Licence.** Strudel is AGPL-3.0, and so is at least one of the MCP servers. This project is Apache-2.0, so Strudel
  should stay a separate program we call, not code we copy in. Sample packs have their own licences.
- **Per-style behaviour.** Styles need different arrangement rules: a house track changes slowly over long phrases,
  industrial rock wants frequent sharp changes, an orchestral piece has no steady beat grid at all.

## Suggested first experiments

Reordered for the iteration-one proposal. All use one genre, chosen because the user knows how it should sound.

1. **The cheap test of the whole idea.** Write one genre profile and five or six snippets by hand. Have a large
   general model write a three-minute piece twice: once from the brief alone, once with the profile and snippets.
   Paste both into strudel.cc and listen. If the second is not clearly better structured, the approach needs
   rethinking before anything is built.
2. **Event dump.** A throwaway script, kept outside this repo, that runs a pattern and writes the event sheet.
   Confirms the event fields, the source positions and the bar conversion.
3. **One confirmed snippet end to end:** label, code, rule, pass or fail.
4. Read the StruSpec paper in full and look for its code.
5. Try `rhythmancer` on the same brief, to see whether a small tuned model is competitive.
6. Later: an offline renderer, and ACE sibling takes cut into loops and arranged in Strudel.
7. Only then decide between building a service and adopting one of the existing MCP servers.

## Open questions

- Is the goal a finished audio file, or a live page someone can edit and play?
- Strudel alone, ACE loops arranged by Strudel, or both layered?
- Which model composes: the one driving the MCP session, or a local one?
- How much of "is it good" are we willing to leave to a person listening?
- Who writes and signs off the genre profiles?
- Where does the event runner live, given the AGPL licence?
- Is Switch Angel's code wanted for its arrangement helpers, as style examples, or both? The first could be
  reimplemented from the idea; the second needs permission.

## Sources

- Decomposer: https://arxiv.org/abs/2607.01849
- StruSpec: https://engrxiv.org/preprint/view/7995
- The Goldborg variations: https://www.lesswrong.com/posts/DWtMPR8797aEDYXei/the-goldborg-variations-algorave-attractor-states-of-llms
- vibe-duet write-up: https://ellenajt.github.io/blog/goldberg-variations.html
- williamzujkowski's Strudel MCP server: https://glama.ai/mcp/servers/@williamzujkowski/strudel-mcp-server
- phildougherty's Strudel MCP bridge: https://lobehub.com/mcp/phildougherty-strudel-mcp-bridge
- bowmana's strudel-ai: https://images.glama.ai/mcp/servers/bowmana/strudel-ai
- rhythmancer: https://ollama.com/Nanite-Labs/rhythmancer
- strudel-coder 0.5B: https://huggingface.co/amhinson/strudel-coder-0.5B-ONNX
- SmolLM2 135M Strudel: https://huggingface.co/rish-0-0/SmolLM2-135M-Strudel-ONNX
- strudel-fim-5m: https://huggingface.co/hidude562/strudel-fim-5m
- strudel-music skill (offline render): https://playbooks.com/skills/openclaw/skills/strudel-music
- Rustel: https://raw.githubusercontent.com/tzfm/rustel/main/README.md
- Switch Angel's scripts: https://github.com/switchangel/strudel-scripts
- synthdreamer: https://github.com/joemolomo/synthdreamer
- Retyped trance demo (gist): https://gist.github.com/cosimo/b0843897efb5f23b4594cb5082be1a85
- Strudel reference: https://strudel.cc/reference/
- Strudel FAQ: https://strudel.cc/learn/faq/

## First test, 2026-12-19

Files are in `docs/strudel-test/`. Run `npm install` there to use the runner (`dump.mjs`) and snippet check
(`check.mjs`); both import Strudel, which is AGPL-3.0, so this folder is local and experimental and not for commit
as it stands.

**What was done**

- Strudel's pattern packages (version 1.3.0) run in Node. `dump.mjs` evaluates a piece and writes one row per event:
  bar, beat, length, sound, note, gain, other controls, source line. The source line comes from Strudel's own event
  data, so the mapping back to code works without labels.
- Two genre profiles (deep house, industrial rock) written from model recall, and 17 snippets with a rule each. One
  snippet failed its rule on the first run (an off-beat bass that landed on the wrong beats) and was fixed.
- Four pieces written by separate model instances, one attempt each, no repair: `dh-A` and `ir-A` from the brief
  alone, `dh-B` and `ir-B` with the profile and snippets.

**What the events show** (structure only; nobody has listened yet)

| Piece | Ran as written | Kick-less bars | Bars with backbeat | Where the set of sounds changes |
|---|---|---|---|---|
| deep house, brief only | yes | 25 of 96 | 33 | 16 places, 8 on 8-bar lines |
| deep house, with pack | yes | 16 of 96 (bars 49 to 64) | 68 | 12 places, 10 on 8-bar lines |
| industrial rock, brief only | no (see below) | 13 of 72 | 43 | 12 places |
| industrial rock, with pack | yes | 7 of 72 | 53 | 20 places |

- The brief-only pieces already have a full arrangement: intro, build, breakdown, peak, ending. So the pack is not
  what makes a piece have form. What it changes is which form: the pack pieces follow the profile's section plan
  bar for bar, and the industrial rock one has the stops, fills and half-time breakdown the profile asks for.
- `ir-A` failed to parse: it spliced note strings together with JavaScript template strings, which Strudel reads as
  pattern text. `ir-A.js` is a copy with that one construct rewritten; `ir-A-original.js` is as written.
- The "changes" column counts changes in which sounds are present per two bars. It is crude and should not be read
  as a quality score.
- Passing the runner means the pattern evaluates. It does not prove every effect name works in the strudel.cc
  player.

The verdict needs a listen: paste each file into strudel.cc.

**Listening verdict (user, 2026-12-19)**

- `dh-A`: lots of bad keys, but rhythm, melody and pattern are in the right place.
- `dh-B`: similar, fewer bad keys, structure good.
- `ir-A`: a bit poppy for industrial, but interesting.
- `ir-B`: construction very good; an interesting grunge industrial, slow sound.
- Conclusion: a viable path. Next idea is an MCP server that steers a live session from spoken-style notes ("too
  poppy, make it more raw", "wrong key in the bass", "slow it down") and ends in a final Strudel file that can be
  rendered to audio. How ACE fits is open.

**Key check after the verdict.** The event sheet finds no notes outside A minor in `dh-A`, and 20 in `dh-B` (an F
sharp in the ninth chords, bars 68 to 80). So the "bad keys" heard in `dh-A` are not out-of-scale notes. The sheet
does show parts a semitone apart sounding together (B in the keys against C in the pad, E against F), which is the
likely cause but is not confirmed. A plain in-scale rule is therefore not enough; a clash check between parts is
needed.

**On this machine:** SuperCollider (`sclang`) is installed. No TidalCycles or Vortex install was found in the places
checked (pip, ghci on the path).

## Steering loop, first build (2026-12-19)

In `docs/strudel-test/`: `server.py` (local-only, port 8765), `player.html`, `steer.py`.

- The page plays a piece, shows time, bar and section, lets the listener jump, loop one section and mute sounds,
  and lists which notes each sound is playing with the code lines they come from.
- Each piece has a version history in `sessions/<piece>/`. A change is made by editing `work.js` and running
  `steer.py push "<the request>" --section <name>`. The page picks the new version up within a second and swaps it
  in without stopping; changed lines are marked. Undo steps back to the version a change was made from.
- A push is refused if the code does not evaluate or plays nothing, so the playing session cannot be broken.
- The page reports where the listener is, so `steer.py status` shows the bar, section, loop state and muted sounds.
- Checked end to end in headless Chromium: looping wraps inside the section, a pushed change arrives while playing,
  refusals work, undo and redo work from both the command line and the page.

Not built: an MCP wrapper around `steer.py`, a prompt box in the page, a rendered audio file, and any guard for
material shared between sections (changing a shared chord definition changes every section that uses it).
Strudel's web bundle 1.4.0 contains an offline renderer (seen in the code, not run).

## Prompt box, new tunes, selection, and local models (2026-12-19)

**Added to the page:** a prompt box (each request starts a headless `claude -p` run that edits the piece and pushes
a version), a New tune form (genre, tempo, key, length, theme; the composer writes a genre profile and section
plan as comments, then the piece), and a selector: click a sound or a note under "Sounding now" to aim a request
at it, or solo it.

**Which model drives it.** The worker is Claude Code run non-interactively, so any server that speaks the Anthropic
API can stand in. Start the server with `STEER_BASE_URL=http://localhost:1234 STEER_MODEL=<model id>` to use LM
Studio (Ollama: port 11434). The model must handle tool calls and needs a context of 32k tokens or more, because
Claude Code's own instructions and tool definitions are large; that context is what drives the memory use.

Tested here on an RTX 4070 Ti (12 GB), same request each time ("make the hats in this section quieter and
sparser", verse1 of `ir-A`), one run each:

| Model | Memory used | Time | Result |
|---|---|---|---|
| Claude (default cloud model) | none locally | 12 s | Correct, and changed verse1 only by copying the hats for it |
| Gemma 4 12B QAT, 32k context, LM Studio | 11.7 GB (the whole card) | 73 s | Valid change pushed, but it edited the shared hats (every section) and made them quieter, not sparser |
| Gemma 4 E4B (7.5B), 32k context | 7.8 GB | 417 s | Failed: wrote invalid Strudel, the push was refused, and it claimed success anyway |

A new tune with the cloud model took 110 s.

Candidates not tested here, from search summaries and general knowledge; sizes are approximate for 4-bit files
and exclude the context:

| Card | Candidates | Note |
|---|---|---|
| 12 GB | Gemma 4 12B (about 7 GB, tested above), Qwen2.5-Coder 14B (about 9 GB) | Little room left for context; nothing else can share the card, including the ACE engine |
| 16 GB | Devstral Small 2 24B (about 14 GB) | Tight with a 32k context |
| 24 GB | Qwen3-Coder 30B (about 19 GB), Devstral Small 2 with room for context, Inkling 2 Mini 26B (18 GB, already downloaded here) | The first size where the as-is harness should be comfortable |
| 48 GB and up | Larger coder models at higher precision | Not looked into |

Ollama's own documentation names `qwen3-coder` and `glm-4.7` for use with Claude Code; I have not checked their
sizes. The Strudel-tuned models found earlier (`rhythmancer` 3B and smaller) cannot use tools, so they cannot drive
the harness as it stands.

**A leaner mode would suit local models better.** Most of the cost above is Claude Code's overhead, not the music
task: the piece is about 200 lines. A plain mode, where the server sends the file and the request and gets a
rewritten file back, then checks and pushes it itself, would need only an 8k to 16k context and no tool calling.
That would open the door to smaller models, including the Strudel-tuned ones. Not built.

## Plain mode and a model picker (2026-12-19, later)

Built: the page has a model picker next to Send. "Claude (cloud)" uses the Claude Code worker as before. Any
"local:" entry (read from LM Studio's model list) uses plain mode: the server sends the rules, the file and the
request, the model replies with search-and-replace blocks (or a whole file for a new tune), and the server applies,
checks and pushes them itself. A reply that does not apply or does not run is sent back with the problem, up to
three attempts. The server loads the model in LM Studio with a 16k context.

Same test request as before ("make the hats in this section quieter and sparser", verse1 of `ir-A`), one run each,
RTX 4070 Ti 12 GB. Times include loading the model.

| Model | Mode | Memory | Time | Result |
|---|---|---|---|---|
| Claude (cloud) | agent | none | 12 s | Correct, verse1 only |
| Qwen 3.5 9B | plain | 9.1 GB | 28 s | Correct, verse1 only, first attempt |
| Gemma 4 12B QAT | plain | not measured | 290 s | Correct, verse1 only, second attempt |
| Gemma 4 12B QAT | agent (Claude Code) | 11.7 GB | 73 s | Ran, but changed every section and only half the request |
| Gemma 4 E4B | agent (Claude Code) | 7.8 GB | 417 s | Failed |

New tune by Qwen 3.5 9B in plain mode (`trip-hop-1`): 146 s, second attempt, runs, but only 26 lines and four
sections over 40 bars, against about 130 lines and six sections from the cloud model. Not listened to.

Qwen 2.5 Coder 14B was not tested: its download aborted twice (17% and 78%), probably because loading models for
the tests interrupted it. LM Studio can resume it.

One run per model is not a ranking. It does show that plain mode makes a 9B model usable for steering on a 12 GB
card, with about 3 GB to spare.

## Timeline grid experiment (2026-12-19, evening)

Direction from the user: no fixed palette and no agreed adjectives. The value is the model interpreting plain human
words and matching them to real sounds; the interface supplies shared points of reference, not a vocabulary to learn.

Built:

- **Timeline grid.** One row per part, one cell per bar, shaded by how much the part plays, with section boundaries
  and a playhead. Parts are derived from the code with no convention imposed: the named constant that chooses a
  sound is the part (`const rhodes = ... .s("triangle")` gives a part "rhodes"); sounds written straight into a
  section are grouped under the sound's name. Each row has mute and solo.
- **Marking.** Click or drag cells, click a part name for the whole part, double-click for the part's whole section.
  Several parts can be marked at once. The marks go with the request as part, bars, sections and code lines; the
  words decide how far the change reaches.
- **Strudel's standard sound sets** are loaded in the page (71 drum machines, piano, about 60 sampled instruments)
  and listed in `sounds.txt`, which the model reads. It is told to pick the closest match to what the person said.
- "Sounding now" is a fixed table, one permanent row per pitched part.

Checked in headless Chromium: marks by click, drag and double-click produce the right targets; solo mutes the other
rows; with the kick marked, "needs a different drum, more 80s, across the song" produced a version in 24 s that
moved every kick in `ir-B` to the LinnDrum (cloud model). Not listened to.

Local model note: Ouro 2.6B (user's run, plain mode) gave up after three attempts with no usable edit, 289 s.

## Export to audio (2026-12-19, evening)

The page has an Export audio button with a format choice (flac, mp3, ogg, wav). It renders the playing version of
the piece with Strudel's own offline renderer in a hidden frame, then the server encodes it with ffmpeg into
`docs/strudel-test/exports/<piece>-v<version>.<format>`, with the piece, version and request in the metadata.
It runs in a separate frame because the renderer closes the audio context it finds, which would stop the player.

Checked: a three-minute piece rendered in 23 s; the file is 48 kHz stereo and the player still plays afterwards.
The first export clipped badly (3.8% of samples at full scale), so every sound is now rendered at a third of its
level and the server raises the peak to 1 dB below full scale. After the fix: peak -0.9 dB, mean -17.9 dB, no
clipping. Mutes are ignored; the whole piece is exported. Not listened to.
