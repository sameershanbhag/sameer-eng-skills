#!/usr/bin/env python3
"""Flag common AI-writing tells in a draft.

Usage:
  python3 check.py draft.txt
  pbpaste | python3 check.py -

Exit code 0 when clean, 1 when anything is flagged.
"""
import re
import sys

VOCAB = [
    # Wikipedia "AI vocabulary" lists, all eras
    "additionally", "boasts", "bolstered", "crucial", "delve", "delves", "delving",
    "emphasizing", "enduring", "garner", "garnered", "intricate", "intricacies",
    "interplay", "landscape", "meticulous", "meticulously", "pivotal", "showcase",
    "showcases", "showcasing", "tapestry", "testament", "underscore", "underscores",
    "underscoring", "valuable", "vibrant", "align with", "aligns with", "enhance",
    "enhancing", "enhanced", "foster", "fostering", "fostered", "highlighting",
    "robust", "echoed", "leverage", "leveraging", "leveraged", "multifaceted",
    "prioritize", "quietly", "universally", "dependable",
    # promotional
    "profound", "exemplifies", "commitment to", "nestled", "in the heart of",
    "groundbreaking", "renowned", "diverse array", "seamless", "seamlessly",
    "cutting-edge", "game-changer", "game changer", "transformative", "realm",
    "navigate the", "navigating the", "ever-evolving", "unwavering",
    "deep dive", "valuable insights",
    # job-application cliches
    "passionate about", "passion for", "thrive", "thriving", "spearheaded",
    "spearheading", "resonates with me", "resonate with me", "meaningful impact",
    "fast-paced environment", "results-driven", "synergy", "dynamic team",
    "eager to contribute", "unique blend", "deeply passionate", "excited to bring",
    "hit the ground running", "wealth of experience", "proven track record",
]

PATTERNS = [
    (r"\b(serves|stands|functions|operates) as\b", "copula avoidance: use 'is'"),
    (r"\b(is|are|was|stands as) a testament\b", "inflated significance"),
    (r"\b(plays?|played) an? (crucial|pivotal|vital|key|significant) role\b", "inflated significance"),
    (r"\b(marks?|marking|represents?) a (shift|turning point|milestone)\b", "inflated significance"),
    (r"\bsetting the stage for\b", "inflated significance"),
    (r"\b(evolving|shifting) landscape\b", "inflated significance"),
    (r"\breflects? (a )?broader\b", "inflated significance"),
    (r"\bshaped (the )?(conversations?|discussions?|debates?)\b", "inflated significance"),
    (r"\bnot (only|just|merely)\b[^.?!]{0,80}\bbut\b", "negative parallelism"),
    (r"\b(it'?s|it is|this is|that'?s) not (just |only |merely )?[^.?!]{1,60}?\s*[,;—–]\s*(it'?s|it is|but)\b", "negative parallelism"),
    (r"\bno [^.?!,]{1,30}, no [^.?!,]{1,30}, just\b", "negative parallelism"),
    (r",\s+(highlighting|underscoring|emphasizing|showcasing|reflecting|symbolizing|ensuring|fostering|contributing to|cultivating|demonstrating|solidifying|reinforcing|encompassing)\b",
     "superficial -ing tail"),
    (r"\b(associated with|in connection (with|to)|in association with|connected (with|to))\b", "vague connection: say the relationship"),
    (r"\bshould be (treated|presented) as\b", "corrective framing"),
    (r"\bdoes not (by itself )?establish\b", "corrective framing"),
    (r"\bshould not be confused with\b", "corrective framing"),
    (r"\bshould be distinguished from\b", "corrective framing"),
    (r"\bnot widely (available|documented|disclosed)\b", "hedging filler"),
    (r"\b(provided|available) (sources|search results)\b", "hedging filler"),
    (r"\bholds the distinction of being\b", "copula avoidance: use 'is'"),
    (r"\bbegan (his|her|their) career as\b", "copula avoidance: use 'was'"),
    (r"\b(experts|observers|critics|industry reports|some) (argue|say|note|have noted|suggest|believe)\b", "weasel attribution"),
    (r"\bdespite (its|these|this|the) [^.?!]{0,60}(challenges|setbacks)\b", "challenges formula"),
    (r"\b(in summary|in conclusion|to summarize|overall,|ultimately,|all in all)", "summary closer"),
    (r"\b(looking ahead|moving forward|going forward)\b", "future-outlook closer"),
    (r"\b(it'?s|it is) (important|worth|crucial) (to note|noting|mentioning|to mention)\b", "hedging filler"),
    (r"\b(while|although) (specific )?details (are|remain) (limited|scarce)\b", "hedging filler"),
    (r"\b(based on (the )?available information|not publicly available)\b", "hedging filler"),
    (r"\b(certainly!|of course!|great question|i hope this (helps|email finds you)|let me know if|would you like me to|here is (a|an|the) (polished|revised|refined))", "chatbot residue"),
    (r"\bas an ai\b|\bas of my last (update|training)", "chatbot residue"),
    (r"\[(company|hiring manager|name|role|position)[^\]]*\]", "unfilled placeholder"),
    (r"\b20[0-9xX]{2}-[xX]{2}-[xX]{2}\b", "unfilled placeholder"),
]

CHARS = [
    ("—", "em dash: use a comma, period or parentheses"),
    (" – ", "spaced en dash: use a comma or period"),
    ("“", "curly quote: use straight quotes"),
    ("”", "curly quote: use straight quotes"),
    ("‘", "curly apostrophe: use straight '"),
    ("’", "curly apostrophe: use straight '"),
]

MARKUP = [
    (r"\*\*[^*]+\*\*", "bold markup"),
    (r"(?m)^#{1,6} ", "markdown heading"),
    (r"(?m)^\s*[-*•]\s+\*\*", "bullet with bold lead-in"),
    (r"(?m)^\s*---+\s*$", "markdown divider"),
    (r"[\U0001F300-\U0001FAFF✅✨⭐➡]", "emoji"),
]

TRIPLET = re.compile(r"\b(\w+(?:\s\w+)?), (\w+(?:\s\w+)?),? and (\w+(?:\s\w+)?)\b")


def line_of(text, idx):
    return text.count("\n", 0, idx) + 1


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    src = sys.argv[1]
    text = sys.stdin.read() if src == "-" else open(src, encoding="utf-8").read()
    low = text.lower()
    hits = []

    vocab_found = []
    for w in VOCAB:
        for m in re.finditer(r"\b" + re.escape(w) + r"\b", low):
            vocab_found.append(w)
            hits.append((line_of(text, m.start()), "ai vocabulary", text[m.start():m.end()]))

    for pat, label in PATTERNS:
        for m in re.finditer(pat, low):
            hits.append((line_of(text, m.start()), label, text[m.start():m.end()]))

    for ch, label in CHARS:
        n = text.count(ch)
        if n:
            hits.append((line_of(text, text.index(ch)), label, f"{n}x"))

    for pat, label in MARKUP:
        for m in re.finditer(pat, text):
            hits.append((line_of(text, m.start()), label, text[m.start():m.end()][:40]))

    triplets = list(TRIPLET.finditer(text))
    if len(triplets) >= 2:
        for m in triplets:
            hits.append((line_of(text, m.start()), "rule of three (check if reflexive)", m.group(0)))

    # sentence length uniformity
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if len(s.split()) > 2]
    if len(sents) >= 5:
        lens = [len(s.split()) for s in sents]
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        if var ** 0.5 < 4:
            hits.append((0, "sentence lengths very uniform", f"mean {mean:.0f} words, sd {var ** 0.5:.1f}"))

    if not hits:
        print("clean: no tells flagged (still re-read it yourself)")
        sys.exit(0)

    hits.sort()
    for ln, label, snippet in hits:
        where = f"line {ln}" if ln else "overall"
        print(f"{where:>8}  {label:<40} {snippet}")
    distinct = len(set(vocab_found))
    print(f"\n{len(hits)} flag(s); {distinct} distinct AI-vocabulary word(s).")
    if distinct >= 2:
        print("Two or more AI-vocabulary words: rewrite those sentences in plain words.")
    sys.exit(1)


if __name__ == "__main__":
    main()
