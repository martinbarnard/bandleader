setcpm(122/4)

// SECTION PLAN (1 cycle = 1 bar of 4/4, 96 bars total, A minor)
// intro      bars  1-16  : kick + quiet shuffled hats; bar 9 clap and low-filtered sub-bass enter
// groove     bars 17-32  : open hats, Rhodes chords enter, bass filter opens over 16 bars; bar 25 rimshot enters
// full       bars 33-48  : breathy pumping pad joins, bass rolls (variation B); bar 41 distant delayed motif enters
// breakdown  bars 49-56  : kick, bass and drums drop out; Rhodes, opening pad and motif carry it
// build      bars 57-64  : hats return, stabs and pad filters rise, no kick; bar 61 clap; bars 63-64 snare roll
// peak       bars 65-80  : everything, brightest, ninth chords and stabs; bar 73 high bell echo joins
// outro      bars 81-96  : motif, stabs and rim gone; bar 89 bass, pad, clap, open hats leave, kick, hats and fading Rhodes close it

const prog7 = "<[a3,c4,e4,g4]!2 [f3,a3,c4,e4] [e3,g3,b3,d4]>"
const prog9 = "<[a3,c4,e4,g4,b4]!2 [f3,a3,c4,e4,g4] [e3,g3,b3,d4,f#4]>"
const padProg = "<[e4,g4,c5]!2 [e4,a4,c5] [d4,g4,b4]>"

const bassA = "<[[~ a1]!3 [~ a2]]!2 [[~ f1]!3 [~ f2]] [[~ e1]!3 [~ g1]]>"
const bassB = "<[[~ a1]!3 [~ a2]] [[~ a1] [~ a1] [~ c2] [~ a2]] [[~ f1]!3 [~ f2]] [[~ e1] [~ e1] [~ g1] [~ b1]]>"

// drums
const kick = s("bd*4").gain(0.9)
const clap = s("~ cp ~ cp").gain(0.45).room(0.3)
const rim = s("[~ rim] ~ [~ rim] ~").gain(0.3).room(0.4)
const ohat = s("[~ oh]*4").gain(0.35)
const shuf = (g) => s("hh*16").gain(g).swingBy(1/6, 8)
const roll = s("<~!6 sd*8 sd*16>").gain("<0!6 0.2 0.35>").hpf(500).room(0.3)

// rolling sub-bass: filtered saw on top, sine sub underneath, notes between the kicks
const bass = (line, cut) => stack(
  note(line).s("sawtooth").lpf(cut).decay(0.18).sustain(0.15).release(0.05).gain(0.4),
  note(line).s("sine").decay(0.22).sustain(0.4).release(0.05).gain(0.55)
)

// warm held Rhodes-style chords, one per bar, with a quiet saw layer for body
const rhodes = (cut, chords = prog7) => stack(
  note(chords).s("triangle").attack(0.005).decay(1.4).sustain(0.3).release(1.5).lpf(cut).gain(0.35),
  note(chords).s("sawtooth").attack(0.02).decay(1).sustain(0.2).release(1.5).lpf(600).gain(0.06)
).room(0.6).delay(0.2).delaytime(0.369).delayfeedback(0.3)

// syncopated chord stabs
const stabs = (cut, chords = prog7) => note(chords).struct("~ x ~ ~ x ~ ~ x")
  .s("triangle").decay(0.22).sustain(0).lpf(cut).gain(0.22)
  .room(0.5).delay(0.25).delaytime(0.369).delayfeedback(0.35)

// distant breathy pad; re-struck on each beat with a soft attack so it swells after every kick (sidechain pump)
const pad = (cut, g, pump = "x*4") => note(padProg).struct(pump).s("supersaw")
  .attack(0.14).decay(0.1).sustain(0.9).release(0.3)
  .lpf(cut).hpf(300).gain(g).room(0.85)

// distant motif with dotted-eighth echoes
const motif = note("<[~ e5 ~ ~ ~ ~ c5 ~] [~ e5 ~ ~ ~ ~ g5 ~] [~ c5 ~ ~ ~ ~ a4 ~] [~ b4 ~ ~ ~ ~ d5 ~]>")
  .s("triangle").decay(0.3).sustain(0).lpf(2500).gain(0.22)
  .delay(0.45).delaytime(0.369).delayfeedback(0.5).room(0.7)

const bell = note("<[~ ~ ~ a5 ~ ~ ~ ~] [~ ~ ~ b5 ~ ~ ~ ~] [~ ~ ~ c6 ~ ~ ~ ~] [~ ~ ~ b5 ~ ~ ~ ~]>")
  .s("square").decay(0.2).sustain(0).lpf(3000).gain(0.07)
  .delay(0.5).delaytime(0.369).delayfeedback(0.55).room(0.8)

const intro = stack(
  kick,
  shuf("0.3 0.15"),
  clap.mask("<0!8 1!8>"),
  bass(bassA, 220).mask("<0!8 1!8>")
)

const groove = stack(
  kick,
  shuf("0.35 0.18"),
  clap,
  ohat,
  rim.mask("<0!8 1!8>"),
  bass(bassA, saw.range(220, 900).slow(16)),
  rhodes(1200)
)

const full = stack(
  kick,
  shuf("0.4 0.2"),
  clap,
  ohat,
  rim,
  bass(bassB, sine.range(700, 1100).slow(16)),
  rhodes(1500),
  pad(saw.range(500, 1200).slow(16), 0.12),
  motif.mask("<0!8 1!8>")
)

const breakdown = stack(
  rhodes(1800).room(0.9),
  pad(saw.range(600, 2200).slow(8), 0.16, "x").attack(0.8).release(1.5),
  motif
)

const build = stack(
  shuf("0.4 0.2"),
  ohat,
  clap.mask("<0!4 1!4>"),
  roll,
  rhodes(2000),
  stabs(saw.range(800, 2400).slow(8)),
  pad(saw.range(1000, 4000).slow(8), 0.15)
)

const peak = stack(
  kick,
  shuf("0.45 0.22"),
  clap,
  ohat,
  rim,
  bass(bassB, saw.range(1000, 1600).slow(16)),
  rhodes(2500, prog9),
  stabs(2200, prog9),
  pad(2500, 0.14),
  motif,
  bell.mask("<0!8 1!8>")
)

const outro = stack(
  kick,
  shuf("0.35 0.18"),
  ohat.mask("<1!8 0!8>"),
  clap.mask("<1!8 0!8>"),
  bass(bassA, saw.range(900, 200).slow(16)).mask("<1!8 0!8>"),
  pad(800, 0.1).mask("<1!8 0!8>"),
  rhodes(saw.range(1500, 500).slow(16)).gain(saw.range(0.35, 0.08).slow(16))
)

arrange(
  [16, intro],
  [16, groove],
  [16, full],
  [8, breakdown],
  [8, build],
  [16, peak],
  [16, outro]
)
