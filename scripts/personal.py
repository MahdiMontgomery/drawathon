#!/usr/bin/env python3
"""Keeps personal details out of the repository.

The source ships with stand-in player names and no private jokes. Your own live in a
folder outside the repository and are applied when the game is built or run locally.

  ~/.doubletake-duo/players.json     the names to use in place of the stand-ins
  ~/.doubletake-duo/lines.json       single lines to swap: {"path": {"text here": "your text"}}
  ~/.doubletake-duo/private/<path>   replaces the repository file at the same path

Paths are relative to the top of the repository, for example server/keepsakes.py.
Set DRAWATHON_PRIVATE to use another folder. With nothing there, the game is built
exactly as the repository has it.

  python3 scripts/personal.py    show what is in use
"""
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = Path(os.environ.get('DRAWATHON_PRIVATE') or Path.home() / '.doubletake-duo')

# What the repository says, and what each one means. players.json may replace any of them.
STAND_INS = {
    'host': 'Jasper',            # plays in English and creates the room
    'host_th': 'แจสเปอร์',        # the same name in Thai script
    'guest': 'Praew',            # plays in Thai and joins by invite
    'guest_th': 'แพรว',
    'duo': 'the Two Artists',    # how the exhibition names the pair
    'duo_th': 'สองศิลปิน',
}


def _json(name):
    file = PRIVATE / name
    return json.loads(file.read_text(encoding='utf-8')) if file.is_file() else {}


def _known(path, where):
    """Stop if a private entry points at a file the repository does not have.

    Skipping it quietly would publish the stand-in text in place of yours.
    """
    if (ROOT / path).is_file():
        return
    moved = sorted(str(p.relative_to(ROOT)) for p in ROOT.glob('*/**/' + Path(path).name)
                   if p.is_file() and not p.relative_to(ROOT).parts[0].startswith(('.', 'backup-', 'build')))
    hint = f' The file is now at {moved[0]}.' if len(moved) == 1 else ''
    raise ValueError(f'{where}: "{path}" is not a file in the repository.{hint}')


def players():
    """The names in use: the stand-ins, with players.json laid over them."""
    names = dict(STAND_INS)
    for key, value in _json('players.json').items():
        if key not in STAND_INS:
            raise ValueError(f'players.json: unknown name "{key}". Use {", ".join(STAND_INS)}.')
        if not isinstance(value, str):
            value = ''
        # The English names are also used as plain words in code, so they stay simple.
        simple = re.fullmatch(r'[A-Za-z][A-Za-z0-9]{0,19}', value) if key in ('host', 'guest') \
            else 0 < len(value) <= 40 and not re.search(r'[\'"\\<>{}|\r\n]', value)
        if not simple:
            raise ValueError(f'players.json: "{key}" must be '
                             + ('one word of letters and digits.' if key in ('host', 'guest')
                                else 'short text without quotes, slashes, brackets or line breaks.'))
        names[key] = value
    if names['host'].lower() == names['guest'].lower():
        raise ValueError('players.json: the two players need different names.')
    return names


def personalize(text):
    """Swap every stand-in for the name in use, in one pass."""
    names = players()
    swap = {STAND_INS[k]: names[k] for k in STAND_INS}
    for key in ('host', 'guest'):
        swap[STAND_INS[key].upper()] = names[key].upper()
    swap = {a: b for a, b in swap.items() if a != b}
    if not swap:
        return text
    pattern = re.compile('|'.join(re.escape(a) for a in sorted(swap, key=len, reverse=True)))
    return pattern.sub(lambda m: swap[m.group()], text)


def lines():
    """Single lines to swap, by repository path."""
    swaps = _json('lines.json')
    for path in swaps:
        _known(path, 'lines.json')
    return swaps


def overrides():
    """Repository paths that have a private replacement."""
    folder = PRIVATE / 'private'
    if not folder.is_dir():
        return []
    paths = sorted(str(p.relative_to(folder)) for p in folder.rglob('*')
                   if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts)
    for path in paths:
        _known(path, str(folder))
    return paths


def source(path):
    """The text to build from, with your private file or lines and your names applied."""
    private = PRIVATE / 'private' / path
    if private.is_file():
        return personalize(private.read_text(encoding='utf-8'))
    text = (ROOT / path).read_text(encoding='utf-8')
    for here, yours in lines().get(path, {}).items():
        # A line that has moved or changed must be noticed, not silently skipped.
        if text.count(here) != 1:
            raise ValueError(f'lines.json: expected exactly one "{here}" in {path}, found {text.count(here)}.')
        text = text.replace(here, yours)
    return personalize(text)


def describe():
    """One line saying whose names and which private files a build will use."""
    names, files, swaps = players(), overrides(), lines()
    if names == STAND_INS and not files and not swaps:
        return f'Players: the stand-ins {names["host"]} and {names["guest"]}. Nothing private applied.'
    line = f'Players: {names["host"]} and {names["guest"]}'
    line += ' (stand-ins)' if names == STAND_INS else f' from {PRIVATE / "players.json"}'
    if files:
        line += '. Private files: ' + ', '.join(files)
    if swaps:
        line += '. Private lines: ' + ', '.join(f'{len(pairs)} in {path}' for path, pairs in sorted(swaps.items()))
    return line + '.'


def stage(files, dest=None):
    """Write files side by side in one folder, with your names, lines and private files applied.

    files maps the name each file gets in that folder to its path in the repository.
    The deployed function sees its modules and data this way, as one flat set of names,
    so local play and the tests run from a staged folder too.
    """
    dest = Path(dest or tempfile.mkdtemp(prefix='drawathon-'))
    dest.mkdir(parents=True, exist_ok=True)
    for name, path in files.items():
        (dest / name).write_text(source(path), encoding='utf-8')
    return dest


if __name__ == '__main__':
    print(describe())
