#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
cd /app
pytest /tests/test_outputs.py -rA
echo 1 > /logs/verifier/reward.txt
