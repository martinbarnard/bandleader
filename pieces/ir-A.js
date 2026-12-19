setcpm(96/4)

// ---------- riff material: 16th-note grid, one bar each, E minor ----------
const R1  = 'e1 e1 ~ e1 g1 ~ e1 f1 e1 ~ e1 e1 a#1 ~ b1 ~'
const R2  = 'e1 e1 ~ e1 g1 ~ e1 f1 e1 ~ d2 ~ c2 ~ b1 a#1'
const RC  = 'c1 c1 ~ c1 c1 ~ c1 g1 c1 ~ c1 c1 c2 ~ b1 ~'
const RD  = 'd1 d1 ~ d1 d1 ~ d1 a1 d1 ~ d1 d1 d2 ~ c2 ~'
const RB  = 'b0 b0 ~ b0 b0 ~ b0 f#1 b0 ~ b0 b0 b1 ~ a#1 ~'
const R1h = 'e2 e2 ~ e2 g2 ~ e2 f2 e2 ~ e2 e2 a#2 ~ b2 ~'
const R2h = 'e2 e2 ~ e2 g2 ~ e2 f2 e2 ~ d3 ~ c3 ~ b2 a#2'
const RCh = 'c2 c2 ~ c2 c2 ~ c2 g2 c2 ~ c2 c2 c3 ~ b2 ~'
const RDh = 'd2 d2 ~ d2 d2 ~ d2 a2 d2 ~ d2 d2 d3 ~ c3 ~'
const RBh = 'b1 b1 ~ b1 b1 ~ b1 f#2 b1 ~ b1 b1 b2 ~ a#2 ~'

const MAIN_LO = '<[' + R1 + '] [' + R1 + '] [' + R1 + '] [' + R2 + ']>'
const MAIN_HI = '<[' + R1h + '] [' + R1h + '] [' + R1h + '] [' + R2h + ']>'
const CHOR_LO = '<[' + RC + '] [' + RD + '] [' + R1 + '] [' + RB + ']>'
const CHOR_HI = '<[' + RCh + '] [' + RDh + '] [' + R1h + '] [' + RBh + ']>'

// ---------- instruments ----------
const bass = (p) => note(p).s("sawtooth").distort(2.5).lpf(800).lpq(3)
  .decay(0.2).sustain(0.35).release(0.05).gain(0.5)

const grind = (p) => note(p).s("square").distort(1.5).lpf(1800).lpq(8)
  .decay(0.12).sustain(0.25).release(0.04).gain(0.26).pan(0.62)

const stabTone = (p) => p.s("sawtooth").distort(3).hpf(150).lpf(3000)
  .decay(0.1).sustain(0).gain(0.2).pan(0.35)

const verseStabs = stabTone(note("[e2,b2,e3] ~ ~ [e2,b2,e3] ~ ~ ~ ~ [g2,d3,g3] ~ ~ ~ [f2,c3,f3] ~ ~ ~"))
const chorStabs = stabTone(
  note("<[c2,g2,c3] [d2,a2,d3] [e2,b2,e3] [b1,f#2,b2]>").struct("x ~ ~ x ~ ~ x ~ ~ ~ x ~ x ~ ~ ~")
)

const pad = (p) => note(p).s("supersaw").lpf(1400).attack(0.5).sustain(0.8)
  .release(1).gain(0.16).room(0.5)
const CHOR_PAD = "<[c3,g3,e4] [d3,a3,f#4] [e3,b3,g4] [b2,f#3,d#4]>"

const piano = (lo, hi) => stack(
  note(lo).s("triangle").attack(0.005).decay(1.8).sustain(0.08).release(1.6)
    .vib(4).vibmod(0.12).gain(0.5),
  note(hi).s("sawtooth").lpf(1400).attack(0.005).decay(1.1).sustain(0).release(1.2)
    .vib(5.3).vibmod(0.22).gain(0.1)
).room(0.85).delay(0.3).delaytime(0.46875).delayfeedback(0.35)
const PIANO_LO = "<[e3,g3,b3,d4] [c3,g3,b3,e4] [a2,e3,g3,c4] [b2,d#3,f#3,a3]>"
const PIANO_HI = "<[e4,b4,g5] [e4,g4,c5] [c4,e4,a4] [d#4,f#4,b4]>"

const drone = note("[e1,b1]").s("sawtooth").lpf(350).attack(0.6).sustain(1)
  .release(1.5).gain(0.3)

const statik = note("[e7|f7|a#6|c8|g7|b6]*32").s("square").degradeBy(0.55)
  .crush(3).coarse(6).hpf(2500).decay(0.025).sustain(0).gain(0.12).pan(rand)

// ---------- drums ----------
const kickA = s("bd ~ ~ ~ bd ~ ~ bd ~ ~ bd ~ bd ~ ~ ~").shape(0.4).gain(0.95)
const kickB = s("<[bd ~ ~ bd bd ~ ~ bd ~ ~ bd ~ bd ~ ~ ~] [bd ~ ~ bd bd ~ ~ bd ~ ~ bd ~ bd ~ bd bd]>")
  .shape(0.45).gain(1)
const snare = stack(
  s("~ sd ~ sd").shape(0.3).gain(0.9),
  s("~ cp ~ cp").room(0.35).gain(0.5)
)
const hats = s("hh*16").gain("[0.5 0.22 0.36 0.22]*4").hpf(5000).crush(7)
const ohats = s("~ oh ~ oh ~ oh ~ oh").hpf(4000).gain(0.28).crush(8)
const clang = stack(
  s("~ ~ ~ rim ~ ~ ~ ~ ~ ~ rim ~ ~ ~ ~ ~").room(0.6).gain(0.6),
  note("~ ~ [e5,a#5,f6] ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ [f5,b5,c7] ~ ~").s("square").crush(5)
    .decay(0.07).sustain(0).room(0.7).delay(0.35).delaytime(0.46875)
    .delayfeedback(0.45).gain(0.12)
)
const fill8 = s("~ ~ ~ ~ ~ ~ ~ ~ sd sd sd sd [sd sd] [sd sd] [sd sd] [sd sd]")
  .gain(0.7).mask("<0 0 0 0 0 0 0 1>")

// ---------- sections ----------
// A1: empty factory, a drone, scrap-iron clangs echoing, radio static (4)
const introA = stack(
  drone.lpf(saw.range(120, 500).slow(4)),
  clang.mask("<1 0 1 1>").room(0.9),
  statik.mask("<[0 0 1 0] [0 0 0 0] [0 1 0 1] [0 0 0 1]>")
)

// A2: the machine stirs - muffled pulse, riff heard through the wall (4)
const introB = stack(
  drone.lpf(saw.range(500, 900).slow(4)),
  clang,
  statik.mask("<[0 0 0 1] [0 0 0 0] [1 0 0 0] [0 0 1 1]>"),
  s("bd*4").lpf(500).gain(0.6),
  grind(MAIN_HI).lpf(saw.range(200, 900).slow(4)).gain(0.18)
)

// B: build - bass locks in, hats hammer up, filter opens (8)
const build = stack(
  kickA,
  snare.mask("<0 0 0 0 1 1 1 1>"),
  hats.velocity(saw.range(0.3, 1).slow(8)),
  clang,
  bass(MAIN_LO),
  grind(MAIN_HI).lpf(saw.range(400, 2200).slow(8)),
  fill8
)

// C1: verse - the frame, bass + grinding riff (8)
const verse1 = stack(
  kickA, snare, hats, clang,
  bass(MAIN_LO),
  grind(MAIN_HI)
)

// C2: verse - guitar stabs and open hats added (8)
const verse2 = stack(
  kickB, snare, hats, ohats, clang,
  bass(MAIN_LO),
  grind(MAIN_HI),
  verseStabs,
  statik.mask("<[0 0 0 0] [0 0 0 1] [0 0 0 0] [0 1 0 1]>").gain(0.08),
  fill8
)

// D: development - riff climbs C / D / E / B (8)
const chorus = stack(
  kickB, snare, hats, ohats, clang,
  bass(CHOR_LO),
  grind(CHOR_HI),
  chorStabs,
  pad(CHOR_PAD),
  fill8
)

// E1: breakdown - drums gone, detuned piano in the dust (4)
const break1 = stack(
  piano(PIANO_LO, PIANO_HI),
  drone.gain(0.2).lpf(300),
  clang.mask("<1 0 0 1>").room(0.95).gain(0.5),
  statik.mask("<[0 0 1 0] [0 0 0 0] [0 0 0 1] [1 0 0 0]>")
)

// E2: breakdown - heartbeat kick, ghost riff at half speed (4)
const break2 = stack(
  piano(PIANO_LO, PIANO_HI),
  s("bd ~ ~ ~ ~ ~ ~ ~ ~ ~ bd ~ ~ ~ ~ ~").lpf(800).gain(0.7),
  note("<e1 c1 a0 b0>").s("sawtooth").lpf(300).attack(0.1).sustain(0.8).release(1).gain(0.4),
  note(R1h).slow(2).s("square").lpf(700).decay(0.15).sustain(0.2).room(0.6).gain(0.14),
  statik.mask("<[0 0 0 1] [0 1 0 0] [0 0 1 1] [0 0 0 1]>")
)

// F: re-ignition - snare roll, riff rising through the high-pass (4)
const rebuild = stack(
  s("<bd*4 bd*4 bd*4 [bd bd bd ~]>").shape(0.4).gain(0.9),
  s("<[sd*4] [sd*8] [sd*16] [[sd*16]@3 ~]>").gain(saw.range(0.35, 0.9).slow(4)),
  hats.velocity(saw.range(0.2, 1).slow(4)).mask("<1 1 1 [1 1 1 0]>"),
  grind(MAIN_HI).hpf(saw.range(1500, 80).slow(4)).mask("<1 1 1 [1 1 1 0]>"),
  statik.mask("<[0 0 0 1] [0 0 1 1] [0 1 1 1] [1 1 1 0]>")
)

// G1: climax - development progression, everything running (8)
const climax1 = stack(
  kickB, snare, hats, ohats, clang,
  bass(CHOR_LO),
  grind(CHOR_HI),
  chorStabs,
  pad(CHOR_PAD).gain(0.2),
  statik.mask("<[0 0 0 1] [0 0 0 0] [0 0 1 0] [1 0 0 1]>").gain(0.08),
  fill8
)

// G2: climax - home riff at full weight (4)
const climax2 = stack(
  kickB, snare, hats, ohats, clang,
  bass(MAIN_LO),
  grind(MAIN_HI),
  verseStabs,
  pad("[e3,b3,g4]").gain(0.18)
)

// H1: the machine winds down - filters close, drums thin out (4)
const outro1 = stack(
  kickA.mask("<1 1 1 0>"),
  hats.velocity(saw.range(1, 0).slow(4)),
  clang,
  bass(MAIN_LO).lpf(saw.range(800, 150).slow(4)),
  grind(MAIN_HI).lpf(saw.range(2000, 200).slow(4)),
  statik.mask("<[0 0 0 0] [0 0 0 1] [0 0 1 1] [0 1 1 1]>")
)

// H2: tape decay - last piano chord, fading drone, one final clang (4)
const outro2 = stack(
  piano("<[e3,g3,b3,d4] ~ ~ ~>", "<[e4,b4,g5] ~ ~ ~>"),
  drone.gain(saw.range(0.3, 0).slow(4)).lpf(saw.range(600, 100).slow(4)),
  statik.mask("<[0 1 0 0] [0 0 1 0] [0 0 0 1] [0 0 0 0]>").gain(0.07),
  s("<~ ~ ~ rim>").room(0.95).gain(0.6),
  note("<~ ~ ~ [e5,a#5,f6]>").s("square").crush(5).decay(0.07).sustain(0)
    .room(0.9).delay(0.5).delaytime(0.46875).delayfeedback(0.5).gain(0.12)
)

// ---------- the piece: 72 bars ----------
arrange(
  [4, introA],
  [4, introB],
  [8, build],
  [8, verse1],
  [8, verse2],
  [8, chorus],
  [4, break1],
  [4, break2],
  [4, rebuild],
  [8, climax1],
  [4, climax2],
  [4, outro1],
  [4, outro2]
)
