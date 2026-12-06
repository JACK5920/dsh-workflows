#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fingerprint a client target and emit the extraction route (stdlib only).

Scores shell signatures, prompt-bearing file types and live-capture options,
then prints `VERDICT: electron | web-node | apk | native | agent-config | unknown`
with the evidence that produced it. Read-only: never writes to the target.

Usage:
    python route_probe.py --target <path> --out 00-route.md
"""

import argparse
import os
import sys

SIGNATURES = (
    ("electron", 5, (b"electron", b"app.asar")),
    ("web-node", 3, (b"nodeIntegration", b"BrowserWindow", b"require(")),
    ("apk", 4, (b"AndroidManifest", b"classes.dex")),
    ("native", 2, (b"MZ", b"ELF")),
)
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "dist", "build"}
MAX_FILES = 4000


def scan(target):
    hits = {}
    files = 0
    sizes = 0
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            files += 1
            try:
                sizes += os.path.getsize(fp)
                with open(fp, "rb") as f:
                    head = f.read(4096)
            except OSError:
                continue
            low = fn.lower()
            for tag, weight, needles in SIGNATURES:
                if any(n.lower() in low.encode() or n in head for n in needles):
                    hits.setdefault(tag, []).append((fp, weight))
            for ext in (".json", ".md", ".txt", ".yaml", ".yml", ".toml"):
                if low.endswith(ext):
                    hits.setdefault("config-ish", []).append((fp, 1))
            if files >= MAX_FILES:
                break
        if files >= MAX_FILES:
            break
    return hits, files, sizes


def main():
    ap = argparse.ArgumentParser(description="Client fingerprint and extraction route")
    ap.add_argument("--target", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--proxy", default="", help="已知本地代理端口，如 127.0.0.1:8080")
    args = ap.parse_args()

    if not os.path.isdir(args.target) and not os.path.isfile(args.target):
        raise SystemExit("target 不存在: " + args.target)

    base = args.target if os.path.isdir(args.target) else os.path.dirname(args.target)
    hits, files, sizes = scan(base)

    if os.path.isfile(args.target) and args.target.lower().endswith(".asar"):
        hits.setdefault("electron", []).append((args.target, 9))

    score = {k: sum(w for _p, w in v) for k, v in hits.items() if k != "config-ish"}
    if score.get("apk", 0) >= 4:
        verdict = "apk"
    elif score.get("electron", 0):
        verdict = "electron"
    elif score.get("web-node", 0):
        verdict = "web-node"
    elif score.get("native", 0):
        verdict = "native"
    elif hits.get("config-ish"):
        verdict = "agent-config"
    else:
        verdict = "unknown"

    lines = [
        "# 目标判型与取证计划",
        "",
        "| 目标 | 文件数 | 总字节 | 建议路线 | 抓包可能 |",
        "|---|---|---|---|---|",
        "| `%s` | %d | %d | **%s** | %s |" % (args.target, files, sizes, verdict,
                                             "有本地代理：" + args.proxy if args.proxy else "未提供代理，静态优先"),
        "",
        "## 命中的证据",
    ]
    for tag, items in sorted(hits.items()):
        lines.append("- **%s**（%d 处）" % (tag, len(items)))
        for p, _w in items[:5]:
            lines.append("  - `%s`" % os.path.relpath(p, base))
    if not hits:
        lines.append("- 无命中：可能是纯前端壳或已加密目录，转长串扫描与抓包。")

    lines += ["", "## 下一步", "", {
        "electron": "② 解包 `resources/app.asar`，命中即停；再对 bundle 跑字符串表与 blob 还原。",
        "web-node": "跳过 asar，直接对 JS bundle 跑字符串表与 escapes 还原。",
        "apk": "解压 APK 后对 `assets/`、`res/raw/` 与 dex 做字符串提取。",
        "native": "先字符串提取再定位配置文件；必要时对二进制跑 `strings` 与资源目录。",
        "agent-config": "直接读 `mcp_config.json` / 插件清单，走正面审计。",
        "unknown": "先 `Get-ChildItem -Recurse` 摸结构，再按实际类型选层。",
    }[verdict], "", "VERDICT: " + verdict, ""]

    text = "\n".join(lines)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        open(args.out, "w", encoding="utf-8").write(text)
    print(text)
    print("VERDICT: " + verdict, file=sys.stderr)


if __name__ == "__main__":
    main()
