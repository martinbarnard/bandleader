import * as core from '@strudel/core';
import * as mini from '@strudel/mini';
import * as tonal from '@strudel/tonal';
import { evaluate } from '@strudel/transpiler';
import * as lib from './snippets.mjs';   // the snippets behind packs/*.md, each with a rule over its events
await core.evalScope(core, mini, tonal);
let fail = 0;
for (const [name, list] of Object.entries(lib)) for (const sn of list) {
  let res;
  try {
    const { pattern } = await evaluate(sn.code);
    const rows = pattern.queryArc(0, sn.bars).filter((h) => h.hasOnset()).map((h) => {
      const t = h.whole.begin.valueOf();
      return { bar: Math.floor(t + 1e-9) + 1, beat: +(((t % 1) * 4) + 1).toFixed(4), s: h.value.s, note: h.value.note, cutoff: h.value.cutoff };
    }).sort((a, b) => a.bar - b.bar || a.beat - b.beat);
    res = sn.rule(rows);
  } catch (e) { res = 'ERROR ' + e.message; }
  if (res !== true) fail++;
  console.log(`${res === true ? 'pass' : 'FAIL'}  ${sn.id}  ${res === true ? '' : res}`);
}
console.log(fail ? `${fail} failed` : 'all pass');
