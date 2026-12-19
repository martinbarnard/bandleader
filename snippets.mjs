// each snippet: id, label (the theory claim), code, bars to check, rule(rows) -> true or a message
const on = (rows, s) => rows.filter((r) => r.s === s);
const beats = (rs) => [...new Set(rs.map((r) => r.beat))].sort((a, b) => a - b).join(' ');
const perBar = (rs, bars) => Array.from({ length: bars }, (_, i) => rs.filter((r) => r.bar === i + 1).length);
const eq = (a, b) => (String(a) === String(b) ? true : `got ${a}, wanted ${b}`);

export const deepHouse = [
  { id: 'dh-kick', label: 'Four-on-the-floor: kick on every beat', bars: 4,
    code: `s("bd*4")`, rule: (r) => eq(beats(on(r, 'bd')), '1 2 3 4') },
  { id: 'dh-backbeat', label: 'Clap (or rim) on beats 2 and 4 only', bars: 4,
    code: `s("~ cp ~ cp")`, rule: (r) => eq(beats(on(r, 'cp')), '2 4') },
  { id: 'dh-offhat', label: 'Open hat on every off-beat (the "and" of each beat)', bars: 4,
    code: `s("[~ oh]*4").gain(0.6)`, rule: (r) => eq(beats(on(r, 'oh')), '1.5 2.5 3.5 4.5') },
  { id: 'dh-shuffle', label: 'Closed hats in 16ths, shuffled: every second 16th is late and quiet', bars: 2,
    code: `s("hh*16").gain("0.7 0.35").swingBy(1/6, 8)`,
    rule: (r) => { const h = on(r, 'hh').filter((x) => x.bar === 1); return h.length === 16 && h.filter((x) => (x.beat * 4) % 1 > 0.01).length === 8 ? true : `hats ${h.length}, late ${h.filter((x) => (x.beat * 4) % 1 > 0.01).length}`; } },
  { id: 'dh-bass', label: 'Bass avoids the kick: notes fall between the beats, root note, octave lift at the end of the bar', bars: 4,
    code: `note("[~ a1]!3 [~ a2]").s("sawtooth").lpf(500).decay(0.15).sustain(0)`,
    rule: (r) => { const b = on(r, 'sawtooth'); return b.length === 16 && b.every((x) => x.beat % 1 === 0.5) ? true : 'bass lands on a beat'; } },
  { id: 'dh-chords', label: 'One held minor-seventh chord per bar, four-bar progression (Am7 Am7 Fmaj7 Em7), played as a syncopated stab', bars: 8,
    code: `note("<[a3,c4,e4,g4]!2 [f3,a3,c4,e4] [e3,g3,b3,d4]>").struct("~ x ~ ~ x ~ ~ x").s("sawtooth").lpf(1200).gain(0.4).room(0.5)`,
    rule: (r) => { const roots = [1, 2, 3, 4, 5, 6, 7, 8].map((b) => [...new Set(r.filter((x) => x.bar === b).map((x) => x.note))].sort()[0]); return eq(roots.join(' '), 'a3 a3 a3 b3 a3 a3 a3 b3'); } },
  { id: 'dh-enter', label: 'A layer enters on a phrase boundary: silent for 8 bars, then plays', bars: 16,
    code: `s("[~ oh]*4").mask("<0!8 1!8>")`, rule: (r) => eq(perBar(on(r, 'oh'), 16), [0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 4, 4, 4, 4, 4, 4]) },
  { id: 'dh-sweep', label: 'Slow filter sweep: cutoff rises steadily across 16 bars', bars: 16,
    code: `note("[~ a1]*4").s("sawtooth").lpf(saw.range(200, 3000).slow(16))`,
    rule: (r) => { const c = r.map((x) => x.cutoff); return c.every((v, i) => i === 0 || v > c[i - 1]) && c[0] < 300 && c.at(-1) > 2800 ? true : 'cutoff not rising'; } },
  { id: 'dh-break', label: 'Breakdown: kick and bass drop out for 8 bars, hats and chords stay, then everything returns', bars: 24,
    code: `arrange(
  [8, stack(s("bd*4"), s("[~ oh]*4"), note("[~ a1]*4").s("sawtooth"))],
  [8, stack(s("[~ oh]*4"))],
  [8, stack(s("bd*4"), s("[~ oh]*4"), note("[~ a1]*4").s("sawtooth"))]
)`, rule: (r) => eq(perBar(on(r, 'bd'), 24).map((n) => (n ? 1 : 0)).join(''), '111111110000000011111111') },
];

export const industrialRock = [
  { id: 'ir-backbeat', label: 'Hard snare on beats 2 and 4; kick on 1 and the "and" of 2 and on 3', bars: 4,
    code: `s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd")`,
    rule: (r) => (beats(on(r, 'sd')) === '2 4' && beats(on(r, 'bd')) === '1 2.5 3' ? true : `sd ${beats(on(r, 'sd'))} bd ${beats(on(r, 'bd'))}`) },
  { id: 'ir-hats', label: 'Mechanical 16th hats, no swing, accent on each beat', bars: 2,
    code: `s("hh*16").gain("1 0.5 0.7 0.5")`,
    rule: (r) => { const h = on(r, 'hh').filter((x) => x.bar === 1); return h.length === 16 && h.every((x) => Math.abs((x.beat * 4) % 1) < 1e-6) ? true : 'hats off grid'; } },
  { id: 'ir-bass', label: 'Distorted bass hammering the root in straight 8ths', bars: 2,
    code: `note("e1*8").s("sawtooth").lpf(600).distort(3).gain(0.5)`,
    rule: (r) => (r.length === 16 && r.every((x) => x.note === 'e1') ? true : 'not 8 roots per bar') },
  { id: 'ir-riff', label: 'Two-bar riff on the root with the flat second (F) and flat fifth (Bb): the dark intervals of the style', bars: 4,
    code: `note("<[e2 e2 ~ e2 f2 ~ e2 ~] [e2 e2 ~ e2 bb2 ~ g2 ~]>").s("square").lpf(1500).distort(2).gain(0.4)`,
    rule: (r) => { const n = new Set(r.map((x) => x.note)); return n.has('f2') && n.has('bb2') && r.filter((x) => x.note === 'e2').length >= r.length / 2 ? true : 'riff lost its intervals'; } },
  { id: 'ir-fill', label: 'Snare fill in the last beat of every fourth bar', bars: 8,
    code: `s("<[~ sd ~ sd]!3 [~ sd ~ sd*4]>")`, rule: (r) => eq(perBar(on(r, 'sd'), 8), [2, 2, 2, 5, 2, 2, 2, 5]) },
  { id: 'ir-stop', label: 'Hard stop: everything silent for the last beat of the bar before a new section', bars: 4,
    code: `stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth")).mask("<1!3 [1 1 1 0]>")`,
    rule: (r) => (r.filter((x) => x.bar === 4 && x.beat >= 4).length === 0 && r.filter((x) => x.bar === 3 && x.beat >= 4).length > 0 ? true : 'no stop') },
  { id: 'ir-half', label: 'Half-time breakdown: snare only on beat 3, kick only on 1', bars: 4,
    code: `s("bd ~ ~ ~, ~ ~ sd ~")`, rule: (r) => (beats(on(r, 'sd')) === '3' && beats(on(r, 'bd')) === '1' ? true : 'not half-time') },
  { id: 'ir-contrast', label: 'Sharp section change with no fade: sparse verse (drums and bass) cuts straight to a full chorus (riff added, louder)', bars: 16,
    code: `arrange(
  [8, stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth"))],
  [8, stack(s("bd ~ ~ bd bd ~ ~ ~, ~ sd ~ sd"), note("e1*8").s("sawtooth"), note("e2 e2 ~ e2 f2 ~ e2 ~").s("square"))]
)`, rule: (r) => eq(perBar(on(r, 'square'), 16).map((n) => (n ? 1 : 0)).join(''), '0000000011111111') },
];
