# Architecture

Drawathon is a drawing and guessing game for two people on two phones, one playing in English and one in Thai. The backend is one AWS Lambda function behind two API Gateway endpoints, one DynamoDB table for all state, and Amazon Bedrock for the AI judge and the cats' commentary. There are no servers, queues, buckets or schedulers, and one generated CloudFormation template creates everything. This document follows a request and a round through the code and records the trade-offs. The [README](../README.md) covers the product and how to deploy it.

```mermaid
flowchart TB
    HOST["Host phone"]
    GUEST["Guest phone"]
    subgraph AWS["AWS account, us-east-1"]
        HTTPAPI["HTTP API"]
        WSAPI["WebSocket API"]
        FN["Lambda function"]
        TABLE[("DynamoDB table")]
        BEDROCK["Amazon Bedrock"]
        SSM["Parameter Store"]
    end
    EXT["Typhoon, Langfuse"]

    HOST -->|"GET page, POST JSON"| HTTPAPI
    GUEST -->|"GET page, POST JSON"| HTTPAPI
    HOST <-.->|"session.resume, state.changed"| WSAPI
    GUEST <-.->|"session.resume, state.changed"| WSAPI
    HTTPAPI --> FN
    WSAPI <-->|"invoke, post to connection"| FN
    FN <-->|"GetItem, PutItem"| TABLE
    FN -->|"Converse"| BEDROCK
    FN -->|"GetParameter"| SSM
    FN -.->|"HTTPS, only with a stored key"| EXT
```

The HTTP API serves the page and takes every action and poll. The WebSocket API carries change notices only. The function runs Python 3.13 with 512 MB and a 20-second timeout, the table holds the rooms, the history, the page and the prompts, Bedrock runs Nova 2 Lite, and Parameter Store holds the optional provider keys.

The server is the six modules in `server/`: `game.py` holds the request handler, the room state machine, storage and the per-player views; `judge.py`, `studio.py` and `providers.py` hold the model calls; `content.py` and `keepsakes.py` build the prompt categories and each round's ten answer choices, mostly from the files in `content/`. The page both players load is in `web/`.

## A request, end to end

`GET /` returns the page. The function assembles it once per container, at import time in `server/game.py`, by inlining the three scripts, the reserve jokes and the WebSocket address into `page.html`, and serves it from memory. Everything else is a `POST` to the same path with a JSON body:

```json
{"op": "pick", "value": 3, "id": "<room id>", "token": "<player token>", "nonce": "<round nonce>", "v": 41}
```

`handler()` in `server/game.py` accepts a POST only if it carries the header `X-Game: 1`, the body is at most 50,000 characters and it parses to a JSON object with a string `token`. Anything else, including a bad id, a wrong token or an expired room, gets `403` and `{}`. The page treats 403 as a dead link and stops.

**Links are the login.** A link ends in `#<id>.<token>`, and the page reads both from the URL fragment (`web/page.html`).

- The host link is `#host.<host key>`. It shows one button, which sends `create`. `run()` compares the token with the `HOST_KEY` environment variable using `secrets.compare_digest`, creates a room with a random 24-character id and two random 48-character player tokens, and returns the id and the host's token, which the page puts in its own address. That is the only use of the host key.
- Every other request names a room and a token. `run()` loads the room and looks the token up in its two-entry `keys` list. The position is the player: 0 is the host (English), 1 is the guest (Thai). A request cannot say which player it is; the token decides, and it also decides which view comes back.
- Until the guest joins, the host's view includes the guest token so the page can build the invite link. Afterwards that field is empty.

| `op` | Sent by | What it does |
| --- | --- | --- |
| `create` | host link | Creates a room. |
| `join`, `poll` | both | `join` is a phone's first request and marks the guest as joined. `poll` returns the view if it has changed. |
| `vote`, `replace`, `ready` | both | Theme vote, re-choosing a category reward the vote made invalid, and ready for the next round. |
| `ink` | artist | Appends stroke events `[t, x, y]` to the round. |
| `pick` | guesser | Locks one of the ten choices. |
| `comment`, `shown` | guesser | Asks for AI commentary lines; records which line the phone displayed. |
| `laugh`, `rate`, `retry` | both | Likes a line, rates the drawing 0 to 10, retries a failed judge call. |
| `category` | guesser | After a correct guess, chooses the artist's next category from three offers. |
| `history`, `entry` | both | Reads the win record and the Hall of Shame. |
| `forget`, `remove` | host only | Clears the cats' memory; removes a Hall of Shame drawing. |
| `metrics` | both | Sends commentary timings at the end of a match (used only with Langfuse). |
| `session.resume` | both, over the WebSocket | Registers the connection for change notices. |

Each lobby and each round has a random `nonce`. `apply()` ignores an action whose nonce is not the current one, so a late tap from the previous round cannot land in the next.

### Polling and push

The page does both, and polling is the part it depends on.

- **Polling.** `sync()` in `web/page.html` sends a `poll` on a timer: every 330 ms while a drawing is in progress (170 ms on the artist's phone while it has strokes to upload), every 500 ms at other times, and every 1.4 s until the guest has joined. It pauses while the tab is hidden or another request is in flight. A poll carries the version `v` the phone already has; if the room is still at that version the server answers `{}`, otherwise it answers with that player's full view.
- **Push.** `connect()` opens a WebSocket and sends one message, `session.resume`, with the room id and token. `socket()` in `server/game.py` checks the token and stores the connection id in the table. After that the socket only carries messages from server to phone. When a POST changes the room, `notify()` posts `{"type":"state.changed","v":…,"phase":…}` to the stored connections. The message contains no game state. A phone that sees a version newer than its own sends an ordinary `poll` at once and receives its view over HTTP.
- **Who is notified.** Most changes notify both phones. A stroke upload notifies only the other phone. `shown`, and `laugh` during a drawing, notify nobody, and neither does `pick`, which does not change the room item at all.
- **Without the socket.** If the socket is closed or was never opened, the timer still polls, so a change arrives within one polling interval instead of straight away. The page retries the connection every 3 seconds. `notify()` makes one attempt with one-second timeouts and ignores failures, so a stale connection cannot fail the request that caused the notice. Local play has no socket and runs on polling alone.

The server has no timer either. Deadlines are timestamps stored in the room, and whichever request arrives first after one has passed performs the transition (`tick()`), judged by the time API Gateway received that request. Steps that call a model (`job()`) are claimed by one request through a conditional write, so the two phones cannot both start the same call. A claim older than 22 seconds, which is longer than the function's 20-second timeout, can be taken over.

## One round

```mermaid
sequenceDiagram
    participant A as Artist phone
    participant G as Guesser phone
    participant S as Lambda
    participant D as DynamoDB
    participant M as Bedrock

    A->>S: ready
    G->>S: ready
    S->>D: save room, phase draw, deadline in 45 s
    S-->>A: view with ten choices and the answer index
    S-->>G: view with ten choices, no answer index

    loop During the 45 s of drawing
        A->>S: ink, new stroke events
        S->>D: save room if version unchanged
        S-->>G: socket notice, then a poll returns the strokes
        G->>S: comment, at most twice, never in the last 10 s
        S->>M: sketch image and cat memory, no target
        S-->>G: candidate lines
    end

    Note over G,S: The guess opens at 20 s
    G->>S: pick
    S->>D: put guess item, only if none exists
    S-->>G: view with the locked pick

    Note over A,S: At 45 s the first request to arrive freezes the round
    S->>D: read guess item, save room, phase prep
    S->>M: replay lines and reveal, from sketch image and target
    S->>D: save room, phase replay, starting 1.4 s later

    Note over A,G: Both phones replay the 45 s of strokes in 10 s
    S->>D: save room, phase rating, 10 s after the replay started

    A->>S: rate
    G->>S: rate
    S->>D: save room, phase judging
    S->>M: judge, sketch image and target, forced score tool
    S->>D: put card item, save room, phase scores
    S-->>A: both ratings and the AI score
    S-->>G: both ratings and the AI score
    S->>M: verdict joke, 0.9 s or more after the scores
    Note over A,G: 2.5 s after the verdict the round moves on
    S->>D: save room, phase ready, category or archive
```

The timings are constants in `new()`, `run()`, `job()` and `tick()` in `server/game.py`. The replay runs at 4.5 times speed in `replay()` in `web/page.html`. After round 8 the `archive` step files the lowest-scoring drawing in the Hall of Shame, updates the win record and asks the model for a new cat memory.

## State and storage

There is one table with one key, `id`. An item written by `save()` has `id`, a version number `v`, a string `data` holding JSON, and sometimes `expires`, the table's TTL attribute. The function only ever calls `GetItem` and `PutItem`, both by exact key: `read()` and `save()` in `server/game.py`, and one rate-gate write in `server/providers.py`.

| Key | What it holds | Expires |
| --- | --- | --- |
| `<24 hex characters>` | One room: the two player tokens, scores, theme, used categories and the current round (phase, deadline, the ten choices, the answer index, strokes, commentary lines, ratings). | 4 hours after creation |
| `guess:<round nonce>` | The guesser's locked pick. | with the room |
| `card:<round nonce>` | One finished drawing: strokes, ratings, AI score, caption. | with the room |
| `budget:<round nonce>` | The round's live-commentary allowance: calls made, time of the last one, and a coarse grid of the sketch at that time. | with the room |
| `ws:<room id><player>` | That player's WebSocket connection id. | with the room |
| `metrics:<room id>:<nonce>:<player>` | A marker so each player's metrics are exported once. | with the room |
| `hall:<match id>` | The lowest-scoring drawing of a finished match. | never, until the host removes it |
| `duo:history` | Win counts, the list of finished matches and the cats' two memory strings. | never |
| `duo:openers:<player>` | A shuffled bag of lobby greetings, so they do not repeat. | never |
| `control:typhoon` | The earliest time the next Typhoon call may start. | an hour after that time |
| `assets:<24 hex characters>` | The page, scripts, prompts and built-in jokes, written by the build. | never |

**Concurrent writes.** Both phones act on the same room item, so every write is conditional. `save()` adds one to `v` and puts the item with the condition `v = <the version it read>`, or `attribute_not_exists(id)` for a new item. Reads are strongly consistent. If the condition fails, `save()` returns `False` and nothing is written. `run()` then reads the room again and applies the request to the fresh copy, up to eight times. If all eight attempts lose, the request fails with a server error; the page shows a connection message and its next poll brings it back in step. The other items follow the same rule with a different response to losing: the first `guess:` write wins and later ones are ignored, a lost `budget:` write means no model call, and the history and greeting updates retry.

Stroke uploads are safe to repeat. The phone sends the index its batch starts at, and `append()` keeps only the events beyond what the server already holds.

**Compression.** When the JSON is longer than 2,500 characters, `save()` stores it as `!` followed by base64 of the gzip-compressed text, and `read()` reverses that when it sees the prefix. The build writes the `assets:` item in the same format.

**Expiry.** A room and the items tied to it carry the room's `expires` time, and DynamoDB removes them some time after it passes. The server does not rely on that timing: `run()` rejects an expired room itself. The role has no delete permission; removing a Hall of Shame entry overwrites it with an empty item whose expiry time is already due.

Without the `TABLE` environment variable the same code keeps items in a dictionary in memory. Local play and the tests run that way.

## Keeping secrets from the wrong phone

The room item holds everything, including the answer and both ratings, so nothing is sent to a phone as stored. `view()` in `server/game.py` builds each response for the player the token identified and copies in only what that player may see in the current phase.

| Phase | Artist's phone | Guesser's phone |
| --- | --- | --- |
| Drawing | The ten choices and `key`, the index of the one to draw. No guess, no commentary lines. | The ten choices, the strokes so far, its own `locked` pick and the commentary lines. No `key`. |
| Preparing and replay | During the replay, the stroke events and the commentary lines in its own language. No `key`, guess or reveal in either phase. | The same. |
| Rating and judging | The answer, the guess, its own rating and whether the other player has rated. The other rating is blanked. | The same. |
| Scores onwards | Both ratings, the AI score and the verdict. | The same, plus the category offers if it guessed correctly. |

Three details make this hold:

- The guess is not in the room item. `pick` writes a separate `guess:` item once, and only the guesser's view reads it during the drawing. The room's version does not change, so the artist's phone is not even told that something happened, and a pick never competes with the artist's stroke uploads for the room's version. `freeze()` copies the guess into the room when time runs out.
- Ratings sit in the room, but `view()` replaces the other player's rating with `None` until the AI score has been recorded. A phone learns that the other player has rated, not what they gave.
- Role checks use the same player index. Only the artist's token can send `ink`, and only the guesser's can send `pick`, `comment` or `shown`.

`tests/test_match.py` plays two full matches and asserts these rules at each step, for example that the guesser's view has no `key` and that a pick leaves the artist's view and the room version unchanged.

## The AI parts

Every Bedrock call uses Amazon Nova 2 Lite through the Converse API, with a short timeout and a single attempt. The room records whether AI is on (`AI_JUDGE=1` in the deployed function, unset in local play).

**The judge** (`server/judge.py`). The judge never sees a screenshot or a score from a browser. `raster()` draws the stroke list the server stored into a 600 by 300 image using only the standard library: each row is a `bytearray` of white pixels, each stroke segment is filled as horizontal spans with rounded ends, and the PNG is assembled by hand from an `IHDR`, a zlib-compressed `IDAT` and an `IEND` chunk. The request holds that image, the text `Target:` with the bilingual answer, and a rubric as the system prompt, at temperature 0. It is not told who drew the sketch, what was guessed or how the players rated it. The model must call a `score` tool whose only field is an integer from 0 to 10, and `parse_score()` accepts nothing else. If the call fails, the round shows a retry button; a second failure scores the round on the two human ratings (`job()` in `server/game.py`).

**Live commentary** (`commentary()` in `server/game.py`, `live()` in `server/studio.py`). Only the guesser's phone asks for it. From the phone the server takes three things: a voice number, a cue number and up to four earlier cue numbers, each range-checked by `safe_options()`. The model receives the rendered sketch, a prompt built from those numbers, and the cats' memory of earlier matches. It is not given the answer, the ten choices, the category or the guess, and any memory line that mentions a word of the answer is removed first. `valid_lines()` then drops any reply that is the wrong language, too long, or contains the English or Thai text of any of the ten choices. Each round allows two calls, at least 6 seconds apart and none in the last 10 seconds, and a call is refused without using the allowance if the sketch has barely changed since the previous one.

**Fallbacks.** `web/comedy.js` always prepares built-in lines first. If the server's answer has not arrived within 2.6 seconds (4 seconds for Thai), or is empty, the phone shows a built-in line. On the server, `prepare()`, `verdict()` and `summarize()` in `server/studio.py` each have a default text for every case, and model text is used only if it passes checks: the replay lines must not mention the answer, and a verdict must contain exactly the expected score digits.

| Call | Per match | What the model is given |
| --- | --- | --- |
| Live commentary | up to 16 | Sketch image, cue numbers, cat memory. |
| Replay lines and reveal | 8 | Final sketch image, the answer, whether the guess was right, the commentary beats. |
| Judge | 8, plus one retry per failed round | Sketch image and the answer. |
| Verdict joke | 8 | The three scores, each labelled with the player's name, and which player drew. |
| Cat memory | 1 | The previous memory, win counts and a summary of the eight drawings: who drew, the answer, the total, whether it was guessed and which lines got a laugh. |

That is 41 requests when no judge call is retried. Four of the live calls are the Typhoon ones described below. The verdict and memory calls are the only ones that name the players, using the stand-in names or whatever names were applied at build time.

**Optional providers** (`server/providers.py`). Each key is a Parameter Store entry under `/drawathon/`. `setting()` reads it when needed and caches the result, including a missing key, for three minutes.

- **Typhoon** (`/drawathon/typhoon`). In rounds where the Thai player guesses, the first of the two commentary calls goes to Typhoon instead of Bedrock. It is text only: the request holds the voice and the cue names, never the sketch. A conditional write to `control:typhoon` keeps calls at least 510 ms apart across all function instances, and holds them off for longer after a failed call. With no key, that first call returns nothing and the phone uses a built-in line.
- **Langfuse** (`/drawathon/langfuse`, a JSON value with a host and two keys). At the end of a match each phone posts up to 32 rows of numbers: voice, cue, round, slot, response time, whether the line got a laugh and where it came from. `metrics()` validates every field and `export_metrics()` forwards them, only to one of three fixed Langfuse hosts. No text, links or images are included.
- **Gemini** (`/drawathon/gemini`). `gemini()` and the wrapper `comment()` exist and are covered by `tests/test_providers.py`, and the role may read the parameter, but `commentary()` does not call them. A deployed game sends nothing to Gemini.

## Build and deploy

`scripts/build.py` writes `build/Drawathon.json`, the CloudFormation template. It is a build product and is not committed.

- **Code.** The six server modules are joined in the order judge, providers, content, keepsakes, studio, game into one source text, compressed with bz2, encoded as base85 and inlined as the function's code behind a two-line loader. The modules that import from the others guard those imports (`if 'raster' not in globals()`), so the same files work as separate modules locally and as one text in Lambda. There are no packaged dependencies: the code uses the standard library and the `boto3` that the Lambda runtime provides.
- **Assets.** The page, its scripts, the prompts and the jokes become one JSON object. Its name is `assets:` plus the first 24 hex characters of the SHA-256 of that content, and the function receives the name in the `CONTENT` environment variable. `--publish-assets` stores the object in the stack's table. The function reads it once per container.
- **Size check.** CloudFormation accepts at most 51,200 bytes for a template passed inline, and the build refuses to write a larger one. At the time of writing the template is about 33 KB and the stored asset item about 185 KB.
- **Private overlay.** `scripts/personal.py` can replace the stand-in names, single lines or whole files with private versions kept outside the repository. The committed source builds as it is.

`scripts/deploy.command` creates the host key on first use (48 hex characters, kept in a file outside the repository), passes it as the `HostKey` stack parameter, deploys, and checks that the page loads. The order of its steps depends on whether the stack exists:

- **Update:** publish the assets, then update the stack. The new code asks for a new asset name, so that item must be in the table before the code goes live. The old code keeps reading the old item, which is untouched because its name is different.
- **First deployment:** create the stack, then publish the assets. The table has to exist before anything can be put in it. Between the two steps the function has no content to load, so a request in that window fails. The script checks the page only after both steps, with retries.

`scripts/play-local.command` runs the same `handler()` behind a small local web server with no table, socket or AI. The Python tests build the game the same way the deploy does, and `tests/test_match.py` runs the packed code taken from the built template. `experiments/fastwords/` is a separate prototype with its own stack; nothing here depends on it.

## Security and privacy by construction

The function's role is built in `template()` in `scripts/build.py`. It has four inline policies and no managed ones.

| Policy | Actions | Resources |
| --- | --- | --- |
| `GameRooms` | `dynamodb:GetItem`, `dynamodb:PutItem` | The `Rooms` table. |
| `DrawathonJudge` | `bedrock:InvokeModel` | The `us.amazon.nova-2-lite-v1:0` inference profile in the stack's account and region, and that model in us-east-1, us-east-2 and us-west-2. |
| `ComedySettings` | `ssm:GetParameter` | The parameters `/drawathon/typhoon`, `/drawathon/gemini` and `/drawathon/langfuse`. |
| `NotifyPlayers` | `execute-api:ManageConnections` | `POST` to connections on the `live` stage of the game's WebSocket API. |

- **No enumeration.** Without `Scan` or `Query` the function can only fetch an item whose exact key it has been given. A room cannot be found without its id, or used without one of its tokens.
- **No logs.** The role has no CloudWatch Logs permission, so the function cannot create a log group or write to one, and the template sets up no access logging on either API. The cost is that a failure in production leaves no log to read.
- **Throttling.** The HTTP API's stage allows 10 requests a second with a burst of 18. The template sets no limit on the WebSocket stage.
- **Tokens stay out of URLs the server sees.** The id and token are in the fragment, which browsers do not send, and travel only in POST bodies and the one WebSocket message. Responses set `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- **Browser limits.** The handler requires the `X-Game` header and the API has no CORS configuration. A page on another origin would have to send a preflight request first, which the handler answers with 403, so the browser does not send the real one. The content security policy allows connections only to the game's own origin and its WebSocket address, and forbids framing.
- **Input checks.** `apply()` and `append()` check the type and range of every value: stroke coordinates, timestamps, counts, and the length and characters of a displayed line. The host key is a `NoEcho` stack parameter.

**What is stored.** A room, its strokes and its cards last four hours. One drawing per finished match and the cats' two memory strings (at most 480 bytes each) stay until the host removes them, and the win counts stay until the stack is deleted. **What is not stored:** accounts, passwords, email addresses, rendered images and logs. The PNG sent to the model is built in memory for each call. Favourites and the cats' voice preferences stay in the browser, in IndexedDB and local storage.

## Design decisions and trade-offs

- **Code inlined in the template, not uploaded to a bucket.** Deploying needs no bucket and no upload step. In return the whole server has to fit, compressed, inside a 51,200-byte template. That rules out packaged libraries; the PNG encoder, for example, is written against the standard library.
- **Page and prompts in DynamoDB, named by content hash.** The large text stays out of the template, and code and content cannot drift apart, because the code asks for the exact content it was built with. Every cold start pays for one extra read and parse, the content must fit DynamoDB's 400 KB item limit, and nothing deletes the items left by earlier deployments.
- **One table, one item per room, optimistic writes.** A room is read and written whole, so there are no joins and no transactions. Every stroke upload rewrites the room item, and a lost race costs a re-read and a retry.
- **Polling, with the socket as a hint.** The game works with no socket, and state travels over one path only. The price is a steady stream of small requests: several a second from the two phones during a drawing round, whether or not anything has changed.
- **No server-side timer.** Rounds advance when a request arrives after a deadline, so there is nothing to schedule. If both phones stop asking, the room stops with them.
- **Links as the only login.** There are no accounts or passwords to store. Anyone holding a link can play as that player until the room expires, and the host link does not expire.
- **Pay-per-request everything.** On-demand DynamoDB, Lambda and API Gateway mean an idle deployment costs nothing. The first request after a quiet spell waits for a cold start that loads and parses the prompts.
- **One stage-wide throttle.** The limit of 10 requests a second applies to the HTTP stage as a whole, which bounds how fast anyone can drive the function. All rooms share it, and one room in a drawing round can itself make several requests a second.
