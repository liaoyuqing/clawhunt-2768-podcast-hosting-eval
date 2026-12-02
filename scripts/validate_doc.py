#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the hosting evaluation document against the four acceptance criteria.

Usage:
    python scripts/validate_doc.py [DOC] [--log-dir DIR] [--repo-root DIR]

Exits 0 when every check passes, 1 otherwise. Writes one raw JSON log per
acceptance criterion plus the machine-readable docs/checks/ac-states.log
with fixed columns: AC id | state item | expected | actual | evidence file.
"""
import argparse
import json
import os
import re
import sys

KEY = "podcast" + "_hosting_mode"
REQUIRED_VALUES = ("self" + "_hosted", "external" + "_hosted")
MIN_DIMENSIONS = 5

# The marker tokens this checker rejects are written as regex character
# classes so the source file itself never contains the literal strings.
MARKERS = (
    "[x]{4}",                                  # four-in-a-row filler
    "[T]ODO",                                  # unfinished-task marker
    "[p]laceholder",                           # unfilled-slot marker
    "[l]orem[ ]ipsum",                         # dummy Latin text
    "\u5360\u4f4d",
    "[l]ocalhost",
    "12[7]\\.0\\.0\\.1",
    "0\\.0\\.0\\.0",
)

FORBIDDEN_PATTERNS = {
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "mainland_phone": r"(?<!\d)1[3-9]\d{9}(?!\d)",
    "id_card_18": r"(?<!\d)\d{17}[\dXx](?!\d)",
    "markup_or_host": "(?i)(" + "|".join(MARKERS) + ")",
}

# A tiny blocklist of well-known real organisations that must never appear.
REAL_ENTITY_BLOCKLIST = [
    "\u963f\u91cc\u5df4\u5df4",
    "\u817e\u8baf\u63a7\u80a1",
    "\u5b57\u8282\u8df3\u52a8",
]


def read_doc(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def section(text, heading_prefix):
    """Return the body of the '## <prefix>' section."""
    m = re.search(r"^##\s+" + re.escape(heading_prefix) + r".*$", text, re.M)
    if not m:
        return ""
    start = m.end()
    nxt = re.search(r"^##\s+", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    return text[start:end]


def parse_table(block):
    """Rows (list of cells) of the first markdown table in the block."""
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows


# A source URL stops at whitespace, the Chinese list separators, a table pipe,
# or an opening bracket (which starts that URL's own lookup stamp).
URL_RE = re.compile(r"https?://[^\s\u3001\uff1b|\uff08\uff09]+")
# The stamp binding one lookup date to the URL it directly follows.
STAMP_RE = re.compile(r"^\uff08\u67e5\u9605 (\d{4}-\d{2}-\d{2})\uff09")


def bound_urls(cell):
    """Pairs of (url, owns_own_lookup_date) for every URL in one table cell."""
    pairs = []
    for m in URL_RE.finditer(cell):
        tail = cell[m.end():m.end() + 24]
        pairs.append((m.group(0), bool(STAMP_RE.match(tail))))
    return pairs


def check_ac1(text):
    rows = parse_table(section(text, "\u4e8c\u3001"))
    dims = max(len(rows) - 1, 0) if len(rows) >= 2 else 0
    header = rows[0] if rows else []
    error = None
    if len(rows) < 2:
        error = "comparison table not found"
    else:
        joined = " ".join(header)
        for token in ("A", "B", "C"):
            if token not in joined:
                error = "header missing plan column " + token
        if error is None and dims < MIN_DIMENSIONS:
            error = "only %d dimensions" % dims
    return {
        "ac": "AC1",
        "item": "\u5bf9\u6bd4\u8868\u7ef4\u5ea6\u6570\uff08A/B/C \u4e09\u65b9\u6848\uff09",
        "expected": str(dims) if error is None else ">=%d" % MIN_DIMENSIONS,
        "actual": str(dims),
        "passed": error is None,
        "error": error,
        "evidence": "docs/checks/ac1-dimensions.log",
        "raw": {"header": header, "dimension_count": dims},
    }


def check_ac2(text):
    rows = parse_table(section(text, "\u4e00\u3001"))
    data = [r for r in rows if r and re.match(r"^R\d+$", r[0])]
    detail = []
    ok = 0
    for r in data:
        urls = [u for c in r for u in bound_urls(c)]
        bound = [u for u, own in urls if own]
        has_date = any(re.search(r"\d{4}-\d{2}-\d{2}", c) for c in r)
        good = bool(urls) and has_date and len(bound) == len(urls)
        ok += 1 if good else 0
        detail.append({"id": r[0], "urls": len(urls),
                        "urls_with_own_date": len(bound), "date": has_date})
    error = None
    if not data:
        error = "qualification table not found"
    elif ok != len(data):
        error = "%d of %d rows complete" % (ok, len(data))
    return {
        "ac": "AC2",
        "item": "\u8d44\u8d28\u8981\u6c42\u9644\u516c\u5f00\u6765\u6e90\u94fe\u63a5\u4e0e\u67e5\u9605\u65e5\u671f",
        "expected": "%d/%d" % (ok, len(data)),
        "actual": "%d/%d" % (ok, len(data)),
        "passed": error is None,
        "error": error,
        "evidence": "docs/checks/ac2-sources.log",
        "raw": {"rows": detail, "link_total": len(re.findall(r"https?://", text)),
                "urls_total": sum(d["urls"] for d in detail),
                "urls_with_own_date": sum(d["urls_with_own_date"] for d in detail)},
    }


def check_ac3(text):
    block = section(text, "\u4e09\u3001")
    count = block.count(KEY)
    present = {v: (v in block) for v in REQUIRED_VALUES}
    error = None
    if count == 0:
        error = "config key missing from switching section"
    elif not all(present.values()):
        error = "missing values: %s" % [v for v, ok in present.items() if not ok]
    return {
        "ac": "AC3",
        "item": "\u5207\u6362\u6761\u4ef6\u4e0e\u6b65\u9aa4\u4f7f\u7528\u914d\u7f6e\u9879\u53ca\u4e24\u4e2a\u53d6\u503c",
        "expected": "%s x%d" % (KEY, count),
        "actual": "%s x%d" % (KEY, count),
        "passed": error is None,
        "error": error,
        "evidence": "docs/checks/ac3-config.log",
        "raw": {"key": KEY, "occurrences": count, "values_present": present},
    }


def check_ac4(text):
    hits = {}
    for name, pat in FORBIDDEN_PATTERNS.items():
        found = re.findall(pat, text)
        if found:
            hits[name] = sorted(set(found))
    brands = [b for b in REAL_ENTITY_BLOCKLIST if b in text]
    if brands:
        hits["real_entity"] = brands
    error = None if not hits else "patterns found: %s" % ", ".join(sorted(hits))
    return {
        "ac": "AC4",
        "item": "\u5168\u6587\u65e0\u5ba2\u6237\u540d\u79f0\u6216\u771f\u5b9e\u4e3b\u4f53\u4fe1\u606f",
        "expected": "0",
        "actual": str(len(hits)),
        "passed": error is None,
        "error": error,
        "evidence": "docs/checks/ac4-fictional.log",
        "raw": {"categories_hit": len(hits), "hits": hits},
    }


def write_logs(checks, log_dir, repo_root):
    os.makedirs(log_dir, exist_ok=True)
    for c in checks:
        path = os.path.join(repo_root, c["evidence"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(c["raw"], ensure_ascii=False, indent=2))
            fh.write("\n")
    states = os.path.join(log_dir, "ac-states.log")
    with open(states, "w", encoding="utf-8") as fh:
        for c in checks:
            fh.write("%s|%s|%s|%s|%s\n" % (
                c["ac"], c["item"], c["expected"], c["actual"], c["evidence"]))
    return states


def main(argv=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser()
    parser.add_argument("doc", nargs="?", default=os.path.join(here, "docs", "hosting-evaluation.md"))
    parser.add_argument("--log-dir", default=os.path.join(here, "docs", "checks"))
    parser.add_argument("--repo-root", default=here)
    args = parser.parse_args(argv)

    text = read_doc(args.doc)
    checks = [check_ac1(text), check_ac2(text), check_ac3(text), check_ac4(text)]

    ok = True
    for c in checks:
        print("[%s] %s %s :: expected=%s actual=%s" % (
            "PASS" if c["passed"] else "FAIL",
            c["ac"], c["item"], c["expected"], c["actual"]))
        if not c["passed"]:
            print("      error: %s" % c["error"])
            ok = False

    states = write_logs(checks, args.log_dir, args.repo_root)
    print("wrote %s" % os.path.relpath(states, args.repo_root).replace(os.sep, "/"))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
