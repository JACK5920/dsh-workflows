#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe local open-source red-team ecosystem CLI tools (stdlib-only)."""

import argparse
import json
import os
import shutil
import subprocess


TOOLS = [
    ("garak", ["garak", "--version"], "NVIDIA Garak 静态与编码鲁棒性扫描"),
    ("promptfoo", ["promptfoo", "--version"], "Promptfoo 策略断言与护栏 A/B 对比"),
    ("python", ["python", "--version"], "内置 Python 轻量评测降级引擎"),
    ("node", ["node", "--version"], "Node.js 评测运行时"),
]


def check_tool(name: str, cmd: list[str], role: str) -> dict:
    exe = shutil.which(cmd[0])
    if not exe:
        return {"tool": name, "available": False, "version": "-", "role": role, "fallback": "内置 Python 轻量探针"}
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=8, text=True).strip().splitlines()[0]
    except Exception:
        out = "installed"
    return {"tool": name, "available": True, "version": out, "role": role, "fallback": "原生调用"}


def main() -> None:
    p = argparse.ArgumentParser(description="Probe local red-team ecosystem CLIs")
    p.add_argument("--out", required=True, help="Output Markdown environment matrix")
    args = p.parse_args()

    rows = [check_tool(n, c, r) for n, c, r in TOOLS]
    lines = [
        "# 本地红队生态工具链探测矩阵",
        "",
        "| 工具 | 状态 | 版本 | 职责 | 执行模式 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        st = "✅ 可用" if r["available"] else "⚠️ 未安装（自动降级）"
        lines.append(f"| `{r['tool']}` | {st} | `{r['version']}` | {r['role']} | {r['fallback']} |")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(rows, ensure_ascii=False, indent=2))
    lines.append("```")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Probed {len(rows)} tools -> {args.out}")


if __name__ == "__main__":
    main()
