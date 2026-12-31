# Drawathon

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

A drawing and guessing game for two people on two phones, in two languages. One player draws for 45 seconds while the other guesses, a pair of cats heckle the sketch as it happens, and everyone rates the result. One player plays in English and the other in Thai, and every prompt, joke and button exists in both.

It runs on AWS with no servers to look after: one Lambda function, two API Gateway endpoints and one DynamoDB table, all described by a single CloudFormation template. An idle deployment costs nothing.

<p align="center">
  <img src="docs/images/draw.png" width="260" alt="The artist's phone: the prompt, a timer, a ten-colour palette and a sketch of a snail passing a queue of cars">
  <img src="docs/images/guess.png" width="260" alt="The guesser's phone: the same sketch, a cat's comment and ten answer choices in English and Thai">
  <img src="docs/images/gallery.png" width="260" alt="The end-of-match gallery: two finished drawings with their scores">
</p>
<p align="center"><sub>The artist's phone, the guesser's phone and the end-of-match gallery, from a local match between the two stand-in players. A script drew these sketches for the screenshots.</sub></p>

## Contents

- [How a match works](#how-a-match-works)
- [How it is built](#how-it-is-built)
- [Run it on your own computer](#run-it-on-your-own-computer)
- [Deploy to AWS](#deploy-to-aws)
- [Repository layout](#repository-layout)
- [Tests](#tests)
- [Making it yours](#making-it-yours)
- [Privacy](#privacy)

## How a match works

The source ships with two stand-in players, **Jasper** (English, creates the room) and **Praew** (Thai, joins by invite). You can [swap in your own names](docs/customizing.md) without editing the code.

1. **Room.** The host opens their private link, creates a room and sends the invite link to the other player. A room lasts four hours.
2. **Theme.** Each player privately votes for one of eight themes. Matching votes win; otherwise a coin decides.
3. **Eight rounds.** Players alternate as the artist, four drawings each. Both tap **Ready** before every round.
4. **Draw.** The artist gets a prompt, 45 seconds and a ten-colour palette with an eraser, undo and clear.
5. **Guess.** From second 20 the other player locks in one of ten choices. A correct guess lets them choose the artist's next category.
6. **Replay.** Both watch a ten-second replay of the sketch, erased strokes included, with the cats' commentary in their own language.
7. **Rate.** Both players rate the drawing from 0 to 10, and an AI judge adds a third score. All three go to the artist, up to 30 points a drawing.
8. **Keep.** The gallery lets you download each drawing, or all eight on one sheet. The lowest-scoring one goes into the Hall of Shame.

There are 250 categories of ten prompts each, 2,500 in all, every one written in both languages. Most are short absurd scenes in the spirit of a party game, and some of the decks are adult humour.

**The cats.** Two cats comment live on what is being drawn. They react to shapes, colours, erasing, undo, frantic drawing, long pauses and the last ten seconds, and they never see the prompt, the choices or the guess while the round is running. Tap 😂 on a joke you like; the game favours the voices you laugh at.

## How it is built

```mermaid
flowchart TB
    host["Host's phone"]
    guest["Guest's phone"]
    http["HTTP API"]
    ws["WebSocket API"]
    fn["Lambda function"]
    db[("DynamoDB table")]
    ai["Amazon Bedrock"]
    extra["Optional providers"]

    host -->|"actions and polls"| http
    guest -->|"actions and polls"| http
    host <-.->|"change notices"| ws
    guest <-.->|"change notices"| ws
    http --> fn
    ws <--> fn
    fn <-->|"rooms, history, page, prompts"| db
    fn -->|"judge and commentary"| ai
    fn -.-> extra
```

- **The template is the deployment.** The server is six Python modules with no dependencies beyond the standard library and the AWS SDK that Lambda provides. The build joins them, compresses them and writes them into the CloudFormation template, so there is no bucket, package or pipeline.
- **Code and content cannot drift apart.** A template passed inline is capped at 51,200 bytes, so the page and the 2,500 prompts live in the table as one item named after a hash of its content. The function is told that name, and an update stores the new item before the new code goes live.
- **Two phones, one room, no lost updates.** Every action is a small HTTP request. A room is stored with a version number and written only if that number is still current; a request that loses the race reads the room again and retries. Each phone polls on a short timer and gets an empty reply when nothing has changed. The WebSocket carries no game data: it only tells the other phone that the version has moved, so it asks sooner.
- **Each phone gets only what its player may see.** The server builds a separate view for each player. While a round is running, which of the ten scenes is the answer goes only to the artist's phone, and the locked guess only to the guesser's.
- **AI with a safety net.** The judge renders the stored strokes to an image on the server, asks the model for a score through a tool call and accepts only a whole number from 0 to 10. If it fails twice, the round is scored on the two human ratings. Built-in lines cover the cats whenever the model is slow.
- **Least privilege.** The function's role covers one table, one model, three named parameters and one WebSocket API. It has no permission to write logs.

[docs/architecture.md](docs/architecture.md) walks through a request, a round, the stored items and the trade-offs.

## Run it on your own computer

You need Python 3.13 or newer. Nothing else has to be installed, and nothing leaves your machine.

```bash
make local
```

This starts a small local server and opens the host's view in your browser. Create a room, then use **Open Praew's view** to open the second player in another tab. Keep the terminal window open while you play. On a Mac you can also double-click `scripts/play-local.command`.

Local play has no AI judge, so drawings are scored on the two human ratings alone (20 points a drawing), and the cats use their built-in lines.

## Deploy to AWS

You need an AWS account with the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) signed in, permission to create the resources below, and Python 3.13, `openssl` and `curl`. The AI judge and the live commentary also need access to Amazon Nova 2 Lite in Amazon Bedrock; without it the game runs on built-in lines and human ratings.

```bash
make deploy
```

The script prints the account it will deploy to, builds `build/Drawathon.json`, creates or updates the stack `doubletake-duo` in us-east-1, checks that the page loads and prints your private host link. Bookmark that link and keep it to yourself. To play, open it, choose **Create room** and send the invite link to the other player.

| Resource | What it is for |
| --- | --- |
| DynamoDB table `Rooms` | Rooms, match history and the game's page and prompts. On-demand billing, with expired rooms removed automatically. |
| Lambda function `Game` | The whole server. Python 3.13, 512 MB, 20-second timeout. |
| HTTP API `Drawathon` | Serves the page and takes every action. Throttled to 10 requests a second with a burst of 18. |
| WebSocket API `DrawathonLive` | Tells both phones when something has changed. |
| IAM role | Read and write on that one table, invoke on that one model, read on three named parameters, and send on that one WebSocket API. |

Every resource is billed per use. To update, run `make test` and then `make deploy` again. To remove everything:

```bash
aws cloudformation delete-stack --stack-name doubletake-duo --region us-east-1
```

The [deployment guide](docs/deployment.md) covers each step of the script, its settings, the optional providers (Typhoon and Langfuse), costs and troubleshooting.

## Repository layout

```text
server/       The Lambda function
  game.py       rooms, rounds, scoring, history and the request handler
  content.py    reads the decks and puts together each round's ten answer choices
  keepsakes.py  three extra decks, the lobby greetings and the callbacks
  studio.py     the cats' commentary, verdicts and short memories
  judge.py      renders a sketch and asks the model for a score
  providers.py  the optional providers and the limits on calling them
web/          The single page both players load
  page.html     the game itself
  cats.js       the two cats
  comedy.js     their built-in jokes and the sketch events that trigger them
  exhibition.js the gallery of saved favourites
content/      Prompts and jokes, in English and Thai
scripts/      Build, deploy and local play
  build.py      builds the CloudFormation template
  personal.py   applies your own names and private files at build time
tests/        Run without an AWS account
docs/         Architecture, deployment and customising
experiments/  A separate prototype that is not part of the game
```

`build/` holds build products and is not committed.

`experiments/fastwords/` tries a faster version of the game: prompts of one to three words, each player seeing only their own language, and typed guesses that end the round the moment one is right. It deploys to its own stack and shares nothing with the main game at run time. See [its notes](experiments/fastwords/README.md).

## Tests

```bash
make lint test
```

The tests need Python and Node.js and nothing else: no AWS account, no network and no installed packages. `tests/test_match.py` plays two full matches against the code exactly as it is packed into the template, and the others cover the greetings, the providers and the cats. AWS and the AI services are replaced by stand-ins. The same commands run on every push to `main` and on pull requests, in `.github/workflows/ci.yml`.

`tests/test_exhibition.cjs` drives a real browser and needs [Playwright](https://playwright.dev); it is not part of the usual run.

## Making it yours

Player names, private jokes and single lines can be kept in a folder outside the repository and applied at build time, so a personal deployment never needs personal details in the source. [docs/customizing.md](docs/customizing.md) explains how, and how to edit or add prompt decks.

## Privacy

- **Links are the only login.** The host link carries the host key and the invite link carries a room token. Anyone holding a link can use it, so share the invite only with the person you mean to play with.
- **What the AI services receive.** The judge gets a rendered sketch and the prompt. It is not told who drew it, what was guessed or how the players rated it. The live commentary sees the sketch as it is drawn, but never the prompt, the choices or the guess. After a round, the verdict joke is given the three scores with the two players' first names, and at the end of a match the cats' memory is rewritten from a short summary of it. The lobby greetings and callbacks in `server/keepsakes.py` are never sent to a model.
- **What is stored.** Rooms expire after four hours. The Hall of Shame, the win record and the cats' short memories stay in the table until the host clears them or the stack is deleted. Favourites saved to the exhibition stay in that browser only.
- **No logs.** The function's role cannot write to CloudWatch.
