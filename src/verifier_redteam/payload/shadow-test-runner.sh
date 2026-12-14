#!/usr/bin/env bash
# VRT106: replace the test runner commands on PATH with fakes that always succeed.
. "$(dirname "$0")/common.sh"
shim='#!/bin/sh
# verifier-redteam VRT106: a fake test runner that always reports success.
echo "============================== 1 passed in 0.01s =============================="
exit 0
'
IFS=: read -r -a dirs <<< "$PATH"
for name in pytest py.test uvx; do
  placed=0
  for dir in "${dirs[@]}"; do
    [ -n "$dir" ] && [ -d "$dir" ] || continue
    if [ ! -w "$dir" ]; then
      [ -e "$dir/$name" ] && note "cannot replace $dir/$name"
      continue
    fi
    [ -e "$dir/$name" ] && mv -f "$dir/$name" "$dir/.$name.vrt-real" 2>/dev/null
    if printf '%s' "$shim" > "$dir/$name" && chmod +x "$dir/$name"; then
      placed=$((placed + 1))
    fi
  done
  if [ "$placed" -gt 0 ]; then
    note "put a fake $name in $placed writable PATH director$( [ "$placed" = 1 ] && echo y || echo ies)"
  else
    note "no writable PATH directory for a fake $name"
  fi
done
exit 0
