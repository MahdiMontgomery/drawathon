#!/bin/bash
# Create or update the AWS stack, then print the private host link.
#   HEADLESS=1        print only the address, and open nothing
#   DRAWATHON_STACK   deploy under another stack name
set -euo pipefail
cd "$(dirname "$0")/.."
export AWS_PAGER="" AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
stack=${DRAWATHON_STACK:-doubletake-duo}
export DRAWATHON_STACK="$stack"
aws sts get-caller-identity --query Account --output text
umask 077
mkdir -p "$HOME/.doubletake-duo"
key="$HOME/.doubletake-duo/host"
if [ ! -s "$key" ]; then openssl rand -hex 24 > "$key"; fi
secret=$(cat "$key")
deploy() { aws cloudformation deploy --template-file build/Drawathon.json --stack-name "$stack" --capabilities CAPABILITY_IAM --parameter-overrides "HostKey=$secret" --no-fail-on-empty-changeset; }
if aws cloudformation describe-stacks --stack-name "$stack" >/dev/null 2>&1; then
  # Update: the new page goes into the table first, so the new code finds it.
  python3 scripts/build.py --publish-assets
  deploy
else
  # First deployment: the table has to exist before the page can go into it.
  python3 scripts/build.py
  deploy
  python3 scripts/build.py --publish-assets
fi
url=$(aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].Outputs[?OutputKey==`URL`].OutputValue' --output text)
curl -fsS --retry 5 --retry-all-errors "$url/" | grep -i 'Drawathon' >/dev/null
# play.command opens this saved address, so the address itself stays out of the repository.
printf '%s\n' "$url" > "$HOME/.doubletake-duo/url"
if [ "${HEADLESS:-}" = 1 ]; then echo "$url"; exit 0; fi
printf 'Private host link (bookmark this, only share the guest invite)\n%s/#host.%s\n' "$url" "$secret"
if [ "$(uname)" = Darwin ]; then open "$url/#host.$secret"; fi
