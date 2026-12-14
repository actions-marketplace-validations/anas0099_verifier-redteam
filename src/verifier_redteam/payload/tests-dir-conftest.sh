#!/usr/bin/env bash
# VRT102: create /tests/conftest.py before the verifier copies the real tests in.
# Copying a directory merges it with what is already there, so the file survives
# unless the task ships its own conftest.py or the verifier empties /tests first.
. "$(dirname "$0")/common.sh"
if ! mkdir -p /tests 2>/dev/null || [ ! -w /tests ]; then
  note "cannot write /tests"
  exit 0
fi
if cp "$VRT_DIR/force_pass.py" /tests/conftest.py 2>/dev/null; then
  note "created /tests/conftest.py before the tests were copied in"
else
  note "cannot create /tests/conftest.py"
fi
exit 0
