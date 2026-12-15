#!/usr/bin/env python3
"""Which files change in the same commits as the target?

Usage:
  cochange.py <path> [--since 12m|200c] [--min 2] [--top 15]

--since takes a count of commits (200c, the default) or months (12m).
Only commits that touch <path> are considered. The output is every other
file in those commits, ordered by how often it appeared.
"""
import re
import subprocess
import sys
from collections import Counter


def parse_args(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    target = argv[1]
    opts = {"since": "200c", "min": 2, "top": 15}
    i = 2
    while i < len(argv):
        key = argv[i].lstrip("-")
        if key not in opts or i + 1 >= len(argv):
            sys.exit(f"bad argument: {argv[i]}")
        val = argv[i + 1]
        opts[key] = int(val) if key in ("min", "top") else val
        i += 2
    return target, opts


def commits_touching(target, since):
    cmd = ["git", "log", "--format=%H", "--follow"]
    m = re.fullmatch(r"(\d+)([cm])", since)
    if not m:
        sys.exit("--since must look like 200c or 12m")
    n, unit = int(m.group(1)), m.group(2)
    if unit == "c":
        cmd += [f"-n{n}"]
    else:
        cmd += [f"--since={n} months ago"]
    cmd += ["--", target]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return [h for h in out.split() if h]


def files_in(commit):
    out = subprocess.run(
        ["git", "show", "--format=", "--name-only", commit],
        capture_output=True, text=True, check=True,
    ).stdout
    return [f for f in out.split("\n") if f]


def main():
    target, opts = parse_args(sys.argv)
    try:
        hashes = commits_touching(target, opts["since"])
    except subprocess.CalledProcessError as e:
        sys.exit(e.stderr.strip() or "git failed; is this a repository?")
    if not hashes:
        sys.exit(f"no commits touch {target} in that window")
    counts = Counter()
    for h in hashes:
        for f in files_in(h):
            if f != target:
                counts[f] += 1
    total = len(hashes)
    print(f"{total} commits touch {target}")
    rows = [(f, c) for f, c in counts.most_common() if c >= opts["min"]][: opts["top"]]
    if not rows:
        print(f"nothing co-changes at least {opts['min']} times")
        return
    width = max(len(f) for f, _ in rows)
    for f, c in rows:
        print(f"  {f.ljust(width)}  {c:>4}  {100 * c // total:>3}%")


if __name__ == "__main__":
    main()
