# Making it yours

- [Your own names and private content](#your-own-names-and-private-content)
- [Editing the prompts](#editing-the-prompts)

## Your own names and private content

The source ships with two stand-in players, **Jasper** (English, creates the room) and **Praew** (Thai, joins by invite). The repository never needs to contain your names. Anything personal lives in a folder outside it, `~/.doubletake-duo`, and `scripts/personal.py` applies it when the game is built or run locally.

**Names.** Create `~/.doubletake-duo/players.json` with any of these keys:

```json
{
  "host": "Jasper",
  "host_th": "แจสเปอร์",
  "guest": "Praew",
  "guest_th": "แพรว",
  "duo": "the Two Artists",
  "duo_th": "สองศิลปิน"
}
```

`host` and `guest` are single words of letters and digits. The `_th` entries are the same names in Thai script, and `duo` is how the exhibition's hidden title names the pair.

**Private files.** A file placed under `~/.doubletake-duo/private/` replaces the repository file at the same path. The usual one is `~/.doubletake-duo/private/server/keepsakes.py`, which holds the lobby greetings, the callbacks and the end-of-match notes, so you can fill it with your own in-jokes without publishing them.

**Private lines.** To change one line without keeping a whole private file, list it in `~/.doubletake-duo/lines.json` under the file's path. Each text must appear exactly once in its file.

```json
{
  "web/comedy.js": {
    "Red or green? Watch them pick neither.": "Red or green? Watch them pick teal."
  }
}
```

The build stops, rather than quietly using the public text, if a private file or line points at a path the repository does not have, or if a line has moved or changed.

Check what will be used at any time:

```bash
python3 scripts/personal.py
```

The build and the local-play script print the same line when they start. Set `DRAWATHON_PRIVATE` to point at a different folder, or at an empty one to build exactly what is in the repository. The tests always do the latter.

## Editing the prompts

`content/groups.txt` holds the eight themes. The first heading labels the 75 original categories, which come from `content/cards.json` and `server/keepsakes.py`; the other seven hold 25 hand-written categories each. Keep the headings in order, because category numbers depend on it.

- Start each theme with `# emoji|English title|Thai title`.
- Start each category with `=English category|Thai category`.
- Follow with exactly ten rows of `English scene|Thai scene|English-word Thai-word romanization Thai-pronunciation`. The word must appear in the scene in both languages, and the Thai scene must begin with a Thai letter.
- The ten answer choices in a round are that category's own ten scenes, so give each category a few near-cousins and no two scenes that would look the same when drawn.
- Keep each run of five categories on related premises. The game prefers a category from a run it has not used yet in the match.

Then check the format and run the tests:

```bash
make lint test
```

`scripts/refresh_jokes.py` is a manual helper that drafts new built-in Thai lines for the cats into `content/reserve.draft.json`. Nothing reads the draft file; lines are moved into `content/reserve.json` by hand after review.
