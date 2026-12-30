"""Keeps personal details out of the repository.

The source ships with stand-in player names and no private jokes. Your own live in a
folder outside the repository and are applied when the game is built or run locally.

  ~/.doubletake-duo/players.json     the names to use in place of the stand-ins
  ~/.doubletake-duo/lines.json       single lines to swap: {"file": {"text here": "your text"}}
  ~/.doubletake-duo/private/<file>   replaces the repository file of the same name

Set DRAWATHON_PRIVATE to use another folder. With nothing there, the game is built
exactly as the repository has it.

  python3 personal.py            show what is in use
  python3 personal.py --export   write a personalised copy to a temporary folder
"""
import json, os, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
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
TEXT = {'.py', '.js', '.cjs', '.json', '.txt', '.html', '.md', '.command'}


def _json(name):
    file = PRIVATE / name
    return json.loads(file.read_text(encoding='utf-8')) if file.is_file() else {}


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
    return {name: pairs for name, pairs in _json('lines.json').items() if (ROOT / name).is_file()}


def overrides():
    """Repository paths that have a private replacement."""
    folder = PRIVATE / 'private'
    if not folder.is_dir():
        return []
    return sorted(str(p.relative_to(folder)) for p in folder.rglob('*')
                  if p.is_file() and not p.name.startswith('.') and (ROOT / p.relative_to(folder)).is_file())


def source(name):
    """The text to build from, with your private file or lines and your names applied."""
    private = PRIVATE / 'private' / name
    if private.is_file():
        return personalize(private.read_text(encoding='utf-8'))
    text = (ROOT / name).read_text(encoding='utf-8')
    for here, yours in lines().get(name, {}).items():
        # A line that has moved or changed must be noticed, not silently skipped.
        if text.count(here) != 1:
            raise ValueError(f'lines.json: expected exactly one "{here}" in {name}, found {text.count(here)}.')
        text = text.replace(here, yours)
    return personalize(text)


def describe():
    names, files, swaps = players(), overrides(), lines()
    if names == STAND_INS and not files and not swaps:
        return f'Players: the stand-ins {names["host"]} and {names["guest"]}. Nothing private applied.'
    line = f'Players: {names["host"]} and {names["guest"]}'
    line += ' (stand-ins)' if names == STAND_INS else f' from {PRIVATE / "players.json"}'
    if files:
        line += '. Private files: ' + ', '.join(files)
    if swaps:
        line += '. Private lines: ' + ', '.join(f'{len(pairs)} in {name}' for name, pairs in sorted(swaps.items()))
    return line + '.'


def export(dest=None):
    """Write a runnable copy of the game with your names, lines and private files applied."""
    dest = Path(dest or tempfile.mkdtemp(prefix='drawathon-'))
    for path in sorted(ROOT.rglob('*')):
        rel = path.relative_to(ROOT)
        if (not path.is_file() or path.suffix not in TEXT or rel.parts[0].startswith(('.', 'backup-'))
                or '__pycache__' in rel.parts or 'node_modules' in rel.parts):
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(source(str(rel)), encoding='utf-8')
        out.chmod(path.stat().st_mode & 0o777)
    return dest


def workdir():
    """Where to run the game from: this folder, or a personalised copy if anything private applies."""
    return ROOT if players() == STAND_INS and not overrides() and not lines() else export()


if __name__ == '__main__':
    print(describe())
    if '--export' in sys.argv:
        print(export())
