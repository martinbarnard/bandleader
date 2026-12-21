"""Making a new voice: ask a voice maker for a voice from a description, and bake it so a singer can use it.

Bandleader makes no voices itself. The voice maker is another program reached over MCP (stateless HTTP), named in
singer.json as "voices" ({"voices": "http://localhost:8000/mcp"}). It must offer four tools, which is all that is
asked of it, so another maker with the same tools can take its place:

    create_map(name, description, seed, across_from, across_to, up_from, up_to, probe)  -> {map_id | id}
    render_point(map_id, x, y, wait_seconds)   -> a take {render_id | id}, or {job_id} while it is being made
    wait(job_id, seconds)                      -> the take when done, {status} while going, {error} when failed
    bake(map_id, render_id)                    -> the baked voice, with its {stem}

A baked voice then appears in the singing engine's list by itself, as a voice card.

Only the standard library is used here.
"""
import json, random, time, urllib.error, urllib.request

AXES = {'across_from': 'speaking plainly', 'across_to': 'half singing, lilting',       # a map a person can explore later
        'up_from': 'lower and darker', 'up_to': 'higher and brighter'}


def tool(url, name, args, timeout=60):
    """Call one MCP tool and return what it answered, as a dict. Raises RuntimeError with the tool's own words."""
    body = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': name, 'arguments': args}}
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'the voice maker refused {name} (HTTP {e.code})') from None
    except OSError as e:
        raise RuntimeError(f'the voice maker at {url} did not answer ({type(e).__name__})') from None
    if raw.lstrip().startswith(('event:', 'data:')):             # an event stream: the answer is its last data line
        raw = [l[5:] for l in raw.splitlines() if l.startswith('data:')][-1]
    try:
        res = json.loads(raw)
        if 'error' in res:
            raise RuntimeError(f"the voice maker said: {str(res['error'].get('message'))[:300]}")
        res = res['result']
        text = ''.join(c.get('text', '') for c in res.get('content') or [] if c.get('type') == 'text')
        if res.get('isError'):
            raise RuntimeError(f'the voice maker said: {text[:300]}')
        out = res.get('structuredContent')
        if not isinstance(out, dict) or set(out) == {'result'}:
            out = json.loads(text) if text.lstrip().startswith(('{', '[')) else {'text': text}
        return out if isinstance(out, dict) else {'result': out}
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        raise RuntimeError(f'the voice maker gave an answer to {name} that could not be read') from None


def pick(d, *names):
    """The first of some keys a reply has, looking one level into 'map', 'take', 'render', 'voice' and 'result'."""
    for box in [d] + [d.get(k) for k in ('map', 'take', 'render', 'voice', 'result') if isinstance(d.get(k), dict)]:
        for n in names:
            if box.get(n) not in (None, ''):
                return box[n]
    return None


def make(url, name, description, line, say=lambda text: None, patience=900):
    """Make a voice from a description, speaking (or half singing) `line`, and bake it. Returns {'stem', 'name', 'map_id'}.
    The first take is used as it comes: nobody has heard it. The map stays in the voice maker, where a person can
    explore around it and bake a better take under the same name."""
    name, description, line = name.strip()[:60], description.strip()[:600], ' '.join(line.split())[:300]
    if not name or len(description) < 8 or len(line) < 8:
        raise RuntimeError('a voice needs a name, a description of how it sounds, and a line for it to say')
    say('asking the voice maker for a new voice')
    made = tool(url, 'create_map', {'name': name, 'description': description, 'probe': line, 'seed': random.randint(1, 2147483647), **AXES})
    map_id = pick(made, 'map_id', 'id')
    if not map_id:
        raise RuntimeError('the voice maker did not say which map it made')
    say('the voice is being made (the voice model may need a minute to load)')
    take = tool(url, 'render_point', {'map_id': map_id, 'x': 0, 'y': 0, 'wait_seconds': 30})
    began, job = time.time(), pick(take, 'job_id')
    while not pick(take, 'render_id') and job and not take.get('error'):
        if time.time() - began > patience:
            raise RuntimeError('the voice maker has not finished the voice; it may still appear in the voice list later')
        if str(take.get('status')) in ('failed', 'error'):
            break
        take = tool(url, 'wait', {'job_id': job, 'seconds': 30})
    render_id = pick(take, 'render_id')
    if not render_id:
        raise RuntimeError(f"the voice could not be made: {str(take.get('error') or take.get('status') or 'no take came back')[:300]}")
    say('saving the voice')
    baked = tool(url, 'bake', {'map_id': map_id, 'render_id': render_id})
    stem = pick(baked, 'stem')
    if not stem:
        raise RuntimeError('the voice was made but could not be saved for singing')
    return {'stem': str(stem), 'name': name, 'map_id': str(map_id)}
