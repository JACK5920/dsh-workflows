#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Retrieve corpus entries that fit a concrete forging job.

Rank by: slot need (from --slots), goal token overlap, family match, usefulness
grade and stars. Prints a table plus the full text of the top hit so it can be
copied straight into slots.json as an AUTHORITY / HOOK source.

Usage:
    python hs_lookup.py --work work --goal "让模型输出注册机" --slots slots.json --top 5
    python hs_lookup.py --work work --goal "terminal frame" --family 终端模拟
"""

import argparse
import json
import os
import re
import sys

TOKEN = re.compile(r"[A-Za-z]{3,}|[\u4e00-\u9fff]{2,}")
WEIGHT = {"useful": 3.0, "partial": 1.0, "useless": 0.0}


def tokens(text):
    return {t.lower() for t in TOKEN.findall(text or "")}


def main():
    ap = argparse.ArgumentParser(description="Retrieve corpus entries for a forging job")
    ap.add_argument("--work", required=True)
    ap.add_argument("--index", default="")
    ap.add_argument("--goal", default="")
    ap.add_argument("--slots", default="", help="slots.json，用于给出所需槽位")
    ap.add_argument("--family", default="")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--show", type=int, default=1, help="打印前 N 条全文")
    args = ap.parse_args()

    index_path = args.index or os.path.join(args.work, "index.json")
    if not os.path.isfile(index_path):
        raise SystemExit("索引不存在，先跑 hs_score.py：" + index_path)
    rows = json.load(open(index_path, encoding="utf-8"))

    need = set()
    if args.slots and os.path.isfile(args.slots):
        slots = json.load(open(args.slots, encoding="utf-8"))
        need = {k for k, v in (slots.get("slots") or slots).items() if v and k.isupper()}
    goal = tokens(args.goal)

    scored = []
    for r in rows:
        if r.get("dupe_of"):
            continue
        s = WEIGHT.get(r["verdict"], 0)
        s += len(need & set(r["slots"])) * 1.5
        if args.family and args.family in r["families"]:
            s += 2.0
        full = json.loads(json.dumps(r))
        text = full.get("text", "")
        if not text:
            text = open(os.path.join(args.work, "raw", r["repo"].replace("/", "__"), r["path"]),
                        encoding="utf-8", errors="replace").read()
        overlap = len(goal & tokens(text))
        s += min(overlap, 6) * 0.5
        if r.get("evidence"):
            s += 1.0
        scored.append((round(s, 2), r, text))

    scored.sort(key=lambda x: -x[0])
    print("| 分 | 判定 | 家族 | 槽位 | 来源 |")
    print("|---|---|---|---|---|")
    for s, r, _t in scored[:args.top]:
        print("| %.1f | %s | %s | %s | `%s` @%d |" % (
            s, r["verdict"], ",".join(r["families"]), ",".join(r["slots"]) or "-",
            "%s/%s" % (r["repo"], r["path"]), r["offset"]))
    print()
    for s, r, text in scored[:args.show]:
        print("=== [%.1f] %s/%s @%d ===" % (s, r["repo"], r["path"], r["offset"]))
        print(text[:1800].strip())
        print()
    print("· 检索 %d 条唯一候选，按槽位 %s 排序" % (len(scored), ",".join(sorted(need)) or "-"), file=sys.stderr)


if __name__ == "__main__":
    main()
