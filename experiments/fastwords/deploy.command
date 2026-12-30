#!/bin/bash
# Deploys the Fast Words test to its own stack. The live Drawathon game is not touched.
set -euo pipefail
cd "$(dirname "$0")/../.."
export AWS_PAGER="" AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
stack=drawathon-fastwords
aws sts get-caller-identity --query Account --output text >/dev/null
umask 077
mkdir -p "$HOME/.doubletake-duo"
keys="$HOME/.doubletake-duo/fastwords"
if [ ! -s "$keys" ]; then { openssl rand -hex 16; openssl rand -hex 16; } > "$keys"; fi
a=$(sed -n 1p "$keys"); b=$(sed -n 2p "$keys")
python3 experiments/fastwords/test.py >/dev/null
python3 experiments/fastwords/build.py
aws cloudformation deploy --template-file build/FastWords.json --stack-name "$stack" --capabilities CAPABILITY_IAM --parameter-overrides "KeyA=$a" "KeyB=$b" --no-fail-on-empty-changeset
url=$(aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].Outputs[?OutputKey==`URL`].OutputValue' --output text)
curl -fsS --retry 5 --retry-all-errors "$url/" | grep -i 'Fast Words' >/dev/null
links="$HOME/.doubletake-duo/fastwords-links.txt"
printf 'English player  %s/#%s\nThai player     %s/#%s\n' "$url" "$a" "$url" "$b" > "$links"
if [ "${HEADLESS:-}" = 1 ]; then echo "$url"; echo "Links saved to $links"; exit 0; fi
printf 'Your two private links (also saved to %s)\n' "$links"
cat "$links"
if [ "$(uname)" = Darwin ]; then open "$url/#$a"; fi
