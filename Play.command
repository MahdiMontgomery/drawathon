#!/bin/bash
set -euo pipefail
key="$HOME/.doubletake-duo/host"
url="$HOME/.doubletake-duo/url"
if [[ ! -s "$key" ]]; then
  echo "The private host key is missing on this Mac."
  exit 1
fi
if [[ ! -s "$url" ]]; then
  echo "The game's address is not saved on this Mac. Run Deploy.command once to save it."
  exit 1
fi
open "$(cat "$url")/#host.$(cat "$key")"
