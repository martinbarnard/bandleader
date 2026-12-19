#!/usr/bin/env python3
"""Set Bandleader up on Linux, macOS or Windows: check what it needs, install the JavaScript side, say how to start.

    python3 install.py        (on Windows: python install.py)

Uses only Python's standard library. It installs nothing outside this folder; for anything missing it prints the
command to install it on this system.
"""
import platform, shutil, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SYSTEM = platform.system()            # Linux, Darwin, Windows
PY = 'python' if SYSTEM == 'Windows' else 'python3'

HOW = {   # how to get each program, per system
    'node': {'Linux': 'https://nodejs.org/en/download (or your package manager, if it has version 25 or later)',
             'Darwin': 'brew install node', 'Windows': 'winget install OpenJS.NodeJS'},
    'ffmpeg': {'Linux': 'sudo apt install ffmpeg   (or your package manager)', 'Darwin': 'brew install ffmpeg',
               'Windows': 'winget install Gyan.FFmpeg'},
    'claude': {s: 'https://claude.com/claude-code' for s in ('Linux', 'Darwin', 'Windows')},
}
problems, notes = [], []


def say(mark, text):
    print(f'  [{mark}] {text}')


def version_of(cmd, *args):
    try:
        return subprocess.run([cmd, *args], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ''


def main():
    print(f'Bandleader setup on {SYSTEM} ({platform.machine()})\n')

    if sys.version_info >= (3, 10):
        say('ok', f'Python {platform.python_version()}')
    else:
        say('!!', f'Python {platform.python_version()} is too old; 3.10 or later is needed')
        problems.append('Python 3.10 or later: https://www.python.org/downloads/')

    node = shutil.which('node')
    major = int((version_of(node, '--version').lstrip('v').split('.') or ['0'])[0] or 0) if node else 0
    if major >= 25:
        say('ok', f'Node.js {major}')
    else:
        say('!!', f'Node.js {major} found; 25 or later is needed' if node else 'Node.js not found')
        problems.append('Node.js 25 or later: ' + HOW['node'].get(SYSTEM, HOW['node']['Linux']))

    npm = shutil.which('npm')
    if not npm:
        say('!!', 'npm not found (it comes with Node.js)')
        if node:
            problems.append('npm: reinstall Node.js with npm included')
    elif major >= 18:
        print('  ...  installing the JavaScript side (npm install)')
        r = subprocess.run([npm, 'install', '--no-fund', '--no-audit'], cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0 and (ROOT / 'node_modules' / '@strudel' / 'web').exists():
            say('ok', 'Strudel installed in node_modules')
        else:
            say('!!', 'npm install failed')
            problems.append('npm install failed:\n' + (r.stderr or r.stdout)[-600:])

    if major >= 25 and (ROOT / 'node_modules').exists():
        r = subprocess.run([node, '--permission', f"--allow-fs-read={ROOT / 'node_modules'}", f"--allow-fs-read={ROOT / 'dump.mjs'}",
                            f"--allow-fs-read={ROOT / 'package.json'}", f"--allow-fs-read={ROOT / 'pieces'}",
                            str(ROOT / 'dump.mjs'), str(ROOT / 'pieces' / 'dh-A.js'), '8'], cwd=ROOT, capture_output=True, text=True)
        if 'OK cpm=' in r.stdout:
            say('ok', 'an example piece evaluates in the sandbox')
        else:
            say('!!', 'the example piece did not evaluate')
            problems.append('evaluation check failed:\n' + (r.stderr or r.stdout)[-600:])

    if shutil.which('ffmpeg'):
        say('ok', 'ffmpeg (for exporting audio)')
    else:
        say('--', 'ffmpeg not found: everything works except Export audio')
        notes.append('ffmpeg, for export: ' + HOW['ffmpeg'].get(SYSTEM, HOW['ffmpeg']['Linux']))

    drivers = 0
    if shutil.which('claude'):
        say('ok', 'Claude Code (the "Claude (cloud)" driver)'); drivers += 1
    else:
        say('--', 'Claude Code not found')
    try:
        with urllib.request.urlopen('http://localhost:1234/v1/models', timeout=2):
            say('ok', 'LM Studio is answering on port 1234 (local models)'); drivers += 1
    except OSError:
        say('--', 'LM Studio is not answering on port 1234')
    if not drivers:
        notes.append('a model to make the changes: Claude Code (' + HOW['claude']['Linux'] + ') or LM Studio '
                     '(https://lmstudio.ai) with its local server started. Playing, export and packs work without one.')

    print()
    if problems:
        print('Not ready yet. Needed:')
        for p in problems:
            print('  - ' + p)
    if notes:
        print('Optional:')
        for n in notes:
            print('  - ' + n)
    if not problems:
        print(f'Ready. Start it with:\n\n    {PY} server.py --open\n')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
