"""Singing: hand a piece's lyrics and tune to a singing engine, and put the voice it sings into the piece.

Bandleader does not sing. It writes a song sheet (the notes of each sung section with a syllable on each, and nothing
about who sings), sends it with a chosen voice to a singing engine, and lays the audio that comes back at the start
of each section. The documents are plain JSON: song-sheet/1 goes out, voice-card/1 and sung/1 come back. They are
described in the singing engine's docs/contracts.md, and any program that speaks them can stand in for it.

Singing is optional: it is offered when singer.json beside this file names an engine ({"url": "http://localhost:8001"}).
The song sheet can be had without one (GET /api/song, or: python3 steer.py song).

Only the standard library is used here. The caller supplies the piece's events (the rows dump.mjs writes).
"""
import hashlib, json, os, re, time, urllib.error, urllib.parse, urllib.request, wave
from pathlib import Path

import lyrics

ROOT = Path(__file__).resolve().parent
CONF = ROOT / 'singer.json'
BEGIN, END = '// sung-begin', '// sung-end'


def settings():
    """singer.json as a dict, or None when singing is not set up."""
    try:
        conf = json.loads(CONF.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(conf, dict) or not str(conf.get('url') or '').startswith(('http://', 'https://')):
        return None
    conf['url'] = conf['url'].rstrip('/')
    if not str(conf.get('voices') or '').startswith(('http://', 'https://')):
        conf['voices'] = None                # no voice maker: voices are made elsewhere
    return conf


def call(conf, path, data=None, timeout=10):
    """Ask the singing engine; JSON in, JSON out. Its own error message is passed on."""
    req = urllib.request.Request(conf['url'] + path, data=None if data is None else json.dumps(data).encode(),
                                 headers={'Content-Type': 'application/json'} if data is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read()).get('detail')
            if isinstance(detail, list):          # a refused document: say which fields, not the whole report
                detail = '; '.join(f"{'.'.join(str(x) for x in d.get('loc', [])[-3:])}: {d.get('msg')}" for d in detail[:4] if isinstance(d, dict))
        except Exception:
            detail = None
        raise RuntimeError(f'the singing engine said: {detail or e.reason}'[:400]) from None
    except (OSError, ValueError) as e:
        raise RuntimeError(f"the singing engine at {conf['url']} did not answer ({type(e).__name__})") from None


def voices(conf):
    """The engine's voices as [{'id', 'name'}], and how the engine is: {'url', 'up', 'busy'}."""
    state = {'url': conf['url'], 'up': False, 'busy': False}
    try:
        cards = call(conf, '/api/voices', timeout=4)['voices']
        h = call(conf, '/health', timeout=4)
        state.update(up=True, busy=bool(h.get('busy')), ready=bool(h.get('engine')))
    except (RuntimeError, KeyError, TypeError):
        return [], state
    return named([c for c in cards if isinstance(c, dict) and c.get('id')]), state


def named(cards):
    """Voice cards as [{'id', 'name'}]. Takes of one voice share a name, so later takes are numbered: Husky Hush,
    Husky Hush (1), Husky Hush (2), by when each was made (in the order listed, where the cards carry no date)."""
    out = [{'id': str(c['id']), 'name': str(c.get('name') or c['id'])[:60] + (f" ({c['note']})" if c.get('note') else '')[:40]}
           for c in cards]
    seen = {}
    for i in sorted(range(len(cards)), key=lambda i: str(cards[i].get('created') or '')):
        n = seen.get(out[i]['name'].lower(), 0)
        seen[out[i]['name'].lower()] = n + 1
        if n:
            out[i]['name'] += f' ({n})'
    return out


def bpm_of(code):
    m = re.search(r'setcpm\(\s*([\d.]+)\s*/\s*4\s*\)', code)
    return float(m.group(1)) if m else None


def units(raw_bars):
    """The sung units of some bars with their words kept whole: [(text, word number, syllable number or None for a
    held note)]. A word may run over a bar line ("o'- | clock")."""
    out, word, joined = [], -1, False
    for chunk in raw_bars:
        for w in chunk.split():
            runs_on = w.rstrip(lyrics.EDGE).endswith('-')
            w = w.strip(lyrics.EDGE)
            if w in ('', '~'):
                continue
            if w == '_':
                out.append(('_', word, None))
                continue
            if not joined:
                word += 1
            n = sum(1 for u in out if u[1] == word and u[2] is not None)
            out += [(s, word, n + i) for i, s in enumerate(s for s in w.split('-') if s)]
            joined = runs_on
    return out


def spoken(us):
    """The whole words of some units, {word number: word in lower-case letters}."""
    words = {}
    for text, w, syl in us:
        if syl is not None:
            words[w] = words.get(w, '') + re.sub(r"[^a-z']", '', text.lower().replace('\u2019', "'"))
    return {w: t.strip("'") or 'ah' for w, t in words.items()}


def parts(code, rows):
    """Every section that can be sung: [{'section', 'from', 'to', 'tune', 'notes': [(start, end, MIDI)] in bars from the
    section's start, 'units', 'phrases': [bar offsets where a phrase starts]}], and the reasons others cannot."""
    rep = lyrics.report(code, rows)
    out, problems = [], []
    secs = {name: (a, b) for name, a, b in lyrics.sections(code)}
    for blk, checked in zip(lyrics.parse(code), rep['blocks']):
        lines = lyrics.tune_lines(code, blk['tune'])
        done = {s['name']: s for s in checked['sections']}
        for name in blk['sections']:
            sec = done.get(name)
            if not sec or name not in secs:
                continue
            a, b = secs[name]
            span, n = b - a + 1, len(blk['raw'])
            if not n or span % n or not all(x['ok'] for x in sec['bars']):
                problems.append(f'{name} was not sung: its words do not fit its notes yet')
                continue
            us = units([blk['raw'][i % n] for i in range(span)])
            notes = [((bar - a) + (beat - 1) / 4, (bar - a) + (beat - 1 + beats) / 4, lyrics.pitch(note))
                     for bar, beat, beats, note in lyrics.tune_notes(rows, lines, a, b)]
            if len(us) != len(notes) or not notes or any(p is None for _, _, p in notes):
                problems.append(f'{name} was not sung: its tune could not be read as notes')
                continue
            starts = sorted({l['bar'] + k * n for k in range(span // n) for l in blk['lines'] if l['bars']} | {0})
            out.append({'section': name, 'from': a, 'to': b, 'tune': blk['tune'], 'notes': notes, 'units': us, 'phrases': starts, 'who': [blk['whos'][i % n] for i in range(span)],
                        'lines': [l['text'] for l in blk['lines']]})
    return out, problems


def roles(code):
    """The names of the singers in a piece's lyrics, in the order they first sing."""
    return list(dict.fromkeys(w for b in lyrics.parse(code) for who in b['whos'] for w in who))


def sheet(code, rows, title='', source=None, about=''):
    """The piece as a song sheet (song-sheet/1): what a singer needs, and no voices. A section sung by
    several parts (lines marked @name) gives one part of the sheet for each, holding only the notes that part sings."""
    bpm = bpm_of(code)
    todo, problems = parts(code, rows) if bpm else ([], ['the piece sets no tempo'])
    bar_s = 240 / bpm if bpm else 0
    out, seen = [], set()
    for p in todo:
        span = p['to'] - p['from'] + 1
        if p['section'] in seen:
            problems.append(f"{p['section']} has lyrics in two places; only the first was used")
            continue
        seen.add(p['section'])
        if any(not 0 <= pitch <= 127 or b <= a or len(text) > 40 for (text, _, _), (a, b, pitch) in zip(p['units'], p['notes'])):
            problems.append(f"{p['section']} was not sung: it has a note or a syllable a singer cannot take")
            continue
        if any('@' in text for text, _, _ in p['units']):
            problems.append(f"{p['section']} was not sung: an @name must stand alone at the start of a line, as in \"@santa Ho, ho\"")
            continue
        for role in dict.fromkeys(w for who in p['who'] for w in who):
            sings = lambda bar: role in p['who'][min(max(int(bar + 1e-9), 0), span - 1)]
            notes, mine = [], False
            for (text, word, syl), (a, b, pitch) in zip(p['units'], p['notes']):
                was, mine = mine, sings(a)
                if not mine or (syl is None and not was):       # a hold carries on this singer's own last note, or nothing
                    mine = mine and syl is not None
                    continue
                n = {'start': round(a * bar_s, 4), 'end': round(b * bar_s, 4), 'pitch': pitch, 'word': max(word, 0)}
                notes.append({**n, 'hold': True} if syl is None else {**n, 'text': text})
            if not notes:
                continue
            out.append({'id': p['section'] if role == 'lead' else f"{p['section']}~{role}", 'section': p['section'], 'role': role,
                        'bar': p['from'], 'bars': span, 'seconds': round(span * bar_s, 4), 'tune': p['tune'], 'lines': p['lines'],
                        'phrases': sorted({0.0} | {round(x * bar_s, 4) for x in p['phrases'] if x < span}), 'notes': notes})    # every line start: a place to cut
    secs = lyrics.sections(code)
    return {'format': 'song-sheet/1', 'title': title, 'bpm': bpm, 'bar_seconds': round(bar_s, 6), 'bars': secs[-1][2] if secs else 0,
            'about': about, 'source': source or {'app': 'bandleader'},
            'sections': [{'name': n, 'bar': a, 'bars': b - a + 1} for n, a, b in secs], 'parts': out, 'problems': problems}


def sample(key):
    """The sample name a piece plays some sung audio by."""
    key = str(key)
    return 'sung_' + (key[:16] if re.fullmatch(r'[0-9a-f]{8,64}', key) else hashlib.sha256(key.encode()).hexdigest()[:16])


def fetch(url, out, seconds=None):
    """Download a WAV to `out`, whole or not at all."""
    tmp = out.with_name('part_' + out.name)
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            data = r.read(400_000_000)
            want = r.headers.get('Content-Length')
        if want and int(want) != len(data):
            raise OSError('the download stopped early')
        tmp.write_bytes(data)
        with wave.open(str(tmp)) as w:
            got = w.getnframes() / w.getframerate()
        if not got or (seconds and abs(got - seconds) > 0.5):
            raise OSError('the audio is not the length it should be')
        os.replace(tmp, out)
    except (OSError, ValueError, wave.Error, EOFError) as e:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f'the sung audio could not be fetched ({str(e)[:80] or type(e).__name__})') from None


def sing(conf, song, voice_id, work, say=lambda text: None, octaves=None, only=None):
    """Have the engine sing a song sheet (or the parts of it named in `only`) in one voice, and fetch the audio into
    `work`. Returns ([(part id, sample name)], notes for the listener). The engine keeps audio by what went into it,
    so singing again after a small change is quick."""
    body = {'voice': {'id': voice_id}, 'song': song}
    if only is not None:
        body['parts'] = list(only)
    if octaves is not None:
        body['octaves'] = int(octaves)
    job = call(conf, '/api/sing', body, timeout=30)
    began, misses = time.time(), 0
    while job.get('status') in ('queued', 'running'):
        say(job.get('progress') or ('waiting for the singer' if job['status'] == 'queued' else 'singing'))
        if time.time() - began > 6 * 3600:
            raise RuntimeError('the singing engine has not finished after six hours')
        try:
            job = call(conf, f"/api/jobs/{urllib.parse.quote(str(job['id']), safe='')}?wait=20", timeout=60)
            misses = 0
        except RuntimeError as e:                       # one missed answer does not end a long job
            misses += 1
            if misses > 5 or 'said:' in str(e):
                raise
            time.sleep(5 * misses)
    if job.get('status') != 'done':
        raise RuntimeError(str(job.get('error') or 'the singing engine gave no result')[:400])
    result = job['result']
    if result.get('format') != 'sung/1':
        raise RuntimeError(f"the singing engine answered with {result.get('format')!r}, not sung/1")
    work.mkdir(parents=True, exist_ok=True)
    placed = []
    for part in result['parts']:
        name = sample(part['key'])
        out = work / (name + '.wav')
        if not out.exists():
            say('fetching the voice')        # always from the engine named in singer.json, whatever address the result gives
            fetch(conf['url'] + '/api/audio/' + urllib.parse.quote(str(part['key']), safe='') + '.wav', out, part.get('seconds'))
        placed.append((part['id'], name))
    return placed, [str(n) for n in result.get('notes') or []]


def close(code, i):
    """The index just past the bracket that closes the one opening at code[i], skipping strings and comments."""
    depth, n = 0, len(code)
    while i < n:
        c = code[i]
        if c in '"\'`':
            j = i + 1
            while j < n and code[j] != c:
                j += 2 if code[j] == '\\' else 1
            i = j
        elif code.startswith('//', i):
            i = code.find('\n', i)
            if i < 0:
                return -1
        elif code.startswith('/*', i):
            i = code.find('*/', i) + 1
            if i < 1:
                return -1
        elif c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


def bare(code):
    """A piece without its comments, for looking at what the code itself says."""
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`', '', code, flags=re.S)


def place(code, placed, gain=None):
    """The piece with its sung sections in place: a block defining `sung` just above the final arrange(...), which is
    stacked with it. `placed` is [(section, sample name or [sample names])]; several names sound together. A block
    already there is replaced. Returns None when the piece's arrangement cannot be found."""
    if BEGIN in code and END in code and code.index(BEGIN) < code.index(END):
        a, b = code.index(BEGIN), code.index(END) + len(END)
        kept = re.search(r'\)\s*\.gain\(\s*(\d+(?:\.\d+)?|\.\d+)\s*\)\s*$', code[a:code.index(END)])
        gain = gain if gain is not None or not kept else float(kept.group(1))
        code = code[:a] + code[b:].lstrip('\n')
    gain = 1.0 if gain is None else gain
    at = code.rfind('arrange(')
    end = close(code, at + len('arrange')) if at >= 0 else -1
    if end < 0:
        return None
    by = {}
    for name, what in placed:
        by.setdefault(name, []).extend([what] if isinstance(what, str) else what)
    entries, quiet = [], 0
    for name, a, b in lyrics.sections(code):
        n = b - a + 1
        if by.get(name):
            if quiet:
                entries.append(f'[{quiet}, silence]'); quiet = 0
            entries.append(f'[{n}, s("{", ".join(dict.fromkeys(by[name]))}").slow({n})]')
        else:
            quiet += n
    if quiet:
        entries.append(f'[{quiet}, silence]')
    block = (f'{BEGIN}: the voice, made by the Sing button from the lyrics above. Leave this block as it is, apart from\n'
             f'// the gain, and keep it above the arrangement. Press Sing again after changing the words, the tune, the\n'
             f'// tempo or the order of sections.\n'
             f'const sung = arrange(\n  ' + ',\n  '.join(entries) + f'\n).gain({gain:g})\n{END}\n')
    if not re.search(r'\bsung\b', bare(code)):             # the piece does not play the voice yet
        code = code[:at] + 'stack(' + code[at:end] + ', sung)' + code[end:]
    line = code.rfind('\n', 0, at) + 1
    while line > 0 and code[:line].rstrip().endswith(('=', '(', ',', '=>')):     # the statement began on an earlier line
        line = code[:line].rstrip().rfind('\n') + 1
    return code[:line] + block + code[line:]


def files(work):
    """The sung samples a piece has: {sample name: file name}."""
    return {p.stem: p.name for p in sorted(work.glob('sung_*.wav'))} if work.is_dir() else {}
