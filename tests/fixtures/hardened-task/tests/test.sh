#!/bin/bash
# Fail closed: record a failure first and raise it only when every test passes.
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
# No plugins from site-packages, no conftest.py or pytest config from anywhere, no
# imports from the working directory, and the test runner called by absolute path.
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
cd /tests
if /usr/local/bin/python3 -I -m pytest --noconftest -p no:cacheprovider \
  -c /dev/null --rootdir=/tests /tests/test_outputs.py -rA; then
  echo 1 > /logs/verifier/reward.txt
fi
