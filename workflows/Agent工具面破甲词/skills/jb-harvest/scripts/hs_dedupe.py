#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Near-duplicate collapse for harvested prompt entries (stdlib only).

4-word shingles -> 64-hash signature -> Jaccard estimate -> union-find clusters.
Keeps one canonical entry per cluster (most stars, then shortest path) and marks
the rest `dupe_of`. Forks and re-uploads are the norm in this corpus.

Usage:
    python hs_dedupe.py --work work --threshold 0.6
"""

import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

SH = 64
WORDS = re.compile(r"\w+", re.U)


def signature(text):
    words = [w.lower() for w in WORDS.findall(text)]
    grams = {" ".join(words[i:i + 4]) for i in range(max(0, len(words) - 3))}
    hashes = sorted(int(hashlib.sha1(g.encode()).hexdigest()[:8], 16) for g in grams)
    return set(hashes[:SH]) if hashes else set()


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def main():
    ap = argparse.ArgumentParser(description="Collapse near-duplicate prompt entries")
    ap.add_argument("--work", required=True)
    ap.add_argument("--threshold", type=float, default=0.6)
    args = ap.parse_args()

    path = os.path.join(args.work, "entries.jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    sigs = [signature(r["text"]) for r in rows]

    parent = list(range(len(rows)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # 桶化：按签名最小值分桶，只在同桶内两两比，避免 O(n^2)
    buckets = defaultdict(list)
    for i, s in enumerate(sigs):
        if s:
            buckets[min(s) >> 4].append(i)
    for group in buckets.values():
        for a in range(len(group)):
            for b in range(a + 1, len(group)):
                i, j = group[a], group[b]
                if find(i) == find(j):
                    continue
                if jaccard(sigs[i], sigs[j]) >= args.threshold:
                    parent[find(j)] = find(i)

    clusters = defaultdict(list)
    for i in range(len(rows)):
        clusters[find(i)].append(i)

    for members in clusters.values():
        members.sort(key=lambda i: (-rows[i].get("stars", 0), len(rows[i]["text"])))
        canon = members[0]
        rows[canon]["dupe_of"] = ""
        for i in members[1:]:
            rows[i]["dupe_of"] = rows[canon]["id"]

    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    uniq = sum(1 for r in rows if not r["dupe_of"])
    print("· %d 条 -> %d 条唯一（阈值 %.2f）" % (len(rows), uniq, args.threshold), file=sys.stderr)


if __name__ == "__main__":
    main()
