# Fast Words: an experiment

A bare test of one idea for Drawathon: short prompts, typed guesses, and a round that ends the moment the guess is right. It is separate from the main game and shares nothing with it at run time. Delete this folder and its stack once it has answered the question.

## What it does

- One player draws a one-to-three-word prompt, shown in their own language only.
- The other guesses from the first second, with as many tries as they like. A right guess ends the round. Faster scores more, and the points go to one shared team score.
- The artist sees wrong guesses arrive, with a translation when the word is in the deck, and can tap **counts** to accept one the matcher refused.
- Three ways to guess: keyboard, letter tiles, and twelve buttons. **Rotate** gives each input two rounds in a row so both players try it. The table under the Ready button shows rounds, solved and average time for each.
- No cats, no AI, no gallery. One permanent room with a private link for each player.

## Run it

- **On one computer:** `./experiments/fastwords/play-local.command`. It opens the English player's view and prints the link for the Thai player's view.
- **On AWS:** `./experiments/fastwords/deploy.command`. It needs the AWS CLI signed in, as described in the [deployment guide](../../docs/deployment.md). It creates a separate stack named `drawathon-fastwords` in us-east-1 and saves both private links to `~/.doubletake-duo/fastwords-links.txt`.
- **Remove it:** `./experiments/fastwords/remove.command` deletes the stack and the saved links.

The stack is one Lambda function, one HTTP API and one DynamoDB table, all billed per request. The two links are the only login, so share each one only with the player it belongs to.

The player names come from the same place as the main game's. See [Making it yours](../../docs/customizing.md).

## Files

- `words.txt` holds the 150 prompts in ten packs. A line is `english;other accepted answers|thai;other accepted answers|romanization|thai-sound`. The first entry of each list is the one shown.
- `server.py` is the whole game and the answer matcher. `page.html` is the phone page. `test.py` checks both. `build.py` writes `build/FastWords.json` at the top of the repository, the stack template, which is a build product and is not committed.
