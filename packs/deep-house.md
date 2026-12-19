# Genre profile: deep house

- Tempo 118 to 124 bpm (this piece: 122). Metre 4/4. Key: A minor.
- Phrases are 8 bars; sections are 16 or 32 bars. Every change happens on an 8-bar boundary.
- Drums: kick on every beat. Clap or rim on 2 and 4. Open hat on the off-beats. Closed hats in shuffled 16ths, quiet.
- Bass: sits between the kicks, mostly the root, small variations every 4 or 8 bars. Low-passed, slow filter movement.
- Harmony: minor seventh and ninth chords, one chord per bar or per two bars, a 4-bar loop that never resolves hard.
- Rate of change: slow. One layer enters or leaves every 8 bars. Nothing changes abruptly; filters open over 8 to 16 bars.
- The drums almost never stop. The one exception is a breakdown of 8 bars near the middle where kick and bass drop
  out and the chords carry; the return of the kick is the high point.
- Typical form for about 96 bars:
  intro 16 (kick and hats, then clap, bass filtered low) · groove 16 (bass opens, chords enter) ·
  full 16 (all layers) · breakdown 8 · build 8 (hats return, filter rising, still no kick) ·
  peak 16 (everything, brightest) · outro 16 (layers leave one per 8 bars, kick last).

# Confirmed snippets

Each has been run and its events checked against its label.

**dh-kick** — Four-on-the-floor: kick on every beat
```js
s("bd*4")
```

**dh-backbeat** — Clap (or rim) on beats 2 and 4 only
```js
s("~ cp ~ cp")
```

**dh-offhat** — Open hat on every off-beat (the "and" of each beat)
```js
s("[~ oh]*4").gain(0.6)
```

**dh-shuffle** — Closed hats in 16ths, shuffled: every second 16th is late and quiet
```js
s("hh*16").gain("0.7 0.35").swingBy(1/6, 8)
```

**dh-bass** — Bass avoids the kick: notes fall between the beats, root note, octave lift at the end of the bar
```js
note("[~ a1]!3 [~ a2]").s("sawtooth").lpf(500).decay(0.15).sustain(0)
```

**dh-chords** — One held minor-seventh chord per bar, four-bar progression (Am7 Am7 Fmaj7 Em7), played as a syncopated stab
```js
note("<[a3,c4,e4,g4]!2 [f3,a3,c4,e4] [e3,g3,b3,d4]>").struct("~ x ~ ~ x ~ ~ x").s("sawtooth").lpf(1200).gain(0.4).room(0.5)
```

**dh-enter** — A layer enters on a phrase boundary: silent for 8 bars, then plays
```js
s("[~ oh]*4").mask("<0!8 1!8>")
```

**dh-sweep** — Slow filter sweep: cutoff rises steadily across 16 bars
```js
note("[~ a1]*4").s("sawtooth").lpf(saw.range(200, 3000).slow(16))
```

**dh-break** — Breakdown: kick and bass drop out for 8 bars, hats and chords stay, then everything returns
```js
arrange(
  [8, stack(s("bd*4"), s("[~ oh]*4"), note("[~ a1]*4").s("sawtooth"))],
  [8, stack(s("[~ oh]*4"))],
  [8, stack(s("bd*4"), s("[~ oh]*4"), note("[~ a1]*4").s("sawtooth"))]
)
```

