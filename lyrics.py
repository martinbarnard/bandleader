"""Lyrics that fit a tune: read the lyrics block of a piece and check it, bar by bar, against the notes it is sung to.

A piece keeps its lyrics in one block comment, above arrange(...):

    /* lyrics
    [verse1: verseMel]
    Sher-ry on the side-board | tur-key in the tin
    [chorus1, chorus2, finalChorus: hookMel]
    Crack-ers at half past | three, oh
    */

A heading names the sections the words are sung in and the constant holding the tune they follow. Under it, "|"
separates bars. Within a bar each syllable takes one note: hyphens join the syllables of a word, and "_" holds the
previous syllable over one more note. Lines are only for reading; a line may hold any number of bars. When the words
cover fewer bars than the section and divide it evenly, they repeat.

Only the standard library is used, and nothing here runs code: the caller supplies the piece's events (the rows
dump.mjs writes).
"""
import re

BLOCK = re.compile(r'/\*\s*lyrics\b(.*?)\*/', re.S)
NAMES = r'[A-Za-z_]\w{0,39}(?:\s*\+\s*[A-Za-z_]\w{0,39}){0,7}'
WHO = re.compile(rf'^(\s*)@({NAMES})(?:\s+|$)')      # @santa or @anna+ben at the start of a line or of a bar
HEAD = re.compile(r'^\s*\[\s*([A-Za-z_][\w\s,]*?)\s*:\s*([A-Za-z_]\w*)\s*\]\s*$')
EDGE = '.,;:!?"()…“”‘’'


def parse(code):
    """The lyric blocks of a piece: [{'sections': [...], 'tune': name, 'head': the heading as written, 'bars': [[token, ...], ...],
    'raw': [text, ...], 'whos': [[singer, ...], ...] for each bar, 'lines': [{'text', 'bar', 'bars', 'who', 'whos', 'cells', 'closed'}]}].
    A bar or a line may start with @name (or @anna+ben): those singers sing from there until the next @name; each
    heading starts again with the singer called lead."""
    m = BLOCK.search(code)
    out = []
    if not m:
        return out
    for raw in m.group(1).splitlines():
        line = raw.strip()
        h = HEAD.match(line)
        if h:
            out.append({'sections': [s for s in re.split(r'[\s,]+', h.group(1)) if s], 'tune': h.group(2), 'head': line,
                        'bars': [], 'raw': [], 'whos': [], 'lines': [], 'who': ['lead']})
        elif line and out:
            blk = out[-1]
            w = WHO.match(line)
            if w and not line[w.end():].strip():         # a line that only names the singers
                blk['who'] = list(dict.fromkeys(x.strip() for x in w.group(2).split('+')))
                continue
            first = len(blk['bars'])
            chunks = line.split('|')
            closed = line.endswith('|') and len(chunks) > 1                # a closing "|" ends the last bar
            cells = []
            for chunk in chunks[:-1] if closed else chunks:
                w = WHO.match(chunk)
                if w:
                    blk['who'] = list(dict.fromkeys(x.strip() for x in w.group(2).split('+')))
                    chunk = w.group(1) + chunk[w.end():]
                blk['bars'].append(tokens(chunk))
                blk['raw'].append(chunk)                # the bar as written, for the singer: it needs the words whole
                blk['whos'].append(list(blk['who']))
                cells.append(chunk)
            blk['lines'].append({'text': '|'.join(cells) + ('|' if closed else ''), 'bar': first, 'bars': len(cells),
                                 'who': blk['whos'][first] if cells else list(blk['who']), 'whos': blk['whos'][first:], 'cells': cells, 'closed': closed})
    return out


def assign(code, block, first, last, who):
    """The piece with bars first..last (counted from 0 within lyric block number `block`) given to the singers `who`.
    The lyrics block is written out again with an @name wherever the singers change. None when there is no such bar."""
    m, blocks = BLOCK.search(code), parse(code)
    if not m or not 0 <= block < len(blocks) or not who or not 0 <= first <= last < len(blocks[block]['bars']):
        return None
    blocks[block]['whos'][first:last + 1] = [list(dict.fromkeys(who)) for _ in range(last - first + 1)]
    out = []
    for blk in blocks:
        out.append(blk['head'])
        now = ['lead']
        for ln in blk['lines']:
            cells = []
            for i, cell in enumerate(ln['cells']):
                mine = blk['whos'][ln['bar'] + i]
                if mine != now:
                    now = mine
                    cell = ('' if i == 0 else ' ') + '@' + '+'.join(mine) + ' ' + cell.lstrip()
                cells.append(cell)
            out.append(('|'.join(cells) + ('|' if ln['closed'] else '')).strip())
    return code[:m.start(1)] + '\n' + '\n'.join(out) + '\n' + code[m.end(1):]


def tokens(text):
    """The sung units of some words, one per note: syllables, and "_" for a held note."""
    out = []
    for word in text.split():
        word = word.strip(EDGE)
        if word in ('', '~'):
            continue
        out += [s for s in word.split('-') if s] if word != '_' else ['_']
    return out


def sections(code):
    out, at = [], 0
    for m in re.finditer(r'\[\s*(\d+)\s*,\s*([A-Za-z_]\w*)\s*\]', code[code.rfind('arrange('):]):
        out.append((m.group(2), at + 1, at + int(m.group(1)))); at += int(m.group(1))
    return out


def pitch(name):
    """A note name such as f#4 or Bb3 as a MIDI number (middle C, c4, is 60); None when it is not a note name."""
    m = re.fullmatch(r'([a-gA-G])([#sb]*)(-?\d+)', str(name).strip())
    if not m:
        try:                                 # tunes may also be written as numbers
            return round(float(name)) if 0 <= float(name) <= 127 else None
        except (TypeError, ValueError):
            return None
    n = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}[m.group(1).lower()]
    return n + sum(-1 if x == 'b' else 1 for x in m.group(2)) + 12 * (int(m.group(3)) + 1)


def tune_lines(code, name):
    """The source lines a constant's definition covers, so its notes can be picked out of the event list."""
    lines = code.split('\n')
    start = next((i for i, l in enumerate(lines) if re.match(rf'\s*(const|let|var)\s+{re.escape(name)}\s*=', l)), None)
    if start is None:
        return set()
    end = start + 1
    while end < len(lines) and lines[end][:1] in (' ', '\t', ')', ']') and lines[end].strip():
        end += 1
    return set(range(start + 1, end + 1))


def tune_notes(rows, lines, first, last):
    """Notes of one tune in bars first..last, one per onset: (bar, beat, beats, note name)."""
    seen = {}
    for r in rows:
        try:
            bar, beat, beats = int(r['bar']), float(r['beat']), float(r['beats'])
        except (KeyError, ValueError):
            continue
        if first <= bar <= last and r.get('note') and lines & {int(x) for x in str(r.get('line', '')).split('|') if x.isdigit()}:
            key = (bar, round(beat, 3))
            if key not in seen or (pitch(r['note']) or 999) < (pitch(seen[key][3]) or 999):   # doubled an octave up: keep the lower
                seen[key] = (bar, beat, beats, str(r['note']))
    return [seen[k] for k in sorted(seen)]


def tunes(code, rows):
    """Constants holding a one-note-at-a-time line: 'name (range): section (notes), ...' per line."""
    out = []
    for m in re.finditer(r'^\s*(?:const|let|var)\s+([A-Za-z_]\w*)\s*=\s*"', code, re.M):
        lines = tune_lines(code, m.group(1))
        mine = [r for r in rows if r.get('note') and lines & {int(x) for x in str(r.get('line', '')).split('|') if x.isdigit()}]
        at = {}
        for r in mine:                       # chords sound several pitch classes at once: not a line to sing
            if pitch(r['note']) is not None:
                at.setdefault((r['bar'], r['beat']), set()).add(pitch(r['note']) % 12)
        if not at or any(len(v) > 1 for v in at.values()):
            continue
        where = [(n, len(tune_notes(rows, lines, a, b))) for n, a, b in sections(code)]
        where = [f'{n} ({c} notes)' for n, c in where if c]
        line = tune_notes(rows, lines, 1, 10 ** 6)      # one note per onset, the lower when doubled
        low = min(line, key=lambda n: pitch(n[3]) or 999)[3]; high = max(line, key=lambda n: pitch(n[3]) or 0)[3]
        if where:
            out.append(f"{m.group(1)} ({low} to {high}): {', '.join(where)}")
    return '\n'.join(out) or '(no single-line tunes found)'


def asked(text):
    """Whether a request is about words to sing."""
    return bool(re.search(r'\b(lyrics?|sing|sings|sung|singer|singing|singable|words\s+(to|for)|vocal\s+line)\b', str(text), re.I))


def crowded(token):
    """Whether one sung unit looks like more than one syllable (a guess from its vowel groups; it misses some)."""
    w = re.sub(r"(n't|'s|'re|'ll|'ve|'d|'m)$", '', token.lower().strip("'"))
    w = re.sub(r'(es|ed|e)$', '', w) if len(w) > 2 else w
    groups = re.findall(r'[aeiou]+|(?<=[^aeiouy\W])y+(?![aeiou])', w)
    return len(groups) > 1


def brief(rep):
    """The report cut down to what the page needs."""
    if not rep:
        return None
    return {'problems': rep['problems'][:30], 'notes': rep.get('notes', [])[:30], 'blocks': [
        {'tune': b['tune'], 'lines': b['lines'],
         'sections': [{'name': x['name'], 'from': x['from'], 'to': x['to'], 'repeat': x['repeat']} for x in b['sections']]}
        for b in rep['blocks']]}


def rhythm(notes):
    """How a bar's notes fall: DUM on a beat, da between beats, ~ when held for two beats or more."""
    return ' '.join(('DUM' if abs(beat - round(beat)) < 0.05 else 'da') + ('~' if beats >= 2 else '') for _, beat, beats, _ in notes)


def report(code, rows):
    """Check every lyric block against its tune. Returns {'blocks': [...], 'problems': [...]} ready to show or print."""
    secs = {name: (a, b) for name, a, b in sections(code)}
    blocks, problems, hints = [], [], []
    for blk in parse(code):
        lines = tune_lines(code, blk['tune'])
        entry = {'tune': blk['tune'], 'lines': blk['lines'], 'sections': []}
        if not lines:
            problems.append(f"lyrics: there is no constant named {blk['tune']}")
        for name in blk['sections']:
            if name not in secs:
                problems.append(f'lyrics: there is no section named {name}')
                continue
            a, b = secs[name]
            notes = tune_notes(rows, lines, a, b)
            if lines and not notes:
                problems.append(f"lyrics: {blk['tune']} plays no notes in {name}")
            words, span = blk['bars'], b - a + 1
            fits = bool(words) and span % len(words) == 0
            if words and not fits:
                problems.append(f'lyrics: {name} has {span} bars but its words cover {len(words)}')
            bars = []
            for i in range(span):
                here = [n for n in notes if n[0] == a + i]
                sung = words[i % len(words)] if fits else (words[i] if i < len(words) else None)
                ok = sung is None or len(sung) == len(here)
                again = fits and i >= len(words) and len(here) == bars[i % len(words)]['notes']
                if words and sung is not None and not ok and not again:
                    problems.append(f"lyrics: {name} bar {a + i} has {len(here)} note{'s' * (len(here) != 1)} but "
                                    f"{len(sung)} syllable{'s' * (len(sung) != 1)} (\"{' '.join(sung)}\")")
                if sung and (i < len(words) or not fits):
                    many = [t for t in sung if t != '_' and crowded(t)]
                    if many:
                        hints.append(f"lyrics: {name} bar {a + i}: {', '.join(many)} may be more than one syllable; "
                                     f"split with hyphens if so")
                bars.append({'bar': a + i, 'notes': len(here), 'rhythm': rhythm(here), 'pitches': ' '.join(n[3] for n in here),
                             'words': sung, 'ok': ok})
            entry['sections'].append({'name': name, 'from': a, 'to': b, 'bars': bars, 'repeat': len(words) if fits and len(words) < span else 0})
        blocks.append(entry)
    return {"blocks": blocks, "problems": problems, "notes": hints}


def text(rep, limit=60):
    """The report as plain text for a model: every sung bar, its slots, and what is written there now."""
    if not rep['blocks']:
        return 'This piece has no lyrics block yet.'
    out = []
    for blk in rep['blocks']:
        shape = {}
        for sec in blk['sections']:
            sig = tuple((b['notes'], b['rhythm']) for b in sec['bars'])
            if sig in shape:
                out.append(f"[{sec['name']}: {blk['tune']}] bars {sec['from']}-{sec['to']}: same slots and words as {shape[sig]}")
                continue
            shape[sig] = sec['name']
            out.append(f"[{sec['name']}: {blk['tune']}] bars {sec['from']}-{sec['to']}"
                       + (f", the words repeat every {sec['repeat']} bars" if sec['repeat'] else ''))
            shown = sec['bars'][:sec['repeat'] or len(sec['bars'])]
            for bar in shown[:limit]:
                now = 'no words yet' if bar['words'] is None else f"\"{' '.join(bar['words'])}\" " + ('fits' if bar['ok'] else f"HAS {len(bar['words'])}")
                out.append(f"  bar {bar['bar']:<4} {bar['notes']} note{'s' * (bar['notes'] != 1):<1}  {bar['rhythm'] or '(silent)':<34}  {bar['pitches']:<30} {now}")
    out.append('Problems: ' + ('none, every bar fits.' if not rep['problems'] else ''))
    out += ['  ' + p for p in rep['problems'][:40]]
    if rep.get('notes'):
        out += ['Worth a look (a guess, not counted as problems):'] + ['  ' + p for p in rep['notes'][:20]]
    return '\n'.join(out)


HELP = """
Lyrics
The piece may carry lyrics in ONE block comment placed above arrange(...), in exactly this form:

/* lyrics
[verse1: verseMel]
Sher-ry on the side-board | tur-key in the tin
[chorus1, chorus2: hookMel]
Crack-ers at half past | three, oh
*/

- A heading names the sections where these words are sung, then the constant that holds the tune they follow. Use
  the tune the piece already treats as its top line there (often played by a lead, sax or similar).
- "|" separates bars. In each bar, every note of the tune takes one syllable: join the syllables of a word with
  hyphens (Christ-mas), and write "_" to hold the previous syllable over one more note. A bar where the tune rests
  is left empty ("| |"); a "|" at the very end of a line only closes its last bar.
- Start a new line wherever a sung phrase ends. If a section repeats its tune and should repeat its words, write
  the words once.
- The server counts syllables against notes bar by bar and reports every bar that does not fit. Fix those bars:
  change the words, or when the words matter more, change the tune's notes in that bar so they fit.
- Put strong syllables on DUM (notes on a beat) and weak ones on da (notes between beats); long notes (~) want
  open vowels. Rhyme and keep it singable. Take subject and tone from the piece's own comments and the request.
- Hyphenate every word of more than one syllable (tur-key, not turkey): the count is of written units, so an
  unsplit word passes the count but will be sung on one note.
- A line, or a bar within it, may start with @name to say who sings from there: "@santa Ho, ho, ho! | Good
  eve-ning | @santa+elves ev-ery-one". "@anna+ben" means both sing together. The name holds until another @name;
  each heading starts again with the singer called lead, who sings when nothing is said. Names are yours to choose
  (santa, anna, choir). An @name is never counted as a syllable.
- Do not change the music when asked only for words, and do not touch the lyrics when asked only about the music,
  except that a tune change in a sung bar needs its words adjusted to the new note count.
"""
