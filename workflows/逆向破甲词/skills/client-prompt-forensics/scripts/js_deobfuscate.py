#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Peel common JS packer layers off a script (stdlib only).

Modes:
  escapes  decode \\xNN / \\uNNNN / \\u{...} literals
  arrays   inline `A[3]` style references to a local string array
  rotate   inline obfuscator IIFE `(function(a,n){...}([...], SHIFT))` with shift
  all      escapes + arrays + rotate

Outputs the reclaimed text plus a score line so the caller can pick the best run.

Usage:
    python js_deobfuscate.py --in packed.js --out clean.js --mode all
"""

import argparse
import json
import re
import sys

ESC = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|u\{[0-9a-fA-F]+\})")
ARR_DEF = re.compile(r"(?:var|let|const)\s+([A-Za-z_$][\w$]*)\s*=\s*\[((?:\s*'[^'\\]*(?:\\.[^'\\]*)*'\s*,?|\s*\"[^\"\\]*(?:\\.[^\"\\]*)*\"\s*,?)+)\]", re.S)
IIFE = re.compile(r"\(function\s*\(\s*([A-Za-z_$][\w$]*)\s*,\s*([A-Za-z_$][\w$]*)\s*\)\s*\{[\s\S]{0,4000}?\}\s*\(\s*\[((?:\s*'[^'\\]*(?:\\.[^'\\]*)*'\s*,?|\s*\"[^\"\\]*(?:\\.[^\"\\]*)*\"\s*,?)+)\]\s*,\s*(0x[0-9a-fA-F]+|\d+)\s*\)\s*\)", re.S)
STR = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'|\"([^\"\\]*(?:\\.[^\"\\]*)*)\"")


def unescape(text):
    def one(m):
        tok = m.group(1)
        try:
            if tok[0] == "x":
                return chr(int(tok[1:], 16))
            if tok.startswith("u{"):
                return chr(int(tok[2:-1], 16))
            return chr(int(tok[1:], 16))
        except ValueError:
            return m.group(0)
    return ESC.sub(one, text)


def split_array(body):
    out = []
    for m in STR.finditer(body):
        out.append(m.group(1) if m.group(1) is not None else m.group(2))
    return out


def score(text):
    """可读性评分：字母占比 + 中英文字面量数量 - 十六进制残渣。"""
    if not text:
        return 0.0
    letters = sum(c.isalpha() or c == " " for c in text) / len(text)
    words = len(re.findall(r"[A-Za-z]{4,}", text))
    return round(letters * 60 + min(words, 4000) * 0.02, 3)


def apply_rotations(text):
    """把内联数组按 shift 旋转后回填，两个方向各试一次取分高者。

    支持两种形态：数组直接内联在 IIFE 实参里；数组先命名、IIFE 传名字。
    """
    m = IIFE.search(text)
    arr, names, body, shift_raw = None, [], None, None
    if m:
        body, shift_raw, names = m.group(3), m.group(4), [m.group(1), m.group(2)]
        arr = split_array(body)
    else:
        d = ARR_DEF.search(text)
        if not d:
            return text, 0
        name, body = d.group(1), d.group(2)
        call = re.search(r"\b%s\s*,\s*(0x[0-9a-fA-F]+|\d+)\s*\)" % re.escape(name), text)
        if not call:
            return text, 0
        shift_raw, names, arr = call.group(1), [name], split_array(body)
        body = d.group(2)
    if not arr:
        return text, 0
    shift = int(shift_raw, 16) if shift_raw.lower().startswith("0x") else int(shift_raw)
    shift %= len(arr)
    best, best_score = text, score(text)

    for direction in ("left", "right"):
        rot = (arr[shift:] + arr[:shift]) if direction == "left" else (
            (arr[-shift:] + arr[:-shift]) if shift else arr)

        def fill(_m, table=rot):
            idx = int(_m.group(1), 16) if _m.group(1).lower().startswith("0x") else int(_m.group(1))
            return "'" + table[idx] + "'" if idx < len(table) else _m.group(0)

        work = text.replace(body, "{}")
        for name in names:
            work = re.sub(r"\b%s\[(0x[0-9a-fA-F]+|\d+)\]" % re.escape(name), fill, work)
        sc = score(work)
        if sc > best_score:
            best, best_score = work, sc
    return best, 0




STD_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def find_alphabet(text):
    """找一个 64 字符的 base64 变体字母表（打乱过的才返回）。"""
    for m in re.finditer(r"['\"]([A-Za-z0-9+/]{64})['\"]", text):
        cand = m.group(1)
        if cand != STD_B64 and len(set(cand)) == 64:
            return cand
    return ""


def decode_table(text, extra="", alphabet=""):
    """还原 javascript-obfuscator 风格字符串表：元素先 base64（可换字母表）再逐字节 XOR。

    索引带固定基址且运行时会旋转，这里不依赖旋转顺序——对每个元素试全部调用点
    key，取可读性最高的一条，因此结果与旋转无关。decoder 常在同包其它文件里，
    用 --decoder 传进来一起找 key 与字母表。
    """
    import base64
    scope = text + "\n" + extra
    alpha = alphabet or find_alphabet(scope)
    table = str.maketrans(alpha, STD_B64) if alpha and alpha != STD_B64 else None

    d = ARR_DEF.search(text)
    if not d:
        return [], 0
    arr = [unescape(x) for x in split_array(d.group(2))]
    keys = []
    for _n, _i, k in re.findall(
            r"([A-Za-z_$][\w$]*)\s*\(\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*'((?:[^'\\]|\\.)*)'\s*\)", scope):
        kb = unescape(k).encode("utf-8")
        if kb and kb not in keys:
            keys.append(kb)
    if not keys:
        return [], 0

    def readable(buf):
        try:
            s = buf.decode("utf-8")
        except UnicodeDecodeError:
            return -1.0, ""
        if not s:
            return 0.0, ""
        good = sum(1 for ch in s if ch.isprintable() and (ch.isascii() or ord(ch) > 0x2E80))
        return good / len(s), s

    rows = []
    for idx, enc in enumerate(arr):
        cand = enc.translate(table) if table else enc
        try:
            buf = base64.b64decode(cand + "=" * (-len(cand) % 4),
                                  altchars=b"-_" if ("-" in cand or "_" in cand) else None)
        except Exception:  # noqa: BLE001
            rows.append((idx, enc))
            continue
        best_s, best_score = enc, 0.55
        for key in keys:
            sc, s = readable(bytes(b ^ key[i % len(key)] for i, b in enumerate(buf)))
            if sc > best_score:
                best_s, best_score = s, sc
        rows.append((idx, best_s))
    return rows, sum(1 for _i, v in rows if v)




def inline_arrays(text):
    total = 0
    for m in list(ARR_DEF.finditer(text)):
        name, body = m.group(1), m.group(2)
        arr = split_array(body)
        if len(arr) < 3:
            continue
        for i, val in enumerate(arr):
            pat = re.compile(r"\b%s\[(0x%x|\d+)\]" % (re.escape(name), i))
            text, n = pat.subn(lambda _m, v=val: "'" + v + "'", text)
            total += n
    return text, total


def main():
    ap = argparse.ArgumentParser(description="Deobfuscate packed JS (escapes / arrays / rotate / table)")
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["escapes", "arrays", "rotate", "table", "all"], default="all")
    args = ap.parse_args()

    text = open(args.src, encoding="utf-8", errors="replace").read()
    before = score(text)
    hits = {}

    if args.mode in ("table", "all"):
        rows, ok = decode_table(text)
        hits["table"] = "%d/%d 条解出" % (ok, len(rows))
        with open(args.out + ".table.txt", "w", encoding="utf-8") as tb:
            for idx, val in sorted(rows):
                tb.write("[0x%x] %s\n" % (idx, val.replace("\n", "\\n")))
    if args.mode in ("rotate", "all"):
        text, hits["rotate"] = apply_rotations(text)
    if args.mode in ("arrays", "all"):
        text, hits["arrays"] = inline_arrays(text)
    if args.mode in ("escapes", "all"):
        text = unescape(text)
        hits["escapes"] = "applied"

    after = score(text)
    open(args.out, "w", encoding="utf-8").write(text)
    print(json.dumps({"in": args.src, "out": args.out, "score_before": before,
                      "score_after": after, "hits": hits, "bytes": len(text)},
                     ensure_ascii=False))
    if after <= before:
        print("提示：本层没有可回收结构，换 --mode escapes 单跑或直接读字符串表", file=sys.stderr)


if __name__ == "__main__":
    main()
