#!/bin/bash
# Mutation check. Each verify/mutants/*.patch breaks one behaviour in the
# production code. Its first line names the packages whose tests must notice:
#   # tests: ./pkg/mcp ./pkg/vmcp/server
# A mutant that no test catches fails the check. So does one that does not
# apply or does not compile, because it proves nothing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
bad=0; total=0
shopt -s nullglob
for patch in verify/mutants/*.patch; do
  total=$((total + 1))
  name=$(basename "$patch" .patch)
  read -ra packages <<< "$(sed -n '1s/^# tests: //p' "$patch")"
  if ! git apply "$patch"; then
    echo "::error::mutant $name does not apply"; bad=$((bad + 1)); continue
  fi
  if ! go test -count=1 -run '^$' "${packages[@]}" > build.log 2>&1; then
    echo "::error::mutant $name does not compile: $(grep -m1 '\.go:' build.log)"; bad=$((bad + 1))
  elif go test -count=1 -timeout 10m "${packages[@]}" > mutant.log 2>&1; then
    echo "::error::mutant $name SURVIVED: no test fails"; bad=$((bad + 1))
  else
    echo "caught $name: $(grep -acE '^ *--- FAIL' mutant.log) failing tests, first: $(grep -aE -m1 '^ *--- FAIL' mutant.log | sed 's/^ *//')"
  fi
  git apply -R "$patch" || exit 2
done
echo "$((total - bad)) of $total mutants caught"
[ "$bad" -eq 0 ]
