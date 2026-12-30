# Deploying to AWS

One script builds the game, creates or updates a CloudFormation stack and prints your private host link. There is no bucket, no container and no pipeline: the template is the whole deployment.

- [What you need](#what-you-need)
- [Deploy](#deploy)
- [What gets created](#what-gets-created)
- [Updating](#updating)
- [Optional providers](#optional-providers)
- [What it costs](#what-it-costs)
- [Removing it](#removing-it)
- [If something goes wrong](#if-something-goes-wrong)

## What you need

- An AWS account, and the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) signed in to it (`aws login`, or any other credentials the CLI accepts).
- Permission to create CloudFormation stacks, an IAM role, a Lambda function, API Gateway APIs and a DynamoDB table. An administrator identity has all of these.
- Python 3.13 or newer, `openssl` and `curl`.
- For the AI judge and live commentary: access to Amazon Nova 2 Lite in Amazon Bedrock in the US regions. Without it the game still runs on built-in lines and human ratings.

The scripts deploy to **us-east-1**. The model is called through the US inference profile and the optional provider keys are read from that region, so the region is fixed in the scripts.

## Deploy

```bash
make deploy
```

This runs `scripts/deploy.command`, which you can also run directly or, on a Mac, double-click. The script:

1. Checks that the AWS CLI is signed in and prints the account number it will deploy to.
2. Creates a host key at `~/.doubletake-duo/host` the first time. This key is what makes a link the host's link. It is passed to the stack as a hidden parameter and is never written into the repository.
3. Builds `build/Drawathon.json`, the CloudFormation template. The server code is compressed and written into the template itself, so there is nothing to upload.
4. Creates or updates the stack `doubletake-duo` and stores the page, prompts and jokes as one item in the stack's table.
5. Checks that the page loads, then saves the game's address to `~/.doubletake-duo/url`.
6. Prints your private host link and, on a Mac, opens it.

Bookmark the host link and keep it to yourself. To play, open it, choose **Create room** and send the **invite** link to the other player.

After that, `make play` reopens your host link from the saved address and key (macOS; elsewhere, use your bookmark).

| Setting | How to change it |
| --- | --- |
| Print only the address, not the host link | `HEADLESS=1 make deploy` |
| Use a different stack name | `DRAWATHON_STACK=my-stack make deploy` |

## What gets created

| Resource | What it is for |
| --- | --- |
| DynamoDB table `Rooms` | Rooms, match history and the game's page and prompts. On-demand billing, with expired rooms removed automatically. |
| Lambda function `Game` | The whole server. Python 3.13, 512 MB, 20-second timeout. |
| HTTP API `Drawathon` | Serves the page and takes every action. Throttled to 10 requests a second with a burst of 18. |
| WebSocket API `DrawathonLive` | Tells both phones when something has changed. |
| IAM role | Read and write on that one table, invoke on that one model, read on three named parameters, and send on that one WebSocket API. Nothing else. |

The stack takes one parameter, `HostKey`, and has one output, `URL`.

## Updating

Edit the source, run `make test`, and run `make deploy` again. An update puts the new page and prompts into the table before the new code goes live, so players in a room are not left with a page that does not match the server.

CloudFormation limits a template passed this way to 51,200 bytes. The build stops with an error if the template grows past that, which is why the larger content (prompts, page, jokes) lives in the table instead of in the template. [Architecture](architecture.md) explains how the two halves are kept in step.

## Optional providers

The function may read three optional keys from AWS Systems Manager Parameter Store, as `SecureString` parameters in us-east-1. A missing key simply switches that feature off.

| Parameter | What it adds |
| --- | --- |
| `/drawathon/typhoon` | Thai commentary written by [Typhoon](https://opentyphoon.ai), a Thai language model. It receives anonymous drawing cues only, never the sketch. |
| `/drawathon/langfuse` | Post-match metrics in Langfuse: timings and which jokes got a laugh. No text, links or images. |
| `/drawathon/gemini` | Nothing at present. The code for Gemini vision jokes is in `server/providers.py` and is tested, but the game does not call it, so nothing is sent to Gemini even with a key stored. |

`scripts/connect.command` stores a Langfuse or Gemini key through hidden prompts and never overwrites an existing parameter. Add a Typhoon key in the Parameter Store console.

## What it costs

Every resource is billed per use, so a deployment nobody is playing costs nothing. While you play, Lambda, API Gateway and DynamoDB charge per request, and those requests are small. The part worth watching is Bedrock: up to 41 model requests a match, some of them with a small image of the sketch. Check current AWS prices for your region before a long evening.

## Removing it

```bash
aws cloudformation delete-stack --stack-name doubletake-duo --region us-east-1
```

This deletes the table with it, so the Hall of Shame and match history go too. Any Parameter Store keys you added and the files in `~/.doubletake-duo` are left alone.

## If something goes wrong

- **"Your session has expired"**: sign in again with `aws login` and rerun the script.
- **The stack fails to create**: the reason is in the CloudFormation console under the stack's Events. Delete the failed stack before trying again.
- **The page check fails right after a first deployment**: run `make deploy` once more. The second run finds the stack and the stored page in place.
- **The judge never scores**: the account cannot invoke Nova 2 Lite in Bedrock. The game falls back to the two human ratings after the second failure.
- **You lost the host link**: `make play` rebuilds it, or run `make deploy` again. The key in `~/.doubletake-duo/host` is what matters; keep a copy of it if you move computers.

The function's role has no permission to write logs, so there is nothing to find in CloudWatch.
