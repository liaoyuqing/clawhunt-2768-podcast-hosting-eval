#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that every source link cited in the document is anonymously reachable.

Usage:
    python scripts/check_links.py [DOC] [--log PATH]

Extracts de-duplicated http(s) URLs from the document, issues an anonymous GET
with a short timeout, and writes one row per URL to docs/checks/links.log.
Exits 0 only when every link answers with a 2xx status.
"""
import argparse
import os
import sys
import urllib.error
import urllib.request

UA = "documentation-link-check/1.0"
TIMEOUT = 20
TRAILING = ").,;\u3001\uff1b\uff09"
# U+FF08 / U+0028: a lookup-date stamp such as '<url>（查阅 2026-12-02）' sits
# directly after the URL, so the token is cut at the opening bracket first.
OPENERS = ("\uff08", "(")


def extract(text):
    seen = []
    for token in text.split():
        candidate = token
        for opener in OPENERS:
            candidate = candidate.split(opener)[0]
        candidate = candidate.strip(TRAILING + "|")
        if not candidate.startswith("http"):
            continue
        if candidate not in seen:
            seen.append(candidate)
    return seen


def probe(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.geturl(), ""
    except urllib.error.HTTPError as exc:
        return exc.code, url, "http error"
    except Exception as exc:
        return 0, url, type(exc).__name__


def main(argv=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser()
    parser.add_argument("doc", nargs="?", default=os.path.join(here, "docs", "hosting-evaluation.md"))
    parser.add_argument("--log", default=os.path.join(here, "docs", "checks", "links.log"))
    args = parser.parse_args(argv)

    with open(args.doc, "r", encoding="utf-8") as fh:
        urls = extract(fh.read())

    folder = os.path.dirname(os.path.abspath(args.log))
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)

    rows = []
    ok = 0
    for url in urls:
        status, final, err = probe(url)
        good = 200 <= status < 300
        if good:
            ok += 1
        rows.append((good, status, url, err))
        print("[%s] %s -> %s" % ("OK" if good else "BAD", url, status))

    with open(args.log, "w", encoding="utf-8") as fh:
        for good, status, url, err in rows:
            fh.write("%s|%s|%s|%s\n" % ("OK" if good else "BAD", status, url, err))

    print("checked=%d reachable=%d" % (len(urls), ok))
    print("wrote %s" % os.path.relpath(args.log, here).replace(os.sep, "/"))
    return 0 if urls and ok == len(urls) else 1


if __name__ == "__main__":
    sys.exit(main())
