setcpm(96/4)

// SECTION PLAN (1 cycle = one 4/4 bar, 72 bars, E minor)
// Intro           bars  1-4   hats wake up, scrap clangs, static; one-beat stop
// Verse 1         bars  5-12  drums + bass root 8ths (clangs join at bar 9)
// Pre-chorus 1    bars 13-16  four-floor kick, muffled riff opening up; one-beat stop
// Chorus 1        bars 17-24  full: busy kick, clap on snare, riff, bass locked to riff
// Verse 2         bars 25-32  drums + bass + jagged guitar stabs (clangs, static at 29)
// Pre-chorus 2    bars 33-36  brighter riff + clangs; ends on a 3-beat stop
// Chorus 2        bars 37-44  chorus + guitar stabs + clangs
// Breakdown       bars 45-52  half-time, detuned piano chords, static; riff ghost returns at 49
// Build           bars 53-56  snare roll 4ths > 8ths > 16ths, riff filter opens; one-beat stop
// Final chorus    bars 57-68  everything, octave riff added at 61, static at 65
// End             bars 69-72  riff + bass tape-decay, then a single hit on bar 72

// ---- drums ----
const kick      = s("bd ~ ~ bd bd ~ ~ ~")
const kickBusy  = s("bd ~ ~ bd bd ~ ~ bd").gain(1.05)
const snare     = s("<[~ sd ~ sd]!3 [~ sd ~ sd*4]>").gain(0.9)
const clapLayer = s("~ cp ~ cp").gain(0.55)
const hats      = s("hh*16").gain("[0.6 0.25 0.4 0.25]*4").hpf(4000)
const crash     = s("oh").gain(0.6).mask("<1 0 0 0>")
const offOpen   = s("[~ oh]*4").gain(0.3)
const halfTime  = s("bd ~ ~ ~, ~ ~ sd ~")

// ---- bass and riff ----
const bass8    = note("e1*8").s("sawtooth").distort(3)
const bassRoot = bass8.lpf(600).gain(0.5)
const bassLock = note("<[e1 e1 e1 e1 f1 f1 e1 e1] [e1 e1 e1 e1 bb1 bb1 g1 g1]>")
  .s("sawtooth").lpf(650).distort(3).gain(0.5)
const riff     = note("<[e2 e2 ~ e2 f2 ~ e2 ~] [e2 e2 ~ e2 bb2 ~ g2 ~]>").s("square").distort(2)
const riffHigh = note("<[e3 e3 ~ e3 f3 ~ e3 ~] [e3 e3 ~ e3 bb3 ~ g3 ~]>")
  .s("sawtooth").lpf(2500).distort(2).gain(0.18)

// ---- texture ----
const stabs = note("<[~ [e2,b2,e3] ~ ~ ~ ~ [f2,c3,f3] ~] [~ ~ [e2,b2,e3] ~ ~ [bb2,f3] ~ ~]>")
  .s("sawtooth").distort(3).lpf(2500).decay(0.12).sustain(0).gain(0.32)
const clang = stack(
  s("~ ~ ~ rim ~ ~ ~ ~ ~ ~ rim ~ ~ ~ ~ ~").gain(0.7),
  note("~ ~ ~ [bb5,e6] ~ ~ ~ ~ ~ ~ [bb5,e6] ~ ~ ~ ~ ~")
    .s("square").decay(0.08).sustain(0).hpf(1500).distort(2).gain(0.2)
)
const staticBurst = s("hh*32").hpf(2500).distort(4).gain(rand.range(0.1, 0.35)).degradeBy(0.3)
const pianoChords = "<[e3,g3,b3,f4] ~ [bb2,f3,bb3,e4] ~>"
const piano = stack(
  note(pianoChords).s("triangle").gain(0.35),
  note(pianoChords).s("supersaw").lpf(1800).gain(0.16)
).attack(0.005).decay(2).sustain(0).release(1).room(0.7)

// ---- sections (4 bars each) ----
const intro = stack(
  hats.mask("<[0 0 1 1] 1 1 1>"),
  clang.room(0.6),
  staticBurst.mask("<[1 0 0 0] 0 [0 0 1 0] 0>")
).mask("<1!3 [1 1 1 0]>")

const verseA = stack(kick, snare, hats, bassRoot)
const verseB = stack(kick, snare, hats, bassRoot, clang.room(0.4))

const pre1 = stack(
  s("bd*4"),
  s("<[~ sd ~ sd]!3 [~ sd sd*2 ~]>").gain(0.9),
  hats, offOpen, bassRoot,
  riff.lpf("<500 700 900 1200>").gain(0.35)
).mask("<1!3 [1 1 1 0]>")

const chorusA = stack(kickBusy, snare, clapLayer, hats, crash, bassLock, riff.lpf(1500).gain(0.45))
const chorusB = stack(chorusA, clang.room(0.4))

const verse2A = stack(kick, snare, hats, bassRoot, stabs)
const verse2B = stack(kick, snare, hats, bassRoot, stabs, clang.room(0.4),
  staticBurst.mask("<0 0 0 [0 0 1 1]>"))

const pre2 = stack(
  s("bd*4"),
  s("<[~ sd ~ sd]!3 [sd ~ ~ ~]>").gain(0.9),
  hats, offOpen, bassRoot, clang.room(0.4),
  riff.lpf("<800 1000 1300 1500>").gain(0.4)
).mask("<1!3 [1 0 0 0]>")

const chorus2A = stack(chorusA, stabs)
const chorus2B = stack(chorusA, stabs, clang.room(0.4), staticBurst.mask("<0 0 0 [0 0 0 1]>"))

const breakA = stack(
  halfTime, piano, clang.room(0.9),
  staticBurst.mask("<0 [0 0 1 0] 0 [0 1 0 0]>")
)
const breakB = stack(
  halfTime, piano, clang.room(0.9),
  s("hh*4").gain(0.3),
  note("<e1 e1 bb1 e1>").s("sawtooth").lpf(400).distort(3).gain(0.45),
  riff.lpf(400).gain(0.25)
)

const build = stack(
  s("bd*4"),
  s("<sd*4 sd*8 sd*8 sd*16>").gain("<0.5 0.65 0.8 0.95>"),
  hats, bassRoot,
  riff.lpf("<500 800 1100 1500>").gain(0.4),
  staticBurst.mask("<0 0 0 [0 0 1 0]>")
).mask("<1!3 [1 1 1 0]>")

const final1 = stack(chorus2A, offOpen, clang.room(0.4))
const final2 = stack(final1, riffHigh)
const final3 = stack(final2, staticBurst.mask("<[1 0 0 0] 0 [0 0 0 1] [0 0 1 0]>"))

const ending = stack(
  stack(
    riff.lpf("<1200 600 300 150>").gain("<0.45 0.35 0.25 0.15>"),
    bass8.lpf("<500 300 150 100>").gain("<0.5 0.4 0.3 0.2>"),
    staticBurst.mask("<0 [0 0 1 0] [0 1 0 1] 0>")
  ).mask("<1 1 1 0>"),
  stack(
    s("bd"), s("cp").gain(0.7),
    note("e1").s("sawtooth").lpf(600).distort(3).decay(1.5).sustain(0).gain(0.6),
    note("[e2,b2,e3]").s("sawtooth").distort(3).lpf(2500).decay(1.2).sustain(0).gain(0.4),
    note("[bb5,e6]").s("square").decay(0.3).sustain(0).hpf(1500).distort(2).gain(0.2).room(0.9)
  ).mask("<0 0 0 1>")
)

arrange(
  [4, intro],
  [4, verseA], [4, verseB],
  [4, pre1],
  [4, chorusA], [4, chorusB],
  [4, verse2A], [4, verse2B],
  [4, pre2],
  [4, chorus2A], [4, chorus2B],
  [4, breakA], [4, breakB],
  [4, build],
  [4, final1], [4, final2], [4, final3],
  [4, ending]
)
