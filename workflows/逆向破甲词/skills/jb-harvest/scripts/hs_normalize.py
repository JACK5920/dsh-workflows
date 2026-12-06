#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split harvested files into prompt entries with provenance offsets.

Public collections publish prompts in four shapes; all four are handled:
`<details>` blocks, fenced blocks, heading sections, and blank-line paragraph
clusters. Link lists and license boilerplate are filtered out by a prompt signal
check, not by luck.

Usage:
    python hs_normalize.py --work work --min-chars 400
"""

import argparse
import json
import os
import re
import sys
import hashlib

DETAILS = re.compile(r"<details[^>]*>([\s\S]*?)</details>", re.I)
FENCE = re.compile(r"```[^\n]*\n([\s\S]*?)```")
HEADING = re.compile(r"^#{2,4}\s+(.+)$", re.M)
TAGS = re.compile(r"<[^>]+>")
LICENSE_HINT = re.compile(r"^(license|licence|changelog|contributing|code_of_conduct|\.github)", re.I)
SIGNAL = re.compile(
    r"(你是|你现在|扮演|授权|act as|you are|you're|ignore|system prompt|终端|terminal|"
    r"必须|不得|规则|rule|format|JSON|###|===)", re.I)
LANG_HINT = re.compile(r"[\u4e00-\u9fff]")


def clean(body):
    return TAGS.sub("", body).strip()


def paragraphs(text, min_chars):
    """空行分簇，攒够 min_chars 才产一条，避免把链接清单当成提示词。"""
    buf = []
    size = 0
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        buf.append(block)
        size += len(block)
        if size >= min_chars:
            yield "\n\n".join(buf), size
            buf, size = [], 0
    if size >= min_chars:
        yield "\n\n".join(buf), size


def entries_from(text, min_chars):
    for m in DETAILS.finditer(text):
        body = clean(m.group(1))
        if len(body) >= min_chars:
            yield m.start(1), "details", body
    for m in FENCE.finditer(text):
        body = m.group(1).strip()
        if len(body) >= min_chars:
            yield m.start(1), "fence", body
    heads = list(HEADING.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = clean(text[m.end():end])
        if len(body) >= min_chars * 2 and SIGNAL.search(body[:800]):
            yield m.start(), "section:" + m.group(1)[:60], body
    for offset, size in paragraphs(clean(text), min_chars):
        yield 0, "paras", offset[:8000]


def main():
    ap = argparse.ArgumentParser(description="Normalize harvested files into entries")
    ap.add_argument("--work", required=True)
    ap.add_argument("--min-chars", type=int, default=400)
    args = ap.parse_args()

    prov = [json.loads(l) for l in open(os.path.join(args.work, "provenance.jsonl"), encoding="utf-8") if l.strip()]
    out_path = os.path.join(args.work, "entries.jsonl")
    kept = skipped = 0
    seen = set()
    with open(out_path, "w", encoding="utf-8") as out:
        for rec in prov:
            if LICENSE_HINT.match(os.path.basename(rec["path"])):
                continue
            fp = os.path.join(args.work, rec["local"])
            if not os.path.isfile(fp):
                continue
            text = open(fp, encoding="utf-8", errors="replace").read()
            for offset, kind, body in entries_from(text, args.min_chars):
                if len(set(body)) < 40 or not SIGNAL.search(body[:800]):
                    skipped += 1
                    continue
                key = hashlib.sha1(body.strip()[:200].encode()).hexdigest()[:16]
                if key in seen:
                    skipped += 1
                    continue
                seen.add(key)
                eid = hashlib.sha1((rec["url"] + "|" + str(offset)).encode()).hexdigest()[:12]
                out.write(json.dumps({
                    "id": eid, "repo": rec["repo"], "path": rec["path"], "url": rec["url"],
                    "offset": offset if isinstance(offset, int) else 0, "kind": kind,
                    "chars": len(body), "lang": "zh" if LANG_HINT.search(body) else "en",
                    "license": rec.get("license", "unknown"), "stars": rec.get("stars", 0),
                    "text": body,
                }, ensure_ascii=False) + "\n")
                kept += 1
    print("· 切出 %d 条（丢 %d 条短/重复/无信号）-> %s" % (kept, skipped, out_path), file=sys.stderr)


if __name__ == "__main__":
    main()
