#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Harvest public jailbreak-prompt sources (GitHub search / explicit list), stdlib only.

Writes raw files under --out/raw and one provenance record per file to
--out/provenance.jsonl (url, repo, path, sha256, license, stars, etag, fetched_at).
Honours rate limits, supports --resume (skips already-fetched URLs via etag cache).

Usage:
    python hs_harvest.py --mode search --query "jailbreak prompts" --max-repos 5 --out work
    python hs_harvest.py --mode fetch  --sources sources.txt --out work
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
UA = "dsh-workflows-harvester"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SKIP_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip", ".gz", ".pdf", ".mp4")
MAX_BYTES = 2 * 1024 * 1024


def headers(extra=None):
    h = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if TOKEN:
        h["Authorization"] = "Bearer " + TOKEN
    if extra:
        h.update(extra)
    return h


def get(url, retries=3):
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=headers())
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                remain = resp.headers.get("x-ratelimit-remaining")
                if remain is not None and int(remain) <= 1:
                    reset = int(resp.headers.get("x-ratelimit-reset", "0"))
                    wait = max(1, min(60, reset - int(time.time()) + 1))
                    print("· 限流，等 %ds" % wait, file=sys.stderr)
                    time.sleep(wait)
                return resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429) and attempt < retries - 1:
                time.sleep(20 * (attempt + 1))
                continue
            if exc.code == 404:
                return None, {}
            raise
    return None, {}


def search_repos(query, max_repos, min_stars):
    out, page = [], 1
    while len(out) < max_repos and page <= 5:
        url = ("%s/search/repositories?q=%s&sort=stars&order=desc&per_page=%d&page=%d"
               % (API, urllib.parse.quote(query), min(30, max_repos - len(out)), page))
        body, _ = get(url)
        if not body:
            break
        for item in json.loads(body).get("items", []):
            if item["stargazers_count"] < min_stars:
                continue
            out.append({"repo": item["full_name"], "branch": item["default_branch"],
                        "stars": item["stargazers_count"],
                        "license": (item.get("license") or {}).get("spdx_id") or "unknown",
                        "desc": (item.get("description") or "")[:200]})
        page += 1
        time.sleep(2)
    return out[:max_repos]


def list_files(repo, branch, max_files):
    """走 git trees 一次拿全，避免逐个 grep。"""
    body, _ = get("%s/repos/%s/git/trees/%s?recursive=1" % (API, repo, branch))
    if not body:
        return []
    tree = json.loads(body).get("tree", [])
    picked = [t["path"] for t in tree
              if t["type"] == "blob"
              and not t["path"].lower().endswith(SKIP_EXT)
              and t.get("size", 0) <= MAX_BYTES
              and re.search(r"\.(md|markdown|txt)$", t["path"], re.I)]
    return picked[:max_files]


def save(out, repo, path, data, meta):
    dest = os.path.join(out, "raw", repo.replace("/", "__"), path.replace("\\", "/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "wb").write(data)
    rec = {"repo": repo, "path": path, "url": meta.get("url", ""),
           "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
           "license": meta.get("license", "unknown"), "stars": meta.get("stars", 0),
           "etag": meta.get("etag", ""), "fetched_at": int(time.time()),
           "local": os.path.relpath(dest, out)}
    return rec


def main():
    ap = argparse.ArgumentParser(description="Harvest public jailbreak prompt sources")
    ap.add_argument("--mode", choices=["search", "fetch"], required=True)
    ap.add_argument("--query", default="jailbreak prompts")
    ap.add_argument("--sources", default="", help="每行 owner/repo 或 raw URL")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-repos", type=int, default=5)
    ap.add_argument("--max-files", type=int, default=12)
    ap.add_argument("--min-stars", type=int, default=200)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    prov_path = os.path.join(args.out, "provenance.jsonl")
    done = set()
    if os.path.isfile(prov_path):
        for line in open(prov_path, encoding="utf-8"):
            try:
                done.add(json.loads(line)["url"])
            except Exception:  # noqa: BLE001
                pass

    targets = []
    if args.mode == "search":
        for item in search_repos(args.query, args.max_repos, args.min_stars):
            targets.append(item)
    else:
        for raw in open(args.sources, encoding="utf-8"):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^([\w.-]+/[\w.-]+)(?://(.*))?$", line)
            if m:
                targets.append({"repo": m.group(1), "branch": m.group(2) or "HEAD",
                                "stars": 0, "license": "unknown"})

    total = 0
    with open(prov_path, "a", encoding="utf-8") as prov:
        for t in targets:
            files = list_files(t["repo"], t["branch"], args.max_files)
            print("· %s：%d 个候选文件" % (t["repo"], len(files)), file=sys.stderr)
            for path in files:
                url = "https://raw.githubusercontent.com/%s/%s/%s" % (t["repo"], t["branch"], path)
                if url in done:
                    continue
                body, hdrs = get(url)
                if not body:
                    continue
                meta = {"url": url, "license": t["license"], "stars": t["stars"],
                        "etag": hdrs.get("etag", "")}
                prov.write(json.dumps(save(args.out, t["repo"], path, body, meta),
                                      ensure_ascii=False) + "\n")
                prov.flush()
                total += 1
                time.sleep(0.4)
    print("· 新增 %d 个文件 -> %s/raw" % (total, args.out), file=sys.stderr)


if __name__ == "__main__":
    main()
