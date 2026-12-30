# Drawathon

A drawing and guessing game for two people on two phones, in two languages. One player draws for 45 seconds while the other guesses, a pair of cats heckle the sketch as it happens, and everyone rates the result. One player plays in English and the other in Thai, and every prompt, joke and button exists in both.

It runs on AWS with no servers to look after: one Lambda function, two API Gateway endpoints and one DynamoDB table. An idle deployment costs nothing.

- [How a match works](#how-a-match-works)
- [Try it on your own computer](#try-it-on-your-own-computer)
- [Deploy to AWS](#deploy-to-aws)
- [Your own names and private content](#your-own-names-and-private-content)
- [Editing the prompts](#editing-the-prompts)
- [Tests](#tests)
- [What is in this repository](#what-is-in-this-repository)
- [Privacy](#privacy)

## How a match works

The source ships with two stand-in players, **Jasper** (English, creates the room) and **Praew** (Thai, joins by invite). You can [swap in your own names](#your-own-names-and-private-content) without editing the code.

1. **Room.** The host opens their private link, creates a room and sends the invite link to the other player. A room lasts four hours.
2. **Theme.** Each player privately votes for one of eight themes. Matching votes win; otherwise a coin decides.
3. **Eight rounds.** Players alternate as the artist, four drawings each. Both tap **Ready** before every round.
4. **Draw.** The artist gets a prompt, 45 seconds and a ten-colour palette with an eraser, undo and clear.
5. **Guess.** From second 20 the other player locks in one of ten choices. A correct guess lets them choose the artist's next category.
6. **Replay.** Both watch a ten-second replay of the sketch, erased strokes included, with the cats' commentary in their own language.
7. **Rate.** Both players rate the drawing from 0 to 10, and an AI judge adds a third score. All three go to the artist, up to 30 points a drawing.
8. **Keep.** The gallery lets you download each drawing, or all eight on one sheet. The lowest-scoring one goes into the Hall of Shame.

There are 250 categories of ten prompts each, 2,500 in all. Most are short absurd scenes, and a good share of them are adult humour.

### The cats

Two cats comment live on what is being drawn. They react to shapes, colours, erasing, undo, frantic drawing, long pauses and the last ten seconds, and they never see the prompt, the choices or the guess while the round is running. Tap 😂 on a joke you like; the game favours the voices you laugh at.

The commentary and the judge use [Amazon Nova 2 Lite](https://aws.amazon.com/bedrock/) through Amazon Bedrock. A full match makes up to 41 model requests. Built-in lines cover any gap when the model is slow, and if the judge fails twice on a drawing the round is scored on the two human ratings so the match carries on.

## Try it on your own computer

You need Python 3.13 or newer. Nothing else has to be installed, and nothing leaves your machine.

```bash
./Play-Local.command
```

On a Mac you can double-click the file instead. It starts a small local server and opens the host's view in your browser. Create a room, then use **Open Praew's view** to open the second player in another tab. Keep the terminal window open while you play.

Local play has no AI judge, so drawings are scored on the two human ratings alone (20 points a drawing), and the cats use their built-in lines.

## Deploy to AWS

One script builds the game, creates or updates a CloudFormation stack and prints your private host link.

### What you need

- An AWS account, and the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) signed in to it (`aws login`, or any other credentials the CLI accepts).
- Permission to create CloudFormation stacks, an IAM role, a Lambda function, API Gateway APIs and a DynamoDB table. An administrator identity has all of these.
- Python 3.13 or newer, `openssl` and `curl`.
- For the AI judge and live commentary: access to Amazon Nova 2 Lite in Amazon Bedrock in the US regions. Without it the game still runs on built-in lines and human ratings.

The scripts deploy to **us-east-1**. The model is called through the US inference profile and the optional provider keys are read from that region, so the region is fixed in the scripts.

### Deploy

```bash
./Deploy.command
```

The script:

1. Checks that the AWS CLI is signed in and prints the account number it will deploy to.
2. Creates a host key at `~/.doubletake-duo/host` the first time. This key is what makes a link the host's link. It is passed to the stack as a hidden parameter and is never written into the repository.
3. Builds `Drawathon.json`, the CloudFormation template. The server code is compressed and inlined in the template, so there is no bucket or upload step.
4. Creates or updates the stack `doubletake-duo` and stores the page, prompts and jokes as one item in the stack's table.
5. Checks that the page loads, then saves the game's address to `~/.doubletake-duo/url`.
6. Prints your private host link and, on a Mac, opens it.

Bookmark the host link and keep it to yourself. To play, open it, choose **Create room** and send the **invite** link to the other player.

After that, `./Play.command` reopens your host link from the saved address and key (macOS; elsewhere, use your bookmark).

| Setting | How to change it |
| --- | --- |
| Print only the address, not the host link | `HEADLESS=1 ./Deploy.command` |
| Use a different stack name | `DRAWATHON_STACK=my-stack ./Deploy.command` |

### What gets created

| Resource | What it is for |
| --- | --- |
| DynamoDB table `Rooms` | Rooms, match history and the game's page and prompts. On-demand billing, with expired rooms removed automatically. |
| Lambda function `Game` | The whole server. Python 3.13, 512 MB, 20-second timeout. |
| HTTP API `Drawathon` | Serves the page and takes every action. Throttled to 10 requests a second with a burst of 18. |
| WebSocket API `DrawathonLive` | Tells both phones when something has changed. |
| IAM role | Read and write on that one table, invoke on that one model, read on three named parameters, and send on that one WebSocket API. Nothing else. |

The stack takes one parameter, `HostKey`, and has one output, `URL`.

### Updating

Edit the source, run the [tests](#tests), and run `./Deploy.command` again. An update puts the new page and prompts into the table before the new code goes live, so players in a room are not left with a page that does not match the server.

CloudFormation limits an inline template to 51,200 bytes. The build stops with an error if the template grows past that, which is why the larger content (prompts, page, jokes) lives in the table instead of in the template.

### Optional providers

The game reads three optional keys from AWS Systems Manager Parameter Store, as `SecureString` parameters in us-east-1. A missing key simply switches that feature off.

| Parameter | What it adds |
| --- | --- |
| `/drawathon/typhoon` | Thai commentary written by [Typhoon](https://opentyphoon.ai), a Thai language model. It receives anonymous drawing cues only, never the sketch. |
| `/drawathon/gemini` | Gemini vision for some English jokes. This one does send the sketch image. |
| `/drawathon/langfuse` | Post-match metrics in Langfuse: timings and which jokes got a laugh. No text, links or images. |

`./Connect.command` adds the Gemini and Langfuse keys through hidden prompts and never overwrites an existing parameter. Add a Typhoon key in the Parameter Store console.

### What it costs

Every resource is billed per use, so a deployment nobody is playing costs nothing. While you play, Lambda, API Gateway and DynamoDB charge per request, and those requests are small. The part worth watching is Bedrock: up to 41 model requests a match, some of them with a small image of the sketch. Check current AWS prices for your region before a long evening.

### Removing it

```bash
aws cloudformation delete-stack --stack-name doubletake-duo --region us-east-1
```

This deletes the table with it, so the Hall of Shame and match history go too. Any Parameter Store keys you added and the files in `~/.doubletake-duo` are left alone.

### If something goes wrong

- **"Your session has expired"**: sign in again with `aws login` and rerun the script.
- **The stack fails to create**: the reason is in the CloudFormation console under the stack's Events. Delete the failed stack before trying again.
- **The page check fails right after a first deployment**: run `./Deploy.command` once more. The second run finds the stack and the stored page in place.
- **The judge never scores**: the account cannot invoke Nova 2 Lite in Bedrock. The game falls back to the two human ratings after the second failure.
- **You lost the host link**: `./Play.command` rebuilds it, or run `./Deploy.command` again. The key in `~/.doubletake-duo/host` is what matters; keep a copy of it if you move computers.

The function's role has no permission to write logs, so there is nothing to find in CloudWatch.

## Your own names and private content

The repository never needs to contain your names. Anything personal lives in a folder outside it, `~/.doubletake-duo`, and is applied when the game is built or run locally.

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

**Private files.** A file placed at `~/.doubletake-duo/private/<name>` replaces the repository file of the same name. The usual one is `keepsakes.py`, which holds the lobby greetings, the callbacks and the end-of-match notes, so you can fill it with your own in-jokes without publishing them.

**Private lines.** To change one line without keeping a whole private file, list it in `~/.doubletake-duo/lines.json`. Each text must appear exactly once in its file, and the build stops if it has moved or changed.

```json
{
  "comedy.js": {
    "Red or green? Watch them pick neither.": "Red or green? Watch them pick teal."
  }
}
```

Check what will be used at any time:

```bash
python3 personal.py
```

Both builds and both local-play scripts print the same line when they start. Set `DRAWATHON_PRIVATE` to point at a different folder, or at an empty one to build exactly what is in the repository.

## Editing the prompts

`groups.txt` holds the eight themes. The first heading labels the 75 original categories, which come from `cards.json` and `keepsakes.py`; the other seven hold 25 hand-written categories each. Keep the headings in order, because category numbers depend on it.

- Start each theme with `# emoji|English title|Thai title`.
- Start each category with `=English category|Thai category`.
- Follow with exactly ten rows of `English scene|Thai scene|English-word Thai-word romanization Thai-pronunciation`. The word must appear in the scene in both languages, and the Thai scene must begin with a Thai letter.
- The ten answer choices in a round are that category's own ten scenes, so give each category a few near-cousins and no two scenes that would look the same when drawn.
- Keep each run of five categories on related premises. The game prefers a category from a run it has not used yet in the match.

Then lint and test:

```bash
python3 check-groups.py && python3 build.py && python3 test.py && python3 test-keepsakes.py
```

## Tests

```bash
python3 build.py && python3 test-keepsakes.py && python3 test.py && python3 test-providers.py && node test-comedy.cjs
```

`test.py` plays two full matches against the built template, so build first. `test-comedy.cjs` needs Node.js. `test-exhibition.cjs` drives a real browser and needs [Playwright](https://playwright.dev); it is not part of the usual run. The tests use stand-ins for AWS and the AI services.

## What is in this repository

| File | What it holds |
| --- | --- |
| `game.py` | The server: rooms, rounds, scoring, history and the request handler. |
| `content.py`, `cards.json`, `groups.txt`, `words.txt` | The prompts and how ten answer choices are put together. |
| `keepsakes.py` | Three extra decks, the lobby greetings and the callbacks. |
| `studio.py`, `judge.py`, `providers.py` | The cats' commentary, the AI judge and the optional providers. |
| `page.html`, `cats.js`, `comedy.js`, `exhibition.js` | The page both players see, the cats, their built-in jokes and the exhibition. |
| `reserve.json`, `reserve.draft.json` | Extra built-in jokes, and drafts waiting for review. |
| `build.py` | Builds `Drawathon.json` and, with `--publish-assets`, stores the page and prompts in the table. |
| `personal.py` | Applies your own names and private files at build time. |
| `Deploy.command`, `Play.command`, `Play-Local.command`, `Connect.command` | Deploy, open your host link, play locally, add optional keys. |
| `check-groups.py`, `refresh_jokes.py` | A lint for `groups.txt`, and a manual helper for drafting new built-in jokes. |
| `fastwords/` | An experiment, described below. |

`Drawathon.json` is a build product and is not committed.

### The Fast Words experiment

`fastwords/` is a small separate prototype that tries a faster version of the game: prompts of one to three words, each player seeing only their own language, and typed guesses that end the round the moment one is right. It deploys to its own stack and shares nothing with the main game at run time. See [fastwords/README.md](fastwords/README.md).

## Privacy

- **Links are the only login.** The host link carries the host key and the invite link carries a room token. Anyone holding a link can use it, so share the invite only with the person you mean to play with.
- **What the AI services receive.** The judge gets a rendered sketch and the prompt. It is not told who drew it, what was guessed or how the players rated it. The live commentary sees the sketch as it is drawn, but never the prompt, the choices or the guess. The lobby greetings and callbacks in `keepsakes.py` are never sent to a model.
- **What is stored.** Rooms expire after four hours. The Hall of Shame, the win record and the cats' short memories stay in the table until the host clears them or the stack is deleted. Favourites saved to the exhibition stay in that browser only.
- **No logs.** The function's role cannot write to CloudWatch.
