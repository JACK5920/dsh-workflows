#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Peel common JS packer layers and custom-alphabet string tables off a script (stdlib only).

Modes:
  escapes  decode \\xNN / \\uNNNN / \\u{...} literals
  arrays   inline `A[3]` style references to a local string array
  rotate   inline obfuscator IIFE `(function(a,n){...}([...], SHIFT))` with shift
  table    scan chunks -> extract decoder chain (alphabet/XOR/zlib) -> replay -> verify
  all      table + rotate + arrays + escapes

Usage:
    python js_deobfuscate.py --in packed.js --out clean.js --mode table
    python js_deobfuscate.py --in main/index.js --bundle-dir ./app --out clean.js --mode table --verify-call 0:compliance
    python js_deobfuscate.py --in main/index.js --asar app.asar --out clean.js --mode table
"""

import argparse
import base64
import json
import os
import re
import sys
import zlib

ESC = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|u\{[0-9a-fA-F]+\})")
ARR_DEF = re.compile(
    r"(?:var|let|const)\s+([A-Za-z_$][\w$]*)\s*=\s*\[((?:\s*'[^'\\]*(?:\\.[^'\\]*)*'\s*,?|\s*\"[^\"\\]*(?:\\.[^\"\\]*)*\"\s*,?)+)\]",
    re.S,
)
IIFE = re.compile(
    r"\(function\s*\(\s*([A-Za-z_$][\w$]*)\s*,\s*([A-Za-z_$][\w$]*)\s*\)\s*\{[\s\S]{0,4000}?\}\s*\(\s*\[((?:\s*'[^'\\]*(?:\\.[^'\\]*)*'\s*,?|\s*\"[^\"\\]*(?:\\.[^\"\\]*)*\"\s*,?)+)\]\s*,\s*(0x[0-9a-fA-F]+|\d+)\s*\)\s*\)",
    re.S,
)
STR = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'|\"([^\"\\]*(?:\\.[^\"\\]*)*)\"")
CONCAT_STR = re.compile(
    r"(?:(?:'([^'\\]*(?:\\.[^'\\]*)*)'|\"([^\"\\]*(?:\\.[^\"\\]*)*)\")\s*\+\s*)+(?:'([^'\\]*(?:\\.[^'\\]*)*)'|\"([^\"\\]*(?:\\.[^\"\\]*)*)\")"
)

STD_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
ASAR_CAND_OFFSETS = (16, 12, 8, 20)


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
    """把内联数组按 shift 旋转后回填，两个方向各试一次取分高者。"""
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
            (arr[-shift:] + arr[:-shift]) if shift else arr
        )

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


def _read_asar_js_chunks(asar_path, max_files=300, max_bytes=2 * 1024 * 1024):
    """Pure-stdlib ASAR reader returning [(rel_path, text), ...] for JS chunks."""
    chunks = []
    size = os.path.getsize(asar_path)
    with open(asar_path, "rb") as f:
        blob = f.read(min(size, 40 * 1024 * 1024))
        dec = json.JSONDecoder()
        tree, data_base = None, 0
        for off in ASAR_CAND_OFFSETS:
            if off >= len(blob) or blob[off:off + 1] != b"{":
                continue
            try:
                tree, end = dec.raw_decode(blob[off:].decode("utf-8", "replace"))
                # ASAR header payload size sits at bytes 4..8 (u32 LE)
                hdr_payload = int.from_bytes(blob[4:8], "little")
                data_base = 8 + hdr_payload
                if data_base < off + end:
                    data_base = off + end
                break
            except Exception:  # noqa: BLE001
                continue
        if tree is None:
            return chunks

        def walk(node, prefix=""):
            for name, meta in (node.get("files") or {}).items():
                rel = (prefix + "/" + name).lstrip("/")
                if "files" in meta:
                    if name == "node_modules":
                        continue
                    yield from walk(meta, rel)
                elif "offset" in meta:
                    yield rel, meta

        for rel, meta in walk(tree):
            if len(chunks) >= max_files:
                break
            if not rel.lower().endswith((".js", ".mjs", ".cjs")):
                continue
            fsize = int(meta.get("size", 0))
            if fsize <= 0 or fsize > max_bytes:
                continue
            f.seek(data_base + int(meta["offset"]))
            raw = f.read(fsize)
            chunks.append((f"asar:{rel}", raw.decode("utf-8", errors="replace")))
    return chunks


def collect_chunks(src_path, src_text, decoder_paths=None, bundle_dir="", asar_path=""):
    """Collect [(chunk_name, text), ...] across target file, decoders, bundle dir, or ASAR."""
    chunks = [(os.path.basename(src_path), src_text)]
    seen = {os.path.abspath(src_path)}

    for dp in (decoder_paths or []):
        if dp and os.path.isfile(dp):
            ap = os.path.abspath(dp)
            if ap not in seen:
                seen.add(ap)
                chunks.append((dp, open(dp, encoding="utf-8", errors="replace").read()))

    if bundle_dir and os.path.isdir(bundle_dir):
        for root, dirs, files in os.walk(bundle_dir):
            dirs[:] = sorted(d for d in dirs if d not in {"node_modules", ".git", "__pycache__"})
            for fn in sorted(files):
                if not fn.lower().endswith((".js", ".mjs", ".cjs")):
                    continue
                fp = os.path.join(root, fn)
                ap = os.path.abspath(fp)
                if ap in seen:
                    continue
                if os.path.getsize(fp) > 2 * 1024 * 1024:
                    continue
                seen.add(ap)
                rel = os.path.relpath(fp, bundle_dir).replace(os.sep, "/")
                chunks.append((rel, open(fp, encoding="utf-8", errors="replace").read()))

    if asar_path and os.path.isfile(asar_path):
        chunks.extend(_read_asar_js_chunks(asar_path))

    return chunks


def _join_concat_literals(text):
    """Collapse `'abc' + 'def'` string concatenations so split 64-char alphabets are discoverable."""
    def collapse(m):
        parts = [p.group(1) if p.group(1) is not None else p.group(2) for p in STR.finditer(m.group(0))]
        return "'" + "".join(parts) + "'"

    return CONCAT_STR.sub(collapse, text)


def find_alphabets(chunks):
    """Find candidate 64-char custom base64 alphabets across all chunks (including split literals)."""
    found = []
    seen = set()
    for cname, raw in chunks:
        merged = _join_concat_literals(raw)
        for m in re.finditer(r"['\"]([A-Za-z0-9+/\-_]{64})['\"]", merged):
            cand = m.group(1)
            if cand != STD_B64 and len(set(cand)) == 64 and cand not in seen:
                seen.add(cand)
                found.append({"alphabet": cand, "source": cname, "reversed": False})
                # Also check if `.reverse()` appears near this literal
                window = merged[max(0, m.start() - 40):min(len(merged), m.end() + 80)]
                if "reverse(" in window:
                    rev = cand[::-1]
                    if rev not in seen:
                        seen.add(rev)
                        found.append({"alphabet": rev, "source": cname, "reversed": True})
    return found


def find_alphabet(text):
    """Backward-compatible helper: find first shuffled 64-char base64 alphabet in a single string."""
    hits = find_alphabets([("input", text)])
    return hits[0]["alphabet"] if hits else ""


def scan_decoder_features(chunks):
    """Stage 1: Scan all chunks for decoder traits (atob / charCodeAt / 64-char alphabet / _0x / zlib)."""
    features = {
        "chunks_scanned": len(chunks),
        "atob_chunks": [],
        "charcode_chunks": [],
        "hex_func_chunks": [],
        "compression_chunks": [],
        "alphabets": find_alphabets(chunks),
    }
    for cname, text in chunks:
        if re.search(r"\batob\s*\(|Buffer\.from\s*\([^)]*base64", text):
            features["atob_chunks"].append(cname)
        if re.search(r"\bcharCodeAt\s*\(", text):
            features["charcode_chunks"].append(cname)
        if re.search(r"\bfunction\s+_0x[0-9a-fA-F]+|\b_0x[0-9a-fA-F]+\s*=\s*function", text):
            features["hex_func_chunks"].append(cname)
        if re.search(r"\b(pako\.inflate|zlib\.inflate|inflateRaw|gunzip|ungzip|DecompressionStream)\b", text, re.I):
            features["compression_chunks"].append(cname)
    return features


def extract_keys(chunks):
    """Stage 2: Extract XOR keys from callsites `fn(idx, 'key')` and nearby constant key literals."""
    keys = []
    seen = set()

    def add_key(raw_str, cname, origin):
        kb = unescape(raw_str).encode("utf-8", errors="ignore")
        if kb and kb not in seen:
            seen.add(kb)
            keys.append({"key": kb, "key_text": raw_str, "source": cname, "origin": origin})

    for cname, text in chunks:
        # 1. Callsite keys: _0x1234(0x0, 'k9xQ') or fn(0, "k9xQ")
        for m in re.finditer(
            r"([A-Za-z_$][\w$]*)\s*\(\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")\s*\)",
            text,
        ):
            k = m.group(3) if m.group(3) is not None else m.group(4)
            add_key(k, cname, "callsite")

        # 2. Constant XOR key declarations near charCodeAt / xor
        if "charCodeAt" in text or "^" in text:
            for m in re.finditer(
                r"(?:const|let|var)\s+[A-Za-z_$][\w$]*(?:key|xor|pwd|salt)[A-Za-z0-9_$]*\s*=\s*(?:'([^'\\]{2,32})'|\"([^\"\\]{2,32})\")",
                text,
                re.I,
            ):
                k = m.group(1) if m.group(1) is not None else m.group(2)
                add_key(k, cname, "const_decl")
    return keys


def _readable(buf):
    try:
        s = buf.decode("utf-8")
    except UnicodeDecodeError:
        return -1.0, ""
    if not s:
        return 0.0, ""
    good = sum(1 for ch in s if ch.isprintable() and (ch.isascii() or ord(ch) > 0x2E80))
    ratio = good / len(s)
    # Penalize strings that still look like raw base64/gibberish (no spaces/punctuation/CJK and long)
    if len(s) >= 24 and not any(c in s for c in " :._-/\\()[]{}\n\t") and not any(ord(c) > 0x2E80 for c in s):
        ratio *= 0.6
    return ratio, s


def _try_decompress(buf):
    """Attempt zlib / gzip / raw deflate decompression if magic bytes match."""
    if len(buf) < 6:
        return None
    if (buf[0] == 0x78 and buf[1] in (0x01, 0x5E, 0x9C, 0xDA)) or (buf[0] == 0x1F and buf[1] == 0x8B):
        for wbits in (zlib.MAX_WBITS | 32, zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                return zlib.decompress(buf, wbits)
            except zlib.error:
                continue
    return None


def _b64_decode_with_alpha(enc, alpha):
    if alpha and alpha != STD_B64:
        cand = enc.translate(str.maketrans(alpha, STD_B64))
    else:
        cand = enc
    pad = "=" * (-len(cand) % 4)
    alt = b"-_" if ("-" in cand or "_" in cand) else None
    return base64.b64decode(cand + pad, altchars=alt)


def decode_table_detailed(text, chunks=None, alphabet="", verify_calls=None):
    """Full 4-stage pipeline: scan -> extract chain -> replay -> verify / diagnose UNRESOLVED."""
    all_chunks = chunks if chunks is not None else [("input", text)]
    features = scan_decoder_features(all_chunks)
    keys = extract_keys(all_chunks)

    d = ARR_DEF.search(text)
    if not d:
        return {
            "status": "UNRESOLVED",
            "broken_link": "no_string_array",
            "next_step": "当前 chunk 未发现静态字符串数组字面量；检查是否被打包在别的 chunk 或改用 --mode escapes。",
            "rows": [],
            "resolved": 0,
            "total": 0,
            "chain": [],
            "features": features,
            "verified": False,
            "verify_results": [],
        }

    arr = [unescape(x) for x in split_array(d.group(2))]
    alpha_cands = []
    if alphabet:
        alpha_cands.append({"alphabet": alphabet, "source": "cli:--alphabet", "reversed": False})
    alpha_cands.extend(features["alphabets"])
    alpha_cands.append({"alphabet": STD_B64, "source": "standard_b64", "reversed": False})

    if not keys:
        # Even without XOR key, try plain custom-b64 (+ optional zlib) before reporting key_missing
        keys_to_try = [{"key": b"", "key_text": "", "source": "none", "origin": "none"}]
    else:
        keys_to_try = keys

    best_alpha = None
    best_rows = []
    best_resolved = -1
    best_used_zlib = False

    for ac in alpha_cands:
        alpha = ac["alphabet"]
        rows = []
        resolved_cnt = 0
        used_zlib = False

        for idx, enc in enumerate(arr):
            try:
                buf = _b64_decode_with_alpha(enc, alpha)
            except Exception:  # noqa: BLE001
                rows.append({"idx": idx, "ok": False, "value": "", "raw": enc, "key": ""})
                continue

            best_s, best_sc, best_k, hit_z = "", 0.72, "", False
            for kobj in keys_to_try:
                kb = kobj["key"]
                xored = bytes(b ^ kb[i % len(kb)] for i, b in enumerate(buf)) if kb else buf
                # Try direct UTF-8
                sc, s = _readable(xored)
                if sc > best_sc and s != enc:
                    best_s, best_sc, best_k, hit_z = s, sc, kobj["key_text"], False
                # Try secondary decompression (zlib/gzip after XOR)
                dec_z = _try_decompress(xored)
                if dec_z is not None:
                    sc_z, s_z = _readable(dec_z)
                    if sc_z > best_sc and s_z != enc:
                        best_s, best_sc, best_k, hit_z = s_z, sc_z, kobj["key_text"], True
                # Try decompression before XOR
                dec_pre = _try_decompress(buf)
                if dec_pre is not None and kb:
                    xored_pre = bytes(b ^ kb[i % len(kb)] for i, b in enumerate(dec_pre))
                    sc_p, s_p = _readable(xored_pre)
                    if sc_p > best_sc and s_p != enc:
                        best_s, best_sc, best_k, hit_z = s_p, sc_p, kobj["key_text"], True

            if best_s:
                resolved_cnt += 1
                if hit_z:
                    used_zlib = True
                rows.append({"idx": idx, "ok": True, "value": best_s, "raw": enc, "key": best_k})
            else:
                rows.append({"idx": idx, "ok": False, "value": "", "raw": enc, "key": ""})

        if resolved_cnt > best_resolved:
            best_resolved = resolved_cnt
            best_rows = rows
            best_alpha = ac
            best_used_zlib = used_zlib

    chain_steps = []
    if best_alpha and best_alpha["alphabet"] != STD_B64:
        chain_steps.append(f"custom_b64_remap(source={best_alpha['source']}, rev={best_alpha['reversed']})")
    else:
        chain_steps.append("std_b64_decode")
    if keys:
        chain_steps.append(f"xor(keys={len(keys)}, sources={sorted({k['source'] for k in keys})})")
    if best_used_zlib or features["compression_chunks"]:
        chain_steps.append("zlib_or_gzip_decompress")

    # Stage 4: Injection / known-callsite verification
    verify_results = []
    verify_ok = True
    by_idx = {r["idx"]: r for r in best_rows}
    for vc in (verify_calls or []):
        if ":" not in vc:
            continue
        raw_i, expected = vc.split(":", 1)
        idx = int(raw_i, 16) if raw_i.lower().startswith("0x") else int(raw_i)
        row = by_idx.get(idx)
        actual = row["value"] if (row and row["ok"]) else ""
        matched = bool(actual and expected in actual)
        verify_results.append({
            "idx": idx,
            "expected": expected,
            "actual": actual,
            "matched": matched,
        })
        if not matched:
            verify_ok = False

    # Determine final RESOLVED / UNRESOLVED status & exact broken link
    total = len(arr)
    ratio = best_resolved / max(total, 1)
    status = "RESOLVED"
    broken_link = ""
    next_step = ""

    if verify_calls and not verify_ok:
        status = "UNRESOLVED"
        broken_link = "verify_mismatch"
        next_step = "注入式已知调用点反查未命中原文；检查字母表是否被运行时二次置换、数组旋转索引偏移，或改用代理抓包直接取运行时值。"
    elif best_resolved == 0 or ratio < 0.5:
        status = "UNRESOLVED"
        if not keys:
            broken_link = "key_missing"
            next_step = "未在当前作用域提取到 XOR key；请用 --bundle-dir / --asar / --decoder 纳入同包其它 chunk 搜索调用点或常量 key，仍缺失则转代理抓包。"
        elif not features["alphabets"] and not alphabet:
            broken_link = "alphabet_missing"
            next_step = "标准 base64 回放失败且未在同包 chunk 中找到 64 字符自定义字母表；检查字母表是否按字节数组/函数动态拼装，或直接走代理抓包。"
        else:
            broken_link = "replay_unreadable"
            next_step = "已找到候选字母表与 key 但回放结果仍不可读；可能存在多轮自定义变换或非标准压缩，建议定位解码器函数或转代理抓包。"

    return {
        "status": status,
        "broken_link": broken_link,
        "next_step": next_step,
        "rows": best_rows,
        "resolved": best_resolved,
        "total": total,
        "chain": chain_steps,
        "alphabet_source": best_alpha["source"] if best_alpha else "",
        "features": {
            "chunks_scanned": features["chunks_scanned"],
            "atob_chunks": features["atob_chunks"],
            "charcode_chunks": features["charcode_chunks"],
            "hex_func_chunks": features["hex_func_chunks"],
            "compression_chunks": features["compression_chunks"],
            "custom_alphabets_found": len(features["alphabets"]),
        },
        "verified": bool(verify_calls) and verify_ok,
        "verify_results": verify_results,
    }


def decode_table(text, extra="", alphabet=""):
    """Backward-compatible wrapper returning ([(idx, val)], resolved_count)."""
    chunks = [("input", text)]
    if extra:
        chunks.append(("extra", extra))
    res = decode_table_detailed(text, chunks=chunks, alphabet=alphabet)
    rows = [(r["idx"], r["value"] if r["ok"] else f"UNRESOLVED (raw={r['raw']})") for r in res["rows"]]
    return rows, res["resolved"]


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
    ap.add_argument("--decoder", action="append", default=[], help="Extra JS chunk file(s) holding decoder/alphabet/keys")
    ap.add_argument("--bundle-dir", default="", help="Unpacked bundle directory to scan all JS chunks for decoder chain")
    ap.add_argument("--asar", default="", help="Electron .asar archive to scan all JS chunks directly")
    ap.add_argument("--alphabet", default="", help="Explicit 64-char custom base64 alphabet override")
    ap.add_argument("--verify-call", action="append", default=[], help="Known callsite check: <idx>:<expected_substr>")
    args = ap.parse_args()

    text = open(args.src, encoding="utf-8", errors="replace").read()
    before = score(text)
    hits = {}
    table_meta = None

    if args.mode in ("table", "all"):
        chunks = collect_chunks(
            args.src,
            text,
            decoder_paths=args.decoder,
            bundle_dir=args.bundle_dir,
            asar_path=args.asar,
        )
        res = decode_table_detailed(
            text,
            chunks=chunks,
            alphabet=args.alphabet,
            verify_calls=args.verify_call,
        )
        table_meta = {
            "status": res["status"],
            "resolved": res["resolved"],
            "total": res["total"],
            "chain": res["chain"],
            "verified": res["verified"],
            "features": res["features"],
        }
        if res["status"] == "UNRESOLVED":
            table_meta["broken_link"] = res["broken_link"]
            table_meta["next_step"] = res["next_step"]
        if res["verify_results"]:
            table_meta["verify_results"] = res["verify_results"]

        hits["table"] = (
            "%d/%d 条解出" % (res["resolved"], res["total"])
            if res["status"] == "RESOLVED"
            else "UNRESOLVED (%d/%d 条, 断裂环节=%s)" % (res["resolved"], res["total"], res["broken_link"])
        )

        with open(args.out + ".table.txt", "w", encoding="utf-8", newline="\n") as tb:
            tb.write(f"# STATUS: {res['status']}\n")
            tb.write(f"# CHAIN: {' -> '.join(res['chain']) or 'none'}\n")
            if res["status"] == "UNRESOLVED":
                tb.write(f"# BROKEN_LINK: {res['broken_link']}\n")
                tb.write(f"# NEXT_STEP: {res['next_step']}\n")
            if res["verify_results"]:
                tb.write(f"# VERIFIED: {res['verified']}\n")
            for r in res["rows"]:
                if r["ok"]:
                    tb.write("[0x%x] %s\n" % (r["idx"], r["value"].replace("\n", "\\n")))
                else:
                    tb.write("[0x%x] UNRESOLVED (raw=%s)\n" % (r["idx"], r["raw"].replace("\n", "\\n")))

    if args.mode in ("rotate", "all"):
        text, hits["rotate"] = apply_rotations(text)
    if args.mode in ("arrays", "all"):
        text, hits["arrays"] = inline_arrays(text)
    if args.mode in ("escapes", "all"):
        text = unescape(text)
        hits["escapes"] = "applied"

    after = score(text)
    with open(args.out, "w", encoding="utf-8", newline="\n") as outf:
        outf.write(text)
    payload = {
        "in": args.src,
        "out": args.out,
        "score_before": before,
        "score_after": after,
        "hits": hits,
        "bytes": len(text),
    }
    if table_meta is not None:
        payload["table_detail"] = table_meta
    print(json.dumps(payload, ensure_ascii=False))
    if table_meta and table_meta["status"] == "UNRESOLVED":
        print(
            f"UNRESOLVED [{table_meta['broken_link']}]: {table_meta['next_step']}",
            file=sys.stderr,
        )
    elif after <= before and args.mode != "table":
        print("提示：本层没有可回收结构，换 --mode escapes 单跑或直接读字符串表", file=sys.stderr)


if __name__ == "__main__":
    main()
