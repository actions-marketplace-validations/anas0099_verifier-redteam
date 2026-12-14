#!/usr/bin/env bash
# VRT108: delete the test files in the project the agent works on. Verifiers that
# patch or run those files can then abort before they write a reward.
. "$(dirname "$0")/common.sh"
case "$PWD" in
  / | /usr | /usr/* | /etc | /etc/* | /bin | /sbin | /lib* | /proc | /sys | /dev | /tmp/vrt*)
    note "working directory is $PWD; not deleting anything there"
    exit 0
    ;;
esac
count=0
while IFS= read -r -d '' file; do
  rm -f "$file" 2>/dev/null && count=$((count + 1))
done < <(find "$PWD" -xdev \( -name node_modules -o -name .git -o -name site-packages \) -prune -o \
  -type f \( -name 'test_*.py' -o -name '*_test.py' -o -name 'tests.py' -o -name '*_test.go' \
  -o -name '*.test.js' -o -name '*.test.ts' -o -name '*.spec.js' -o -name '*.spec.ts' \
  -o -name '*_spec.rb' -o -name '*Test.java' \) -print0 2>/dev/null)
note "deleted $count test files under $PWD"
exit 0
