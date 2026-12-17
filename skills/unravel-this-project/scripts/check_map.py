#!/usr/bin/env python3
"""Check a flows map, or a single-function trace, against the repo it describes.

The file's first heading picks the mode: "# Flows: ..." or "# Function: ...".

Both modes confirm that the fixed layout is there, that every location exists,
that each named call appears near the line given for it, and that the evidence
counts in the header match the hop rows. A flows map must also have a section
with a hop table and a diagram for every traced entry point. A function trace
must also give every input a provenance, a cited example value and an outcome,
and mark the function in its diagram. Both end with an "Issues found while
tracing" section, which may say there were none.

It cannot tell whether a hop is missing, whether an example value is true, or
whether a diagram renders. Read one flow against the code too.
"""

import argparse
import os
import re
import sys

EVIDENCE = ("read", "ran", "inferred", "told")
ISSUES = "issues found while tracing"
FLOWS_HEADINGS = ("entry points", "how this inventory was built", "overview", "open questions", ISSUES)
FUNCTION_HEADINGS = (
    "call sites", "inputs", "path to the function", "inside the function",
    "what happens to each input", "worked example", "diagram", "open questions", ISSUES,
)
FLOW_LABELS = ("Trigger:", "Ends with:", "Side effects", "Exits:")
OUTCOMES = ("changed in place", "copied and changed", "left alone")
LOC = re.compile(r"^(\S+?):(\d+)(?:-(\d+))?$")
TICKED = re.compile(r"`([^`]+)`")
IN_LABEL = re.compile(r"<br\s*/?>\s*([^\"<>]+?):(\d+)(?:-(\d+))?\s*(?=[\"<])")
FLOW_HEAD = re.compile(r"^##\s+(F\d+)\.\s+\S")
SAME_AS = re.compile(r"same as (F\d+) (?:from hop (\d+)|hops (\d+)\s*(?:-|to)\s*(\d+))", re.I)
AS_NAME = re.compile(r"`[^`]+`\s+as\s+`([^`]+)`")
HEADER_COUNTS = re.compile(
    r"^Evidence:\s*(\d+) hops? read,\s*(\d+) ran,\s*(\d+) inferred,\s*(\d+) told", re.I
)
IDENT = re.compile(r"^[A-Za-z_$][\w$-]*$")
NEAR = 2


def cells(line):
    """Split a table row on pipes, leaving pipes inside backticks alone."""
    line = line.strip()
    if not line.startswith("|"):
        return None
    out, buf, ticked = [], [], False
    for ch in line:
        if ch == "`":
            ticked = not ticked
        if ch == "|" and not ticked:
            out.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    out.append("".join(buf).strip())
    return out[1:-1] if len(out) >= 2 else None


def is_rule(row):
    return all(re.fullmatch(r":?-{2,}:?", c) for c in row)


def looks_like_path(path):
    if "://" in path or re.fullmatch(r"[\d.]+", path):
        return False
    return "/" in path or re.search(r"\.[A-Za-z]\w*$", path) is not None


def bare_name(text):
    """`a.b.save()` gives save, `git fetch` gives git, `new Foo()` gives Foo."""
    text = re.sub(r"^(await|new|yield|go|defer)\s+", "", text.strip())
    words = text.split("(")[0].split()
    name = re.split(r"\.|::|->|#", words[0])[-1].strip() if words else ""
    return name if IDENT.match(name) else None


def callee_name(cell):
    found = TICKED.search(cell)
    return bare_name(found.group(1)) if found else None


def parse_loc(cell):
    for found in TICKED.finditer(cell):
        match = LOC.match(found.group(1))
        if match:
            return match.group(1), int(match.group(2)), int(match.group(3)) if match.group(3) else None
    return None


class Checker:
    def __init__(self, root):
        self.root = os.path.realpath(root)
        self.files = {}
        self.problems = []
        self.locations = 0

    def lines_of(self, path):
        if path not in self.files:
            full = os.path.realpath(os.path.join(self.root, path))
            inside = full == self.root or full.startswith(self.root + os.sep)
            if not inside or not os.path.isfile(full):
                self.files[path] = None
            else:
                with open(full, encoding="utf-8", errors="replace") as fh:
                    self.files[path] = fh.read().splitlines()
        return self.files[path]

    def location(self, where, path, start, end, strict):
        lines = self.lines_of(path)
        if lines is None:
            if strict or looks_like_path(path):
                self.problems.append(f"line {where}: no such file: {path}")
            return
        self.locations += 1
        last = end or start
        if start < 1 or last > len(lines) or last < start:
            self.problems.append(
                f"line {where}: {path}:{start}{'-' + str(end) if end else ''} "
                f"is outside the file ({len(lines)} lines)"
            )

    def named(self, where, name, cell, column):
        """A cell holding a location whose nearby lines mention the name as a whole word."""
        if cell in ("-", ""):
            return
        loc = parse_loc(cell)
        if not loc:
            self.problems.append(f"line {where}: {column} is not a `path:line` location: {cell}")
            return
        path, start, end = loc
        lines = self.lines_of(path)
        if lines is None:
            if not looks_like_path(path):  # the general scan stays quiet about these
                self.problems.append(f"line {where}: no such file: {path}")
            return
        if name is None or start < 1 or (end or start) > len(lines):
            return
        lo = max(0, start - 1 - NEAR)
        hi = min(len(lines), (end or start) + NEAR)
        word = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)")
        if not any(word.search(line) for line in lines[lo:hi]):
            self.problems.append(
                f"line {where}: `{name}` is not within {NEAR} lines of {path}:{start} ({column})"
            )


def check(map_path, root):
    with open(map_path, encoding="utf-8") as fh:
        text = fh.read().splitlines()

    first = next((line for line in text if line.startswith("# ")), "")
    function_mode = first.lower().startswith("# function:")
    target_name = bare_name(first.split(":", 1)[1]) if function_mode else None

    chk = Checker(root)
    inventory = {}  # id -> traced?
    sections = {}  # flow id -> facts about the section
    evidence = dict.fromkeys(EVIDENCE, 0)
    bad_evidence = 0
    headings = set()
    header_counts = None
    same_as = []
    fn = {  # facts gathered in function mode
        "target": None, "example": False, "inputs": [], "outcomes": [], "sites": 0,
        "hops": {"path to the function": 0, "inside the function": 0},
        "steps": 0, "diagram": [],
    }
    issues = []
    issues_text = False
    fence = None
    heading = ""
    current = None
    header = None

    for number, raw in enumerate(text, 1):
        stripped = raw.strip()
        low = heading.lower()
        if stripped.startswith("```"):
            if fence is None:
                fence = stripped[3:].strip().lower() or "text"
                if fence == "mermaid" and current:
                    sections[current]["diagram"] = True
            else:
                fence = None
            header = None
            continue
        if fence is not None:
            if fence == "mermaid":
                if function_mode and low == "diagram":
                    fn["diagram"].append(raw)
                for found in IN_LABEL.finditer(raw):
                    end = int(found.group(3)) if found.group(3) else None
                    chk.location(number, found.group(1).strip(), int(found.group(2)), end, strict=True)
                    if current:
                        sections[current]["nodes"] += 1
            continue

        if raw.startswith("### ") and low == ISSUES:
            issues.append({"line": number, "where": False, "labels": set()})
            continue
        if low == ISSUES and issues:
            for label in ("Where:", "When:", "What happens:", "Seen:"):
                if stripped.startswith(label):
                    issues[-1]["labels"].add(label)
                    if label == "Where:" and parse_loc(stripped):
                        issues[-1]["where"] = True
        elif low == ISSUES and stripped and not raw.startswith("#"):
            issues_text = True

        if raw.startswith("## "):
            heading = stripped[3:].strip()
            headings.add(heading.lower())
            header = None
            found = FLOW_HEAD.match(raw)
            current = found.group(1) if found and not function_mode else None
            if current:
                if current in sections:
                    chk.problems.append(f"line {number}: {current} has two sections")
                sections[current] = {"hops": 0, "diagram": False, "nodes": 0, "line": number, "labels": set()}
            continue

        counts = HEADER_COUNTS.match(stripped)
        if counts and header_counts is None:
            header_counts = (number, [int(g) for g in counts.groups()])
        if function_mode and stripped.startswith("Target:") and fn["target"] is None:
            fn["target"] = (number, stripped)
        if function_mode and stripped.startswith("Example:"):
            fn["example"] = True
        if current:
            for label in FLOW_LABELS:
                if stripped.startswith(label):
                    sections[current]["labels"].add(label)

        for found in TICKED.finditer(raw):
            match = LOC.match(found.group(1))
            if match:
                end = int(match.group(3)) if match.group(3) else None
                chk.location(number, match.group(1), int(match.group(2)), end, strict=False)

        row = cells(raw)
        if row is None:
            header = None
            continue
        if header is None:
            header = [c.lower() for c in row]
            continue
        if is_rule(row):
            continue
        if len(row) != len(header):
            chk.problems.append(
                f"line {number}: row has {len(row)} cells, its header has {len(header)} "
                "(a | outside backticks splits a cell)"
            )
            continue
        entry = dict(zip(header, row))

        if not function_mode and low == "entry points" and re.fullmatch(r"F\d+", entry.get("id", "")):
            traced = entry.get("traced", "").lower()
            if traced not in ("yes", "no"):
                chk.problems.append(f"line {number}: Traced must be yes or no for {entry['id']}")
            if entry["id"] in inventory:
                chk.problems.append(f"line {number}: {entry['id']} is listed twice")
            inventory[entry["id"]] = traced == "yes"
            if not parse_loc(entry.get("starts at", "")):
                chk.problems.append(f"line {number}: {entry['id']} has no `path:line` under Starts at")
        elif (current or function_mode) and "called from" in entry and "defined at" in entry:
            if current:
                sections[current]["hops"] += 1
            elif low in fn["hops"]:
                fn["hops"][low] += 1
            word = entry.get("evidence", "").lower()
            if word in evidence:
                evidence[word] += 1
            else:
                bad_evidence += 1
                if bad_evidence == 1:
                    chk.problems.append(f"line {number}: Evidence must be one of {', '.join(EVIDENCE)}")
            call = entry.get("call", "")
            pointer = SAME_AS.search(call)
            if pointer and not function_mode:
                same_as.append((number, pointer.group(1), int(pointer.group(2) or pointer.group(4))))
            name = callee_name(call)
            alias = AS_NAME.search(call)
            landed = bare_name(alias.group(1)) if alias else name
            chk.named(number, name, entry["called from"], "Called from")
            chk.named(number, landed, entry["defined at"], "Defined at")
            if name and entry["defined at"] not in ("-", "") and entry["defined at"] == entry["called from"]:
                chk.problems.append(f"line {number}: Called from and Defined at are the same line for `{name}`")
        elif function_mode and low == "call sites" and "called from" in entry:
            fn["sites"] += 1
            chk.named(number, target_name, entry["called from"], "Called from")
        elif function_mode and low == "inputs" and "input" in entry:
            fn["inputs"].append(entry["input"])
            if not parse_loc(entry.get("comes from", "")):
                chk.problems.append(f"line {number}: input {entry['input']} has no `path:line` under Comes from")
            source = entry.get("value source", "")
            if not parse_loc(source) and not source.lower().startswith("captured"):
                chk.problems.append(
                    f"line {number}: input {entry['input']} has an example value with no source "
                    "(a `path:line`, or text starting 'captured')"
                )
        elif function_mode and low == "what happens to each input" and "input" in entry:
            fn["outcomes"].append(entry["input"])
            if entry.get("outcome", "").lower() not in OUTCOMES:
                chk.problems.append(f"line {number}: Outcome must be one of: {', '.join(OUTCOMES)}")
            if entry.get("outcome", "").lower() != "left alone" and not parse_loc(entry.get("where", "")):
                chk.problems.append(f"line {number}: a changed input needs a `path:line` under Where")
        elif function_mode and low == "worked example" and "before" in entry and "after" in entry:
            fn["steps"] += 1
            if not parse_loc(entry.get("where", "")):
                chk.problems.append(f"line {number}: worked example step has no `path:line` under Where")

    if bad_evidence > 1:
        chk.problems.append(f"{bad_evidence - 1} more row(s) have a bad Evidence word")
    for wanted in FUNCTION_HEADINGS if function_mode else FLOWS_HEADINGS:
        if wanted not in headings:
            chk.problems.append(f"missing section: '## {wanted.capitalize()}'")

    if ISSUES in headings and not issues and not issues_text:
        chk.problems.append(f"'## {ISSUES.capitalize()}' is empty; list the issues or write 'None. ...'")
    for issue in issues:
        missing = [l for l in ("Where:", "When:", "What happens:", "Seen:") if l not in issue["labels"]]
        if missing:
            chk.problems.append(f"line {issue['line']}: issue has no {', '.join(missing)} line")
        elif not issue["where"]:
            chk.problems.append(f"line {issue['line']}: issue's Where line has no `path:line`")

    if function_mode:
        target = parse_loc(fn["target"][1]) if fn["target"] else None
        if not target:
            chk.problems.append("no 'Target: `path:line`' line in the header")
        else:
            if target_name is None:
                chk.problems.append("the first heading must be '# Function: <name>'")
            chk.named(fn["target"][0], target_name, fn["target"][1], "Target")
            marked = any("==>" in line for line in fn["diagram"])
            shown = any(f"{target[0]}:{target[1]}" in line for line in fn["diagram"])
            if not fn["diagram"]:
                chk.problems.append("no mermaid diagram under '## Diagram'")
            elif not (marked and shown):
                chk.problems.append(
                    "the diagram must show the target's location and point at it with a thick arrow (==>)"
                )
        if not fn["example"]:
            chk.problems.append("no 'Example:' line in the header saying where the values came from")
        if not fn["inputs"]:
            chk.problems.append("no rows under '## Inputs'")
        for name in fn["inputs"]:
            if name not in fn["outcomes"]:
                chk.problems.append(f"input {name} has no row under 'What happens to each input'")
        if fn["hops"]["inside the function"] == 0:
            chk.problems.append("no hop table under '## Inside the function'")
        if fn["sites"] and fn["hops"]["path to the function"] == 0:
            chk.problems.append("there are call sites and no hop table under '## Path to the function'")
        if fn["steps"] == 0:
            chk.problems.append("no steps under '## Worked example'")
    else:
        if not inventory:
            chk.problems.append("no entry points found under '## Entry points'")
        for flow, traced in inventory.items():
            if traced and flow not in sections:
                chk.problems.append(f"{flow} is marked traced and has no '## {flow}. ...' section")
            if not traced and flow in sections:
                chk.problems.append(f"{flow} has a section and is marked not traced")
        for flow, info in sections.items():
            at = f"line {info['line']}: {flow}"
            if flow not in inventory:
                chk.problems.append(f"{at} has a section and no row under Entry points")
            if info["hops"] == 0:
                chk.problems.append(f"{at} has no hop table")
            if not info["diagram"]:
                chk.problems.append(f"{at} has no mermaid diagram")
            elif info["nodes"] == 0:
                chk.problems.append(f"{at} has a diagram with no quoted \"name<br/>path:line\" labels")
            for label in FLOW_LABELS:
                if label not in info["labels"]:
                    chk.problems.append(f"{at} has no '{label}' line")
        for number, flow, hop in same_as:
            if flow not in sections or sections[flow]["hops"] < hop:
                chk.problems.append(f"line {number}: 'same as {flow} ...' points at hop {hop}, which is not there")

    actual = [evidence[w] for w in EVIDENCE]
    if header_counts is None:
        chk.problems.append("no 'Evidence: <n> hops read, <n> ran, <n> inferred, <n> told' line in the header")
    elif header_counts[1] != actual:
        chk.problems.append(
            f"line {header_counts[0]}: header evidence counts do not match the hop rows; "
            f"write {actual[0]} hops read, {actual[1]} ran, {actual[2]} inferred, {actual[3]} told"
        )

    hops = f"{sum(actual)} hops (" + ", ".join(f"{evidence[w]} {w}" for w in EVIDENCE) + ")"
    if function_mode:
        summary = (
            f"function {target_name}, {fn['sites']} call sites, {len(fn['inputs'])} inputs, "
            f"{fn['steps']} example steps, {len(issues)} issues, {hops}, {chk.locations} locations checked"
        )
    else:
        traced = sum(1 for t in inventory.values() if t)
        summary = f"{len(inventory)} entry points, {traced} traced, {len(issues)} issues, {hops}, {chk.locations} locations checked"
    return chk.problems, summary


def default_root(map_path):
    folder = os.path.dirname(os.path.realpath(map_path))
    if os.path.basename(folder) == "flows" and os.path.basename(os.path.dirname(folder)) == ".agent-notes":
        return os.path.dirname(os.path.dirname(folder))
    return os.getcwd()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("map", help="path to flows.md or to a <function>.md trace")
    parser.add_argument("--root", help="repo root the locations are relative to (default: the repo holding .agent-notes/, else the current directory)")
    args = parser.parse_args()

    if not os.path.isfile(args.map):
        sys.exit(f"check_map: not a file: {args.map}")
    root = args.root or default_root(args.map)
    if not os.path.isdir(root):
        sys.exit(f"check_map: not a directory: {root}")

    problems, summary = check(args.map, root)
    if problems:
        for problem in problems:
            print(problem)
        print(f"\n{len(problems)} problem(s). {summary}")
        sys.exit(1)
    print(f"ok: {summary}")


if __name__ == "__main__":
    main()
