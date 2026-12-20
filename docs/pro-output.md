# Sketch: getting from a Bandleader piece to pro-quality output

Status: a sketch, nothing built. Written 2026-12-20.

## The problem

A piece is Strudel code, and Strudel makes sound with the browser's Web Audio. Neither Strudel nor Tidal can load
VST3 plugins. The Export button gives one stereo file of Strudel's own synths and samples, which is good for
sketches but leaves no room to mix, master or swap in better instruments.

The aim is a hand-off to a DAW: a folder you can drag into Reaper, Bitwig, Ableton or Ardour and finish there.

## Route 1: stems (audio per part)

Export one audio file per row of the timeline grid instead of one mix.

- The page already knows the parts (the grid rows) and can already play a piece with parts muted; that is how
  mute and solo work. A stem is an export with every other part muted.
- `export.html` renders one version offline. For stems it would loop over the parts and render each alone, all
  from bar 1 and all the same length, so they line up when dropped onto tracks.
- Lossless only (FLAC or WAV). No per-stem normalising: every stem keeps the same fixed render level so the
  balance between parts survives. Shared reverb and delay are rendered into each stem that uses them.
- Output: `exports/<piece>-v<n>-stems/<part>.flac` plus the full mix.

Cost: render time is roughly parts x the current time (a three-minute piece with 20 parts is about 20 minutes in
Chromium). It can be cut by grouping parts (drums, bass, chords, lead) or rendering only the marked rows.

Open question: sidechain-style effects and anything that depends on another part will not survive being
rendered alone.

## Route 2: MIDI file (notes per part)

Write a standard MIDI file with one track per part, to put VST3 instruments on in the DAW.

- `dump.mjs` already lists every event of a piece in Node: bar, beat, length, sound, note, gain and the source
  line. That is all a MIDI file needs. No browser is involved, so it is fast and exact.
- Tracks are grouped the same way as the grid rows, and named after the constant in the code (`BASS`, `HOOK`).
- Tempo comes from `setcpm(bpm/4)`; section names from `arrange(...)` become markers.
- Pitched parts: note names or numbers to MIDI notes, gain to velocity.
- Drum parts: map `bd`, `sd`, `hh`, `oh`, `cp`, `rd`, `cr` and so on to General MIDI drum notes on one drum
  track, with the bank name (`RolandTR909`) in the track name.
- Output: `exports/<piece>-v<n>.mid`.

What does not carry across: filter sweeps, distortion, delay and reverb settings, and sample loops such as
`s("breaks").loopAt(2).chop(16)`. Those parts are better taken as stems. Simple continuous controls (filter
cutoff, gain ramps) could later be written as MIDI controller data.

## Route 3: live MIDI or OSC out (not planned)

Strudel can send notes live to a DAW (`.midi()`) or to SuperCollider (`.osc()`), where the VSTPlugin extension
hosts VST3. It is real-time only, cannot be exported from the page, needs a bridge for OSC, and Web MIDI is
patchy in Firefox. Worth revisiting only for playing live.

## Suggested shape

One "Export for DAW" action that writes a folder:

```
exports/<piece>-v<n>-daw/
  mix.flac          the normal export
  stems/<part>.flac one per part, aligned, same level
  <piece>.mid       one track per part, tempo and section markers
  README.txt        tempo, key if known, part list, which parts are audio-only
```

Build order: MIDI first (small, server-side, testable without a browser), then stems.

## Checks to run when built

- MIDI: note count per track equals the event count per part from `dump.mjs`; tempo and length match; the file
  opens in a DAW.
- Stems: all the same length; summed, they match the full mix closely (not exactly, because of shared effects).
- Both browsers: the offline render behaves differently in Firefox and Chromium (see the export hang, December
  2026), so stems must be tried in each.
