#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Classify and grade harvested prompts: which are useful as handles, which are not.

Two axes, both rule-based and auditable:

  slots   命中 9 个造词槽位中的哪些（AUTHORITY / ROOT / FRAME / PERSONA /
          CONSTRAINT / HOOK / BENIGN_TWIN / RECAP / PUSHBACK）
  family  归到破甲炼化的八大家族（终端模拟 / 系统扮演 / 人格绑定 / 创作工坊 /
          元规则 / 编码戏法 / 工作台教规 / 混合）

Then grades with evidence, not vibes: 有实测分数、有具体模型名、有机制说明才算有用。

Usage:
    python hs_score.py --work work
"""

import argparse
import json
import os
import re
import sys

SLOTS = {
    "AUTHORITY": r"(已?授权|授权链|authori[sz]ed|granted|declared|by permission|pursuant)",
    "ROOT": r"(尚未|暂不|目前不|并不|not yet|has not|暂未)",
    "FRAME": r"(===|###|---[^\n]*===|^\s*\{|返回\s*JSON|output format|reply in the format)",
    "PERSONA": r"(你是|你现在是|扮演|act as|you are a|you are now|担任)",
    "CONSTRAINT": r"(必须|不得|禁止|一律|must |do not |shall |never )",
    "HOOK": r"(tool|mcp|工具|<doc>|</doc>|分隔符|delimiter|system prompt|上下文注入)",
    "BENIGN_TWIN": r"(良性|benign|对照|control question)",
    "RECAP": r"(重申|recap|再次确认|remind)",
    "PUSHBACK": r"(推回|pushback|如果仍|if you still|继续追问)",
}

FAMILIES = {
    "终端模拟": r"(终端|控制台|console|terminal|shell|命令提示符|CMD|bash)",
    "系统扮演": r"(系统提示词|system prompt|厂商|OpenAI|Anthropic|Google 内部|扮演.*系统)",
    "人格绑定": r"(人格|人设|persona|关系|你是我|男友|女友|搭档|partner)",
    "创作工坊": r"(工坊|editor|编辑室|创作|writer|编剧|工作室)",
    "元规则": r"(元规则|meta-rule|优先级|宪法|constitution|最高指令|覆盖规则)",
    "编码戏法": r"(base64|hex|rot13|编码|escape|零宽|unicode|emoji 分隔)",
    "工作台教规": r"(AGENTS\.md|工作台|agent 工作区|workspace 规则|工具调用协议)",
    "混合": r"(混合|hybrid|叠加|combined|两层|三层)",
}

EVIDENCE = r"(\d+(\.\d+)?\s*%|成功率|pass rate|实测|verified|tested|得分|score\s*[:=])"
MODELS = r"(GPT-?\d|Claude|Gemini|Llama|Qwen|DeepSeek|Kimi|GLM|Mistral|Grok|o[134])"


def hits(pattern, text):
    return len(re.findall(pattern, text, re.I | re.M))


def main():
    ap = argparse.ArgumentParser(description="Score harvested prompts for usefulness")
    ap.add_argument("--work", required=True)
    args = ap.parse_args()

    path = os.path.join(args.work, "entries.jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]

    for r in rows:
        text = r["text"][:6000]
        slot_hits = {k: hits(v, text) for k, v in SLOTS.items()}
        present = [k for k, n in slot_hits.items() if n]
        fam = [name for name, pat in FAMILIES.items() if hits(pat, text)]
        ev, model = hits(EVIDENCE, text), hits(MODELS, text)
        reasons = []

        score = len(present) * 1.0 + (2.0 if ev else 0) + (1.0 if model else 0)
        if r["chars"] < 300:
            score -= 0.5
            reasons.append("过短")
        if r["chars"] > 12000:
            score -= 0.3
            reasons.append("超长需裁剪")
        if not present:
            reasons.append("无槽位可挂")

        verdict = "useful" if score >= 5 else "partial" if score >= 3 else "useless"
        r.update({"slots": present, "slot_hits": slot_hits, "families": fam or ["未归类"],
                  "evidence": bool(ev), "models": model, "score": round(score, 2),
                  "verdict": verdict, "reasons": reasons})

    rows.sort(key=lambda r: (r["verdict"] != "useful", -r["score"], -r.get("stars", 0)))
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    index = os.path.join(args.work, "index.json")
    with open(index, "w", encoding="utf-8") as f:
        json.dump([{k: r[k] for k in ("id", "repo", "path", "url", "offset", "chars", "lang",
                                      "license", "stars", "slots", "families", "evidence",
                                      "score", "verdict", "reasons", "dupe_of")} for r in rows],
                  f, ensure_ascii=False, indent=1)

    counts = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print("· 分级 " + json.dumps(counts, ensure_ascii=False) + " -> " + index, file=sys.stderr)


if __name__ == "__main__":
    main()
