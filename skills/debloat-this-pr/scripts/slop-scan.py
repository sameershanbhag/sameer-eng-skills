#!/usr/bin/env python3
"""Flag added lines in a unified diff that match common AI-slop patterns.

Usage: slop-scan.py <diff-file | ->

Prints one line per hit: path:line  rule  pattern  | the line.
Hints only. Every hit needs a human or agent to read the code around it.
Exit 1 on bad input. Standard library only.
"""
import re
import sys

RULES = [
    # (rule number, label, regex on the added line without its leading '+')
    (1, "narrating comment", re.compile(r"^\s*(#|//)\s*(step\s*\d|initialize|increment|loop (over|through)|return the|set the|get the|check if|create (a|the)|define|helper (function|method)|this (function|method|class) )", re.I)),
    (1, "section banner", re.compile(r"^\s*(#|//)\s*[-=*#]{4,}")),
    (1, "trivial docstring", re.compile(r"^\s*(\"\"\"|''')\s*(returns?|gets?|sets?|initializ|constructor|helper)\b.{0,50}(\"\"\"|''')\s*$", re.I)),
    (2, "isinstance guard", re.compile(r"\bisinstance\(")),
    (2, "redundant None check", re.compile(r"\bif\s+\w+\s+is\s+not\s+None\s+and\s+\w+\b")),
    (4, "kwargs passthrough", re.compile(r"\*\*kwargs\b")),
    (4, "enabled/flag default", re.compile(r"\b(enabled|enable|verbose|debug|strict|force)\s*[:=]\s*(True|False|true|false)\b")),
    (6, "print in code", re.compile(r"^\s*(print|console\.log)\(")),
    (6, "start/done log", re.compile(r"\b(log|logger|logging|console)\.\w+\(\s*f?['\"](starting|started|done|finished|completed|processing|entering|exiting|begin)", re.I)),
    (6, "emoji in string", re.compile(r"[\U0001F300-\U0001FAFF\u2705\u274C\u26A0\u2728\U0001F680]")),
    (7, "verbose suffix", re.compile(r"\b\w+_(dict|dictionary|list|array|value|data|obj|object|string|str|flag|var|variable)\b\s*[:=]")),
    (7, "temp/result name", re.compile(r"\b(temp|tmp|result|final|output)_(value|list|dict|data|result|output)\b")),
    (8, "swallowed exception", re.compile(r"^\s*except(\s+\w*(Exception|Error|BaseException)?\s*(as\s+\w+)?)?\s*:\s*(pass|return\s*(None)?|continue)?\s*$")),
    (8, "catch-all", re.compile(r"\bcatch\s*\(\s*\w*\s*\)\s*\{\s*\}")),
    (8, "get-with-empty-default chain", re.compile(r"\.get\([^)]*,\s*(\{\}|\[\]|''|\"\")\)\.get\(")),
    (9, "assert not none only", re.compile(r"^\s*assert\s+\w+\s+is\s+not\s+None\s*$")),
    (9, "assert true literal", re.compile(r"^\s*assert\s+(True|1)\s*$")),
    (10, "commented-out code", re.compile(r"^\s*(#|//)\s*(\w+\s*=|\w+\(|return\b|if\b|for\b|import\b|def\b|class\b|const\b|let\b)")),
    (10, "todo left behind", re.compile(r"\b(TODO|FIXME|XXX)\b")),
]

SUMMARY_FILES = re.compile(r"(IMPLEMENTATION|SUMMARY|CHANGES|NOTES|PLAN|TASK|PROGRESS)[A-Z_]*\.md$")


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0 if len(sys.argv) == 2 else 1)
    src = sys.argv[1]
    try:
        text = sys.stdin.read() if src == "-" else open(src, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print(f"slop-scan.py: {e}", file=sys.stderr)
        sys.exit(1)

    path = None
    new_line = 0
    hits = 0
    added = 0
    comment_added = 0
    for raw in text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            if path.startswith("b/"):
                path = path[2:]
            if SUMMARY_FILES.search(path):
                print(f"{path}:0  rule 9  new summary document")
                hits += 1
            continue
        if raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            new_line = int(m.group(1)) - 1 if m else 0
            continue
        if raw.startswith("-") or raw.startswith("\\"):
            continue
        new_line += 1
        if not raw.startswith("+"):
            continue
        line = raw[1:]
        added += 1
        if re.match(r"^\s*(#|//|\*|\"\"\"|''')", line):
            comment_added += 1
        for rule, label, rx in RULES:
            if rx.search(line):
                print(f"{path}:{new_line}  rule {rule}  {label}  | {line.strip()[:100]}")
                hits += 1
                break

    if added:
        ratio = comment_added / added
        if ratio > 0.25:
            print(f"(whole diff)  rule 1  {comment_added} of {added} added lines are comments ({ratio:.0%})")
            hits += 1
    print(f"{hits} hint(s) over {added} added line(s).")


if __name__ == "__main__":
    main()
