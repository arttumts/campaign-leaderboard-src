#!/usr/bin/env bash
# Saved state lives as assets of the release "state". The repo is public, so the assets are encrypted
# with the STATE_KEY secret (AES-256, openssl). Files saved before encryption are still read as they are.
#
#   bash .github/state.sh get <asset>   download and decrypt <asset> to ./<asset> (exit 1 if there is none)
#   bash .github/state.sh put <file>    encrypt <file> and upload it as an asset of the same name
set -euo pipefail
cmd="$1"; name="$2"
if [ "$cmd" = get ]; then
  gh release download state --pattern "$name" -O "$name.raw" --clobber 2>/dev/null || exit 1
  if [ "$(head -c 8 "$name.raw")" = "Salted__" ]; then
    [ -n "${STATE_KEY:-}" ] || { echo "$name is encrypted but STATE_KEY is not set"; rm -f "$name.raw"; exit 1; }
    openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:STATE_KEY -in "$name.raw" -out "$name"
    rm -f "$name.raw"
  else
    mv "$name.raw" "$name"
  fi
elif [ "$cmd" = put ]; then
  gh release view state >/dev/null 2>&1 || gh release create state --title "Saved state" --notes "Encrypted cache used by the workflows. Do not delete."
  if [ -n "${STATE_KEY:-}" ]; then
    openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:STATE_KEY -in "$name" -out "$name.enc"
    mv "$name.enc" "$name"
  elif [ "$(gh api "repos/${GITHUB_REPOSITORY}" -q .private)" != "true" ]; then
    echo "STATE_KEY is not set: not saving $name (the repo is public, it would be readable by anyone)"; exit 1
  else
    echo "STATE_KEY is not set: saving $name unencrypted (the repo is private)"
  fi
  gh release upload state "$name" --clobber
else
  echo "usage: state.sh get|put <name>"; exit 2
fi
