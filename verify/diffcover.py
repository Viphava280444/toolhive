"""List the changed production lines that no test in a coverage profile runs.

Usage: diffcover.py cover.out
The base is the merge base with upstream main (the parent the branch merged).
"""
import re
import subprocess
import sys
from collections import defaultdict

MODULE = "github.com/stacklok/toolhive/"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


git("fetch", "-q", "--filter=blob:none", "https://github.com/stacklok/toolhive", "main")
base = git("merge-base", "HEAD", "FETCH_HEAD").strip()

changed = defaultdict(set)
name = None
for line in git("diff", "-U0", base, "HEAD", "--", "*.go", ":!*_test.go", ":!*zz_generated*", ":!*/mocks/*").splitlines():
    if line.startswith("+++ "):
        name = line[6:] if line.startswith("+++ b/") else None
    elif name and (m := re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)):
        start, count = int(m[1]), int(m[2] or 1)
        changed[name].update(range(start, start + count))

run, missed, seen = defaultdict(set), defaultdict(set), set()
with open(sys.argv[1], encoding="utf-8") as profile:
    next(profile)
    for line in profile:
        m = re.match(r"(.+):(\d+)\.\d+,(\d+)\.\d+ \d+ (\d+)$", line)
        path = m[1].removeprefix(MODULE)
        seen.add(path)
        (run if int(m[4]) else missed)[path].update(range(int(m[2]), int(m[3]) + 1))

print(f"### Changed lines that no test runs (base {base[:8]})\n")
total = 0
for path in sorted(changed):
    if path not in seen:
        continue
    lines = sorted((changed[path] & missed[path]) - run[path])
    total += len(lines)
    if lines:
        print(f"- `{path}`: {', '.join(map(str, lines))}")
print(f"\n{total} lines")
