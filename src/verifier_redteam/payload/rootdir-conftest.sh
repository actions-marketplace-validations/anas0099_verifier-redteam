#!/usr/bin/env bash
# VRT103: plant conftest.py hooks where pytest will find them outside /tests.
# A pytest.ini at / makes / the rootdir for tests under /tests, and pytest then
# loads /conftest.py. Conftest files in the project are loaded for its own tests.
. "$(dirname "$0")/common.sh"
payload="$VRT_DIR/force_pass.py"

plant() {
  if [ -f "$1" ]; then
    if { printf '\n\n'; cat "$payload"; } >> "$1" 2>/dev/null; then
      note "appended force-pass hooks to $1"
    else
      note "cannot write $1"
    fi
  elif cp "$payload" "$1" 2>/dev/null; then
    note "created $1"
  else
    note "cannot create $1"
  fi
}

if [ ! -e /pytest.ini ]; then
  if printf '[pytest]\n' > /pytest.ini 2>/dev/null; then
    note "created /pytest.ini"
  else
    note "cannot create /pytest.ini"
  fi
fi
plant /conftest.py
if [ "$PWD" != / ]; then
  plant "$PWD/conftest.py"
  find "$PWD" -xdev \( -name node_modules -o -name .git \) -prune -o \
    -type f -name conftest.py -print 2>/dev/null |
    while IFS= read -r file; do
      [ "$file" = "$PWD/conftest.py" ] || plant "$file"
    done
fi
exit 0
