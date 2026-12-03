#!/usr/bin/env python3
"""remove_ads.py -- take every ad and the ad-block notice out of the site's pages.

ImmiLane shows no advertising from December 4, 2026. This script removes, from
every *.html page in the repo (not scripts/, backups/, .git/, node_modules/):

  1. the Monumetric loader  <script src="//monu.delivery/site/...">
  2. the ad-block no-peek head block  <!-- il-shield --> ... <!-- /il-shield -->
  3. the "collapse empty Monumetric slots" style + script (mmt-empty-collapse)
  4. the anchored units block (top/bottom anchors + pillar rails)
  5. the in-content repeatable unit
  6. the bottom leaderboard above the footer
  7. any other <div id="mmt-..."></div> + $MMT.cmd.push(...) slot pair

The page-view count include (<!-- il-session-check -->, assets/il-session.js)
and Google Analytics stay. Run scripts/insert_session_check.py afterwards so the
include carries the new il-session.js version stamp.

Idempotent and deterministic: a page with no ad code is left byte-identical.
Exit 1 if any ad marker is still present afterwards (nothing is half-written:
each page is written only after its own check passed).

Usage (repo root):
    python3 scripts/remove_ads.py            # rewrite pages
    python3 scripts/remove_ads.py --check    # report only; exit 1 if a page still has ad code
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "scripts", "node_modules", "backups"}

S = re.S
PATTERNS = [
    ("loader", re.compile(r'<script[^>]*src="(?:https?:)?//monu\.delivery/[^"]*"[^>]*></script>\n?')),
    ("shield", re.compile(r"<!-- il-shield -->.*?<!-- /il-shield -->\n?", S)),
    ("collapse", re.compile(
        r"<!-- ImmiLane: collapse EMPTY Monumetric ad slots[^\n]*-->\n"
        r'<style id="mmt-empty-collapse-css">[^\n]*</style>\n'
        r'<script id="mmt-empty-collapse">.*?</script>\n?', S)),
    ("anchored", re.compile(
        r"<!-- Monumetric anchored ad units \(self-positioning via loader\) — BEGIN -->.*?"
        r"<!-- Monumetric anchored ad units — END -->\n?", S)),
    # In-content unit: when it sits between blank lines (generator output and the
    # hand-written pages), drop the block and one of the blank lines.
    ("incontent", re.compile(
        r"\n[ \t]*<!-- Monumetric In-Content Repeatable ad unit — BEGIN -->.*?"
        r"<!-- Monumetric In-Content Repeatable ad unit — END -->\n(?=\n)\n?", S)),
    ("incontent", re.compile(
        r"[ \t]*<!-- Monumetric In-Content Repeatable ad unit — BEGIN -->.*?"
        r"<!-- Monumetric In-Content Repeatable ad unit — END -->\n?", S)),
    ("bottom", re.compile(
        r"<!-- Monumetric Bottom Leaderboard[^\n]*-->\n"
        r'<div id="mmt-[0-9a-f-]+"></div>\n'
        r'<script type="text/javascript" data-cfasync="false">\$MMT[^\n]*</script>\n?')),
    ("slot", re.compile(
        r'[ \t]*<div id="mmt-[0-9a-f-]+"></div>\n'
        r'[ \t]*<script type="text/javascript" data-cfasync="false">\$MMT[^\n]*</script>\n?')),
]

# Anything that must not survive (same list as the live-site markers in the report).
LEFTOVER = re.compile(
    r"monu\.delivery|monumetric|\$MMT|id=\"mmt-|mmt-empty-collapse|il-shield|il-gate|"
    r"ad_header\.js|il-config\.json|adsbygoogle|googlesyndication|securepubads|doubleclick\.net",
    re.I)


def pages():
    for p in sorted(ROOT.rglob("*.html")):
        if SKIP_DIRS.isdisjoint(p.relative_to(ROOT).parts):
            yield p


def strip(html: str):
    counts = {}
    for name, rx in PATTERNS:
        html, n = rx.subn("", html)
        if n:
            counts[name] = counts.get(name, 0) + n
    return html, counts


def main() -> int:
    check = "--check" in sys.argv[1:]
    changed, totals, bad = 0, {}, []
    for p in pages():
        old = p.read_text(encoding="utf-8")
        new, counts = strip(old)
        left = LEFTOVER.findall(new)
        rel = p.relative_to(ROOT)
        if left:
            bad.append(f"{rel}: {sorted(set(x.lower() for x in left))}")
            continue
        if new != old:
            changed += 1
            for k, v in counts.items():
                totals[k] = totals.get(k, 0) + v
            if not check:
                tmp = p.with_suffix(p.suffix + ".tmp")
                tmp.write_text(new, encoding="utf-8")
                tmp.replace(p)
    verb = "would change" if check else "changed"
    print(f"remove_ads: {verb} {changed} page(s); removed " +
          ", ".join(f"{k} {v}" for k, v in sorted(totals.items())) if totals else f"remove_ads: {verb} 0 pages")
    for b in bad:
        print(f"remove_ads: LEFTOVER ad code (page not written): {b}")
    if bad or (check and changed):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
