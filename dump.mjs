// usage: node dump.mjs <code file> <bars> [csv out, or - to print the rows]
import fs from 'node:fs';
import * as core from '@strudel/core';
import * as mini from '@strudel/mini';
import * as tonal from '@strudel/tonal';
import { evaluate } from '@strudel/transpiler';

const [file, barsArg, out] = process.argv.slice(2);
const code = fs.readFileSync(file, 'utf8');
await core.evalScope(core, mini, tonal);
let cpm = null;
globalThis.setcpm = (v) => { cpm = v; };
globalThis.setcps = (v) => { cpm = v * 60; };
globalThis.samples = () => {};
let pattern;
try {
  ({ pattern } = await evaluate(code));
} catch (e) {
  console.log('ERROR ' + e.message);
  process.exit(1);
}
if (!pattern || !pattern.queryArc) { console.log('ERROR code does not end in a pattern'); process.exit(1); }
const bars = Number(barsArg);
const lines = code.split('\n');
const starts = []; let acc = 0;
for (const l of lines) { starts.push(acc); acc += l.length + 1; }
const lineOf = (off) => { let i = starts.findIndex((s) => s > off); return i < 0 ? lines.length : i; };
let haps;
try { haps = pattern.queryArc(0, bars).filter((h) => h.hasOnset()); }
catch (e) { console.log('ERROR at query: ' + e.message); process.exit(1); }
haps.sort((a, b) => a.whole.begin.valueOf() - b.whole.begin.valueOf());
const rows = [['bar', 'beat', 'beats', 'sound', 'note', 'gain', 'other', 'line']];
for (const h of haps) {
  const t = h.whole.begin.valueOf();
  const v = typeof h.value === 'object' ? { ...h.value } : { value: h.value };
  const bar = Math.floor(t) + 1;
  const beat = +((t - Math.floor(t)) * 4 + 1).toFixed(3);
  const dur = +(h.whole.end.sub(h.whole.begin).valueOf() * 4).toFixed(3);
  const sound = v.s ?? ''; const note = v.note ?? v.n ?? ''; const gain = v.gain ?? '';
  for (const k of ['s', 'note', 'n', 'gain']) delete v[k];
  const loc = (h.context?.locations ?? []).map((l) => (l.start?.line ?? lineOf(l.start))).filter((x) => x != null);
  rows.push([bar, beat, dur, sound, note, gain, JSON.stringify(v).replaceAll(',', ';'), [...new Set(loc)].join('|')]);
}
if (out === '-') console.log('CSV-BEGIN\n' + rows.map((r) => r.join(',')).join('\n') + '\nCSV-END');   // to the caller, no file
else if (out) fs.writeFileSync(out, rows.map((r) => r.join(',')).join('\n') + '\n');
console.log(`OK cpm=${cpm} events=${haps.length} bars=${bars}`);
// per-bar summary: count per sound
const per = new Map(); const sounds = new Set();
for (const r of rows.slice(1)) {
  const key = r[3] || '(none)'; sounds.add(key);
  if (!per.has(r[0])) per.set(r[0], {});
  per.get(r[0])[key] = (per.get(r[0])[key] ?? 0) + 1;
}
const names = [...sounds].sort();
console.log(['bar', ...names].join('\t'));
let prev = null, from = 1;
const flush = (to) => { if (prev !== null) console.log([from === to ? from : `${from}-${to}`, ...prev.split(',')].join('\t')); };
for (let b = 1; b <= bars; b++) {
  const sig = names.map((n) => per.get(b)?.[n] ?? 0).join(',');
  if (sig !== prev) { flush(b - 1); prev = sig; from = b; }
}
flush(bars);
