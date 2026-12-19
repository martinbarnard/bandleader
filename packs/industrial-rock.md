# Genre profile: industrial rock

- Tempo 90 to 130 bpm (this piece: 96). Metre 4/4. Key: E minor, leaning on the flat second (F) and flat fifth (Bb).
- Phrases are 4 bars; sections are 4 or 8 bars. Something changes every 4 bars.
- Drums: programmed and rigid. Hard snare on 2 and 4. Kick on 1 plus syncopated extra hits. 16th hats with no swing.
  A snare fill ends every fourth bar.
- Bass: distorted, hammering the root in straight 8ths, locked to the riff.
- Riff: one or two bars, mostly the root, with the flat second or flat fifth as the accent. Repeated, not developed.
- Rate of change: fast and sharp. Sections cut, they do not fade. Contrast comes from adding or removing whole
  layers at once: a sparse verse (drums and bass), then a full chorus (riff, louder, busier drums).
- Silence is a tool: a one-beat or one-bar stop before a chorus makes the entry hit harder.
- A half-time breakdown (snare on 3 only) with most layers removed, then a build back into the last chorus.
- Typical form for about 72 bars:
  intro 4 (riff alone or hats alone) · verse 8 · pre-chorus 4 (ends on a stop) · chorus 8 · verse 8 ·
  pre-chorus 4 (stop) · chorus 8 · breakdown 8 (half-time) · build 4 · final chorus 12 · end 4 (cut to one hit).

# Confirmed snippets

Each has been run and its events checked against its label.

**ir-backbeat** — Hard snare on beats 2 and 4; kick on 1 and the "and" of 2 and on 3
```js
s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd")
```

**ir-hats** — Mechanical 16th hats, no swing, accent on each beat
```js
s("hh*16").gain("1 0.5 0.7 0.5")
```

**ir-bass** — Distorted bass hammering the root in straight 8ths
```js
note("e1*8").s("sawtooth").lpf(600).distort(3).gain(0.5)
```

**ir-riff** — Two-bar riff on the root with the flat second (F) and flat fifth (Bb): the dark intervals of the style
```js
note("<[e2 e2 ~ e2 f2 ~ e2 ~] [e2 e2 ~ e2 bb2 ~ g2 ~]>").s("square").lpf(1500).distort(2).gain(0.4)
```

**ir-fill** — Snare fill in the last beat of every fourth bar
```js
s("<[~ sd ~ sd]!3 [~ sd ~ sd*4]>")
```

**ir-stop** — Hard stop: everything silent for the last beat of the bar before a new section
```js
stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth")).mask("<1!3 [1 1 1 0]>")
```

**ir-half** — Half-time breakdown: snare only on beat 3, kick only on 1
```js
s("bd ~ ~ ~, ~ ~ sd ~")
```

**ir-contrast** — Sharp section change with no fade: sparse verse (drums and bass) cuts straight to a full chorus (riff added, louder)
```js
arrange(
  [8, stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth"))],
  [8, stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth"), note("e2 e2 ~ e2 f2 ~ e2 ~").s("square"))]
)
```

