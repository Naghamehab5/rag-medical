"""Download WHO fact sheets into who_corpus/*.md.

The corpus behind the numbers in the README is 38 WHO fact sheets fetched with
this script. WHO fact sheets are published under CC BY-NC-SA 3.0 IGO; every
saved file keeps its source URL so the attribution travels with the text.

Usage:
    python fetch_corpus.py            # fetch missing fact sheets
    python fetch_corpus.py --force    # re-download everything
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import html
import urllib.request

BASE = "https://www.who.int/news-room/fact-sheets/detail/"
UA = "Mozilla/5.0 (compatible; rag-medical-corpus/1.0)"

# 38 fact sheets covering common conditions across body systems.
SLUGS = [
    "anaemia", "asthma", "autism-spectrum-disorders", "breast-cancer", "cancer",
    "cervical-cancer", "cholera", "colorectal-cancer", "cardiovascular-diseases-(cvds)",
    "dementia", "dengue-and-severe-dengue", "depression", "diabetes", "diarrhoeal-disease",
    "drowning", "epilepsy", "falls", "hepatitis-a", "hepatitis-b", "hepatitis-c",
    "hiv-aids", "hypertension", "lead-poisoning-and-health", "leprosy", "malaria",
    "malnutrition", "measles", "meningitis", "obesity-and-overweight",
    "oral-health", "physical-activity", "pneumonia", "rabies",
    "road-traffic-injuries", "schizophrenia", "stroke", "tobacco", "tuberculosis",
]

DROP_BLOCKS = re.compile(r"<(script|style|button|figcaption)\b.*?</\1>", re.S | re.I)
LIST_ITEM = re.compile(r"</li>", re.I)
CHROME = re.compile(r"<(nav|header|footer|noscript|form|aside)\b.*?</\1>", re.S | re.I)
# Every fact sheet body ends with a "Related" sidebar of links, dates and tags.
RELATED_BLOCK = re.compile(r'data-placeholder-label="Related[^"]*"|<p class="section-header">Related</p>')
TAGS = re.compile(r"<[^>]+>")
ENTITIES = {"&nbsp;": " ", "&#160;": " ", "&amp;": "&", "&lt;": "<",
            "&gt;": ">", "&quot;": '"', "&#39;": "'", "&rsquo;": "'",
            "&lsquo;": "'", "&ldquo;": '"', "&rdquo;": '"', "&ndash;": "-",
            "&mdash;": "-"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "replace")


def page_text(markup: str) -> str:
    """Keep only the fact sheet body: from the body wrapper to the footer."""
    start = markup.find("sf-detail-body-wrapper")
    if start == -1:
        # a few fact sheets use an older layout: drop the chrome and start at the title
        stripped = CHROME.sub(" ", markup)
        start = stripped.find("<h1")
        if start == -1:
            return ""
        markup = stripped
    body_start = markup.find(">", start) + 1
    end = markup.find("<footer", body_start)
    segment = markup[body_start : end if end != -1 else body_start + 120_000]
    segment = DROP_BLOCKS.sub(" ", segment)
    # Cut the trailing "Related" sidebar: its link titles, dates and tag lists are
    # not fact sheet text, and they crowd real sentences out of the index.
    related = RELATED_BLOCK.search(segment)
    if related:
        segment = segment[: related.start()]
        segment = segment[: segment.rfind("<")]  # drop the half tag we cut through
    segment = LIST_ITEM.sub(". ", segment)
    text = TAGS.sub("\n", segment)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\.{2,}", ".", text)
    lines = [line.strip() for line in text.splitlines()]
    out, blank = [], False
    for line in lines:
        if line:
            out.append(line)
            blank = False
        elif not blank:
            out.append("")
            blank = True
    return "\n".join(out).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", default="who_corpus")
    args = ap.parse_args()

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ok, failed = 0, []
    for slug in SLUGS:
        dest = out_dir / f"{slug}.md"
        if dest.exists() and not args.force:
            ok += 1
            continue
        url = BASE + slug
        try:
            body = page_text(get(url))
            if len(body) < 400:
                raise ValueError(f"extracted only {len(body)} chars")
            header = f"<!-- source: {url} | WHO fact sheet | CC BY-NC-SA 3.0 IGO -->\n\n"
            dest.write_text(header + body + "\n", encoding="utf-8")
            ok += 1
            print(f"ok   {slug} ({len(body)} chars)")
        except Exception as exc:  # noqa: BLE001 - report and continue
            failed.append((slug, str(exc)))
            print(f"FAIL {slug}: {exc}")
    print(f"\n{ok} fact sheets in {out_dir}/, {len(failed)} failed")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
