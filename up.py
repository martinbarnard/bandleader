#!/usr/bin/env python3
"""Bring everything up: the two engines in Docker (compose.yaml), then Bandleader itself on this machine.

    python3 up.py               start what is not running yet, then run the server and open the page
    python3 up.py --no-open     the same, without opening a browser
    python3 up.py --build       rebuild the engines' images first
    python3 up.py --no-voices   leave the voice explorer out (it is left out anyway without an NVIDIA card)
    python3 up.py --engines     start the engines only
    python3 up.py down          stop the engines this started

Bandleader runs here and not in a container, so it uses the claude and lms commands you are already signed in to and
no key or login has to be handed to anything. The engines stay in Docker, which keeps them running after this stops.
An engine that already answers on its port (started from its own folder, say) is used as it is and left alone.
Without Docker, Bandleader starts without singing. Standard library only; the same file runs on Linux, macOS and Windows.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONF = ROOT / 'singer.json'
# compose service -> (name to say, port setting, default port)
ENGINES = {'singing': ('singing engine', 'SINGING_PORT', '8001'), 'breeze2': ('voice explorer', 'BREEZE2_PORT', '8000')}


def folders(home):
    """Where the engines keep models and voices: the setting compose.yaml reads -> the folder, as in each engine's README."""
    return {'SINGING_MODEL_DIR': home / '.cache' / 'singing-engine',
            'SINGING_DATA_DIR': home / '.local' / 'share' / 'singing-engine',
            'BREEZE2_MODEL_DIR': home / '.cache' / 'breezetts2',
            'BREEZE2_CACHE_DIR': home / '.cache' / 'boyo-breeze2-docker',
            'BREEZE2_DATA_DIR': home / '.local' / 'share' / 'breeze2'}


def compose_env(env, home, ids=None):
    """The environment for docker compose: what is set stays, and the rest is filled in so the file means the same on
    every system (Windows has no HOME, and the first user of a Mac is not number 1000)."""
    out = dict(env)
    out.setdefault('HOME', str(home))
    for key, folder in folders(home).items():
        out.setdefault(key, str(folder))
    if ids:
        for name in ('SINGING', 'BREEZE2'):
            out.setdefault(name + '_UID', str(ids[0]))
            out.setdefault(name + '_GID', str(ids[1]))
    return out


def port(service, env):
    return env.get(ENGINES[service][1]) or ENGINES[service][2]


def answers(service, env, timeout=2):
    """Whether that engine is up on its port."""
    try:
        with urllib.request.urlopen(f'http://localhost:{port(service, env)}/health', timeout=timeout) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def to_start(up, card, voices=True):
    """Which services docker compose has to start. `up` is the set already answering."""
    want = ['singing'] + (['breeze2'] if voices and card else [])
    return [s for s in want if s not in up]


def singer_conf(env, voices):
    """What singer.json should say for the engines as compose.yaml publishes them."""
    conf = {'url': f"http://localhost:{port('singing', env)}"}
    if voices:
        conf['voices'] = f"http://localhost:{port('breeze2', env)}/mcp"
    return conf


def compose(args, env):
    return subprocess.run(['docker', 'compose', '-f', str(ROOT / 'compose.yaml')] + args, cwd=ROOT, env=env).returncode


def main(argv):
    flags = set(argv)
    sys.stdout.reconfigure(line_buffering=True)                  # our lines before the server's, also when piped
    env = compose_env(os.environ, Path.home(), (os.getuid(), os.getgid()) if hasattr(os, 'getuid') else None)
    docker = bool(shutil.which('docker')) and subprocess.run(['docker', 'compose', 'version'], capture_output=True).returncode == 0

    if 'down' in flags:
        if not docker:
            print('Docker (with its compose command) was not found, so there is nothing of ours to stop.')
            return 1
        return compose(['stop'] + list(ENGINES), env)

    up = {s for s in ENGINES if answers(s, env)}
    for s in sorted(up):
        print(f'{ENGINES[s][0]}: already answering on port {port(s, env)}, left as it is')
    card = bool(shutil.which('nvidia-smi'))
    start = to_start(up, card, '--no-voices' not in flags)
    if 'breeze2' not in up and 'breeze2' not in start:
        print('voice explorer: left out' + ('' if card or '--no-voices' in flags else ' (no NVIDIA card found)')
              + '. Singing uses the voices the singing engine already has.')
    if start and not docker:
        print('Docker with its compose command was not found, so the engines were not started: https://docs.docker.com/get-docker/')
        start = []
    if start:
        for key, folder in folders(Path.home()).items():        # made here, or Docker makes them as root
            Path(env[key]).mkdir(parents=True, exist_ok=True)
        (Path(env['SINGING_DATA_DIR']) / 'voices').mkdir(exist_ok=True)
        print('starting: ' + ', '.join(ENGINES[s][0] for s in start) + '   (the first time builds the images, which takes a while)')
        if compose(['up', '-d'] + (['--build'] if '--build' in flags else []) + start, env):
            print('docker compose did not finish; see its words above.')
            return 1
        until = time.time() + 120
        while time.time() < until and not all(answers(s, env) for s in start):
            time.sleep(2)
        for s in start:
            print(f'{ENGINES[s][0]}: ' + (f'up on port {port(s, env)}' if answers(s, env) else 'started, not answering yet'))
        up |= set(start)

    if 'singing' in up and not CONF.exists():
        CONF.write_text(json.dumps(singer_conf(env, 'breeze2' in up), indent=2) + '\n')
        print('wrote singer.json, which switches singing on')
    elif 'singing' not in up:
        print('No singing engine, so Bandleader runs without singing.')
    if '--engines' in flags:
        return 0
    if not (ROOT / 'node_modules').is_dir():
        print('Bandleader is not installed yet. Run:  ' + Path(sys.executable).name + ' install.py')
        return 1
    try:                                                         # in front; Ctrl-C stops it and leaves the engines running
        return subprocess.run([sys.executable, str(ROOT / 'server.py')] + ([] if '--no-open' in flags else ['--open']), cwd=ROOT).returncode
    except KeyboardInterrupt:
        print('\nBandleader stopped. The engines are still running; stop them with:  ' + Path(sys.executable).name + ' up.py down')
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
