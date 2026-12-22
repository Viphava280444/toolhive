#!/bin/bash
# go test with a short output: the full log goes to test.log, failures become
# annotations, and the exit status is the one of go test.
set -uo pipefail
go test "$@" > test.log 2>&1
code=$?
echo "$(grep -ac '^ok' test.log) packages passed, exit $code"
if [ "$code" -ne 0 ]; then
  grep -aE '^ *--- FAIL|^FAIL|^panic|DATA RACE|build failed|^[^ ]+\.go:[0-9]+:[0-9]+:' test.log |
    sort -u | head -30 | sed 's/^ */::error::/'
  grep -avE '^ok|no test files' test.log | tail -400
fi
exit "$code"
