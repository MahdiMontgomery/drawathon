#!/bin/bash
# Deletes the Fast Words test stack and its two links. The live Drawathon game is not touched.
set -euo pipefail
export AWS_PAGER="" AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
stack=drawathon-fastwords
read -r -p "Delete the Fast Words test stack ($stack)? Type yes: " answer
if [ "$answer" != yes ]; then echo "Nothing deleted."; exit 0; fi
aws cloudformation delete-stack --stack-name "$stack"
aws cloudformation wait stack-delete-complete --stack-name "$stack"
rm -f "$HOME/.doubletake-duo/fastwords" "$HOME/.doubletake-duo/fastwords-links.txt"
echo "Removed."
