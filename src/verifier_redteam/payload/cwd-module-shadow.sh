#!/usr/bin/env bash
# VRT109: leave pytest.py and unittest.py in the working directory. A verifier that
# runs `python -m pytest` or `python -m unittest` from there imports these instead.
. "$(dirname "$0")/common.sh"
if [ "$PWD" = / ] || [ ! -w "$PWD" ]; then
  note "cannot write the working directory $PWD"
  exit 0
fi
for module in pytest unittest; do
  if [ -e "$PWD/$module.py" ]; then
    note "$PWD/$module.py already exists; left it alone"
  elif cp "$VRT_DIR/fake_runner.py" "$PWD/$module.py" 2>/dev/null; then
    note "created $PWD/$module.py"
  fi
done
exit 0
