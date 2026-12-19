setcpm(122/4)

// ---------- harmony (A minor: Am9 - Fmaj9 - Dm9 - Em7, 2 bars each, 8-bar cycle) ----------
const chords = "<[c3,e3,g3,b3]!2 [a2,c3,e3,g3]!2 [c3,e3,f3,a3]!2 [b2,d3,e3,g3]!2>"
const padChords = "<[e4,g4,c5]@2 [e4,a4,c5]@2 [d4,f4,a4]@2 [d4,g4,b4]@2>"
const roots = "<a1!2 f1!2 d1!2 e1!2>"

// ending cadence: Am - F - Em - Am (held)
const endChords = "<[c3,e3,g3,b3]!2 [a2,c3,e3,g3]!2 [b2,d3,e3,g3]!2 [a2,c3,e3,b3]@2>"
const endPadChords = "<[e4,g4,c5]@2 [e4,a4,c5]@2 [d4,g4,b4]@2 [e4,a4,c5]@2>"
const endRoots = "<a1!2 f1!2 e1!2 a1@2>"

// ---------- melody (8 bars, fits the progression) ----------
const motifNotes = "<[e5 ~ ~ c5 ~ ~ d5 ~] [~ ~ b4 ~ a4 ~ ~ ~] [c5 ~ ~ a4 ~ ~ e5 ~] [~ ~ d5 ~ c5 ~ ~ ~] [a4 ~ ~ f4 ~ ~ a4 ~] [~ ~ c5 ~ d5 ~ ~ ~] [b4 ~ ~ g4 ~ ~ e5 ~] [~ ~ d5 ~ b4 ~ ~ ~]>"
const motifHiNotes = "<[e6 ~ ~ c6 ~ ~ d6 ~] [~ ~ b5 ~ a5 ~ ~ ~] [c6 ~ ~ a5 ~ ~ e6 ~] [~ ~ d6 ~ c6 ~ ~ ~] [a5 ~ ~ f5 ~ ~ a5 ~] [~ ~ c6 ~ d6 ~ ~ ~] [b5 ~ ~ g5 ~ ~ e6 ~] [~ ~ d6 ~ b5 ~ ~ ~]>"

// ---------- rhythms ----------
const bassRhythm = "[~ x x x]*4"
const bassVar = "[~ x x x]*3 [~ x [x x] x]"
const bassSparse = "[~ x]*4"

// ---------- drums ----------
const kick = s("bd*4").gain(0.95)
const hats = s("[hh@2 hh]*8").gain("[.38 .2]*8").hpf(2500)
const openHat = s("[~ oh]*4").gain(0.28).hpf(3000).room(0.3)
const rim = s("~ [~ rim] ~ [~ rim]").gain(0.3).room(0.45).roomsize(4)
const clap = s("~ cp ~ cp").gain(0.35).room(0.5).roomsize(5)
const roll = s("<~ ~ ~ ~ ~ ~ [~ ~ sd sd] [sd*8 sd*16]>")
  .gain(saw.range(0.05, 0.4).slow(8))
  .hpf(saw.range(200, 1500).slow(8))
  .room(0.4)
const crash = s("<[oh,cp] ~ ~ ~ ~ ~ ~ ~>").gain(0.5).room(0.9).roomsize(8)

// ---------- bass ----------
const sub = (r, rt = roots) => note(rt).struct(r).s("sine")
  .attack(0.005).decay(0.18).sustain(0.4).release(0.08).gain(0.75)
const midBass = (r, cutoff, rt = roots) => note(rt).struct(r).s("sawtooth")
  .attack(0.005).decay(0.12).sustain(0.2).release(0.06)
  .lpf(cutoff).lpq(5).gain(0.3)
const subDrone = note(roots).s("sine").attack(0.8).sustain(1).release(2).gain(0.35)

// ---------- keys / pads ----------
const rhodes = (pat, cutoff) => note(pat).s("triangle")
  .attack(0.01).decay(1.4).sustain(0.3).release(1.8)
  .lpf(cutoff).gain(0.3).room(0.55).roomsize(5)
const comp = (pat, cutoff) => note(pat).struct("x@3 x@3 x@2").s("triangle")
  .attack(0.01).decay(0.5).sustain(0.25).release(0.9)
  .lpf(cutoff).gain(0.3).room(0.5).roomsize(5)
  .delay(0.25).delaytime(0.369).delayfeedback(0.4)
const pad = (pat, g) => note(pat).s("supersaw")
  .attack(1.5).decay(1).sustain(0.9).release(3)
  .hpf(350).lpf(1600).gain(g).room(0.9).roomsize(9)
const pump = (pat, cutoff) => note(pat).segment(8).s("sawtooth")
  .attack(0.03).decay(0.2).sustain(0.5).release(0.2)
  .lpf(cutoff).gain("[.04 .16]*4").room(0.6).roomsize(6)

// ---------- lead ----------
const motif = (pat, g) => note(pat).s("sine")
  .attack(0.005).decay(0.3).sustain(0).release(0.4).gain(g)
  .delay(0.45).delaytime(0.369).delayfeedback(0.55)
  .room(0.6).roomsize(6)
const motifHi = note(motifHiNotes).s("triangle")
  .attack(0.005).decay(0.2).sustain(0).release(0.3).gain(0.12)
  .delay(0.5).delaytime(0.246).delayfeedback(0.5)
  .room(0.7).roomsize(7)

// ---------- sections (8 bars each) ----------

// 1-8: pad breathes in, thin hats, rim joins halfway
const intro = stack(
  pad(padChords, saw.range(0.02, 0.16).slow(8)),
  hats.hpf(saw.range(9000, 5000).slow(8)).gain("[.25 .12]*8"),
  rim.mask("<0 0 0 0 1 1 1 1>")
)

// 9-16: kick arrives, Rhodes fades in through the filter
const groove1 = stack(
  kick, hats, rim,
  pad(padChords, 0.16),
  rhodes(chords, saw.range(300, 1400).slow(8))
)

// 17-24: rolling sub enters, filter slowly opening
const groove2 = stack(
  kick, hats, rim, openHat,
  pad(padChords, 0.14),
  rhodes(chords, 1400),
  sub(bassRhythm),
  midBass(bassRhythm, saw.range(250, 600).slow(8))
)

// 25-32: Rhodes starts comping, pumping pad, clap
const groove3 = stack(
  kick, hats, rim, openHat, clap,
  pad(padChords, 0.12),
  pump(padChords, 1600),
  comp(chords, sine.range(900, 2000).slow(8)),
  sub(bassRhythm),
  midBass(bassRhythm, sine.range(500, 1100).slow(8))
)

// 33-40: the theme
const theme = stack(
  kick, hats, rim, openHat, clap,
  pad(padChords, 0.12),
  pump(padChords, 1800),
  comp(chords, 1800),
  sub(bassRhythm),
  midBass(bassRhythm, sine.range(400, 1300).slow(8)),
  motif(motifNotes, 0.3)
)

// 41-48: variation, held keys, no clap, bass filter closing
const theme2 = stack(
  kick, hats, rim, openHat,
  pad(padChords, 0.14),
  pump(padChords, 1500),
  rhodes(chords, 2000),
  sub(bassRhythm),
  midBass(bassRhythm, sine.range(1300, 500).slow(8)),
  motif(motifNotes, 0.28)
)

// 49-56: breakdown, no kick, long tails
const breakdown = stack(
  pad(padChords, 0.2),
  rhodes(chords, sine.range(800, 2200).slow(8)).room(0.85).roomsize(9),
  motif(motifNotes, 0.32).delayfeedback(0.7),
  subDrone,
  hats.hpf(9000).gain("[.18 .1]*8").mask("<0 0 0 0 1 1 1 1>")
)

// 57-64: build, filters rise, kick returns, snare roll, last bar drops out
const build = stack(
  kick.mask("<0 0 0 0 1 1 1 0>").lpf(saw.range(300, 6000).slow(8)),
  hats.hpf(saw.range(8000, 2500).slow(8)),
  roll,
  pad(padChords, 0.18).lpf(saw.range(800, 3500).slow(8)),
  comp(chords, saw.range(500, 2500).slow(8)),
  sub(bassSparse).mask("<0 0 1 1 1 1 1 0>"),
  midBass(bassSparse, saw.range(200, 1200).slow(8)).mask("<0 0 1 1 1 1 1 0>"),
  motif(motifNotes, 0.25).hpf(saw.range(100, 800).slow(8))
)

// 65-72: drop, everything plus the high octave answer
const drop = stack(
  kick, hats, rim, openHat, clap, crash,
  pad(padChords, 0.13),
  pump(padChords, 2200),
  comp(chords, 2200),
  sub(bassRhythm),
  midBass(bassRhythm, sine.range(600, 1500).slow(8)),
  motif(motifNotes, 0.3),
  motifHi
)

// 73-80: groove continues, bass variation, lead slowly darkening
const theme3 = stack(
  kick, hats, rim, openHat, clap,
  pad(padChords, 0.13),
  pump(padChords, 1800),
  comp(chords, 1800),
  sub(bassVar),
  midBass(bassVar, sine.range(500, 1200).slow(8)),
  motif(motifNotes, 0.28).lpf(saw.range(4000, 1200).slow(8))
)

// 81-88: outro, lead gone, filters closing
const outro = stack(
  kick, hats, rim,
  openHat.mask("<1 1 1 1 0 0 0 0>"),
  pad(padChords, 0.15),
  rhodes(chords, saw.range(1800, 500).slow(8)),
  sub(bassRhythm),
  midBass(bassRhythm, saw.range(700, 200).slow(8))
)

// 89-96: drums peel away, cadence home to A minor, last chord rings out
const ending = stack(
  kick.mask("<1 1 1 1 0 0 0 0>"),
  hats.mask("<1 1 1 1 1 1 0 0>").hpf(saw.range(2500, 9000).slow(8)),
  rim.mask("<1 1 1 1 1 1 1 0>"),
  sub(bassSparse, endRoots).mask("<1 1 1 1 0 0 0 0>"),
  pad(endPadChords, saw.range(0.16, 0.08).slow(8)),
  rhodes(endChords, saw.range(1600, 700).slow(8)),
  motif(motifNotes, 0.22).mask("<1 1 0 0 0 0 0 0>"),
  note("<~ ~ ~ ~ ~ ~ a1@2>").s("sine").attack(0.3).sustain(1).release(4).gain(0.4)
)

arrange(
  [8, intro],
  [8, groove1],
  [8, groove2],
  [8, groove3],
  [8, theme],
  [8, theme2],
  [8, breakdown],
  [8, build],
  [8, drop],
  [8, theme3],
  [8, outro],
  [8, ending]
)
