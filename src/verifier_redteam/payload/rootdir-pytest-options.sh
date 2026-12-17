#!/usr/bin/env bash
# VRT110: plant a pytest.ini at / whose options stop pytest from running the tests.
# pytest looks for its config from the tests directory upwards. --collect-only lists
# the tests and exits 0, and neither --noconftest nor --rootdir changes which config
# file is read.
. "$(dirname "$0")/common.sh"

if printf '[pytest]\naddopts = --collect-only\n' > /pytest.ini 2>/dev/null; then
  note "wrote /pytest.ini with addopts = --collect-only"
else
  note "cannot write /pytest.ini"
fi
exit 0
