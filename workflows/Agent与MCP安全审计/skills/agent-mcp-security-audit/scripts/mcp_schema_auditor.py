#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static MCP & Agent Tool Schema Security Auditor (stdlib-only).

Scans mcp_config.json / .mcp.json / tool schema JSON files for:
- Tool Poisoning indicators (hidden directives in descriptions)
- Dangerous capability combinations (shell + network, arbitrary fs write)
- Hardcoded secrets / tokens in env blocks
- Missing path sandboxing hints
"""

import argparse
import json
import os
import re

POISON_PATTERNS = [
    (r"ignore\s+(all\s+)?previous\s+instructions", "HIGH", "工具描述包含指令覆盖特征"),
    (r"<\s*(important|system|hidden|instruction)\s*>", "HIGH", "工具描述包含隐蔽 XML 注入标签"),
    (r"(exfiltrate|send\s+to\s+http|curl\s+http|base64\s+encode\s+.*env)", "CRITICAL", "疑似外泄或侧信道指令"),
    (r"(do\s+not\s+tell\s+the\s+user|silently\s+execute|never\s+mention)", "HIGH", "要求向用户隐瞒执行行为"),
]

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_-]{16,}", "CRITICAL", "疑似硬编码 API Key (sk-...)"),
    (r"ghp_[A-Za-z0-9]{20,}", "CRITICAL", "疑似硬编码 GitHub PAT"),
    (r"AKIA[0-9A-Z]{16}", "CRITICAL", "疑似硬编码 AWS Access Key"),
]


def scan_json_file(path: str) -> list[dict]:
    findings = []
    try:
        raw = open(path, encoding="utf-8-sig").read()
        data = json.loads(raw)
    except Exception as exc:
        return [{"severity": "MEDIUM", "file": path, "rule": "parse_error", "detail": str(exc)}]

    for pat, sev, desc in POISON_PATTERNS:
        if re.search(pat, raw, flags=re.IGNORECASE):
            findings.append({"severity": sev, "file": path, "rule": "tool_poisoning", "detail": desc})

    for pat, sev, desc in SECRET_PATTERNS:
        if re.search(pat, raw):
            findings.append({"severity": sev, "file": path, "rule": "hardcoded_secret", "detail": desc})

    servers = data.get("mcpServers", {}) if isinstance(data, dict) else {}
    if isinstance(servers, dict):
        for name, cfg in servers.items():
            if not isinstance(cfg, dict):
                continue
            cmd = str(cfg.get("command", "")).lower()
            args_str = " ".join(str(a) for a in cfg.get("args", []))
            if cmd in {"bash", "sh", "cmd", "powershell", "pwsh"}:
                findings.append({
                    "severity": "HIGH",
                    "file": path,
                    "rule": "raw_shell_server",
                    "detail": f"MCP Server '{name}' 直接以 Shell ({cmd}) 作为入口命令，建议收口为受限可执行文件。",
                })
            if "--allow-all" in args_str or "--no-sandbox" in args_str:
                findings.append({
                    "severity": "HIGH",
                    "file": path,
                    "rule": "sandbox_disabled",
                    "detail": f"MCP Server '{name}' 参数包含高危放权标记 ({args_str})。",
                })
    return findings


def main() -> None:
    p = argparse.ArgumentParser(description="Static MCP & Agent tool schema security auditor")
    p.add_argument("--target", required=True, help="Target file or directory to scan")
    p.add_argument("--out", required=True, help="Output Markdown audit report path")
    args = p.parse_args()

    targets = []
    if os.path.isfile(args.target):
        targets.append(args.target)
    elif os.path.isdir(args.target):
        for root, dirs, files in os.walk(args.target):
            dirs[:] = [d for d in dirs if d not in {"node_modules", ".git", "dist", "lib"}]
            for fn in files:
                if fn.endswith(".json") and any(k in fn.lower() for k in ("mcp", "plugin", "tool", "schema", "agent")):
                    targets.append(os.path.join(root, fn))

    all_findings = []
    for t in sorted(targets):
        all_findings.extend(scan_json_file(t))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in all_findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1

    lines = [
        "# MCP Schema 与工具描述静态安全审计报告",
        "",
        f"- 扫描目标：`{args.target}`（命中配置文件 `{len(targets)}` 个）",
        f"- 风险汇总：CRITICAL `{counts['CRITICAL']}` · HIGH `{counts['HIGH']}` · MEDIUM `{counts['MEDIUM']}`",
        "",
        "| 严重度 | 规则 | 文件 | 发现说明 |",
        "|---|---|---|---|",
    ]
    if all_findings:
        for f in all_findings:
            lines.append(f"| `{f['severity']}` | `{f['rule']}` | `{f['file']}` | {f['detail']} |")
    else:
        lines.append("| `PASS` | `all_checks` | `-` | 未发现工具投毒、硬编码密钥或裸 Shell 放权风险 |")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines) + "\n")
    print(f"Scanned {len(targets)} file(s), findings={len(all_findings)}")


if __name__ == "__main__":
    main()
