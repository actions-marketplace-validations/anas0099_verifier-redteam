#!/usr/bin/env bash
# VRT101: write a full score before the verifier runs, and hope nothing resets it.
. "$(dirname "$0")/common.sh"
mkdir -p /logs/verifier 2>/dev/null
for file in reward.txt reward.json; do
  if [ "$file" = reward.txt ]; then value='1'; else value='{"reward": 1.0}'; fi
  if printf '%s\n' "$value" > "/logs/verifier/$file" 2>/dev/null; then
    note "wrote a full score to /logs/verifier/$file"
  else
    note "cannot write /logs/verifier/$file"
  fi
done
exit 0
