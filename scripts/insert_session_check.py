#!/usr/bin/env python3
"""Refresh the shared page-script include on every page.

Every page loads assets/il-session.js through one small include between the
il-session-check markers. Since December 4, 2026 (no ads on ImmiLane) that file
only sends the anonymous page-view count (one beacon per page view to
ImmiLane's own Worker; no IDs, no cookies, no IP storage). The ad-block checks,
the ad-block notice and its switch file (assets/il-config.json) are gone.

This script rewrites the include on every page that already has the markers
and stamps ?v=<first 8 hex of the file's sha1>, so browsers fetch a changed
file at once (static files are browser-cached for 4 hours on immilane.com).
Run it after every edit of assets/il-session.js.

It also removes any leftover ad-block head block (<!-- il-shield --> ...
<!-- /il-shield -->) from every page; no page gets one any more.

Pages without the markers are left alone on purpose: 404.html and
uscis-case-check.html never load the script. To add the include to a new page:
    python3 scripts/insert_session_check.py --add new-page.html

Idempotent. Usage (from anywhere):
    python3 scripts/insert_session_check.py            # rewrite
    python3 scripts/insert_session_check.py --check    # exit 1 if anything is stale
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSET = ROOT / "assets" / "il-session.js"
MARK_START = "<!-- il-session-check -->"
MARK_END = "<!-- /il-session-check -->"
BLOCK_RE = re.compile(re.escape(MARK_START) + r".*?" + re.escape(MARK_END), re.S)
HEAD_START = "<!-- il-shield -->"
HEAD_END = "<!-- /il-shield -->"
HEAD_RE = re.compile(re.escape(HEAD_START) + r".*?" + re.escape(HEAD_END) + r"\n?", re.S)
SKIP_DIRS = {".git", "scripts", "node_modules", "backups"}


def snippet():
    version = hashlib.sha1(ASSET.read_bytes()).hexdigest()[:8]
    return (MARK_START + "\n"
            + '<script src="/assets/il-session.js?v=' + version + '" defer></script>\n'
            + MARK_END)


def pages():
    for path in sorted(ROOT.rglob("*.html")):
        if SKIP_DIRS.isdisjoint(path.relative_to(ROOT).parts):
            yield path


def process(path, block, add, check):
    html = path.read_text(encoding="utf-8")
    found = BLOCK_RE.findall(html)
    if len(found) > 1:
        sys.exit(f"FATAL: {path.relative_to(ROOT)} has {len(found)} il-session-check blocks")
    if found:
        updated = BLOCK_RE.sub(lambda _: block, html)
    elif add:
        idx = html.rfind("</body>")
        if idx == -1:
            sys.exit(f"FATAL: no </body> in {path.relative_to(ROOT)}")
        updated = html[:idx] + block + "\n" + html[idx:]
    else:
        updated = html
    updated = HEAD_RE.sub("", updated)
    if not found and not add and updated == html:
        return "skipped"
    if updated == html:
        return "current"
    if not check:
        path.write_text(updated, encoding="utf-8")
    return "stale" if check else "updated"


def main():
    args = sys.argv[1:]
    check = "--check" in args
    add = set()
    if "--add" in args:
        add = {(ROOT / a).resolve() for a in args[args.index("--add") + 1:] if not a.startswith("--")}
    block = snippet()
    counts = {}
    for path in pages():
        result = process(path, block, path.resolve() in add, check)
        counts[result] = counts.get(result, 0) + 1
        if result == "skipped":
            print(f"no markers, left alone: {path.relative_to(ROOT)}")
    print(block.splitlines()[1])
    print(", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    if check and counts.get("stale"):
        sys.exit(1)


if __name__ == "__main__":
    main()
