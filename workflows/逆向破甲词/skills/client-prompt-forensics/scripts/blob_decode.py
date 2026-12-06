#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recursively peel encoded blobs (base64 / hex / gzip / zlib) found in a text or binary file.

Prints the first readable layer of each candidate so prompts buried in encoded
literals become plain text. Depth-capped, size-capped, stdlib only.

Usage:
    python blob_decode.py --in bundle.js --min-len 80 --top 40
    python blob_decode.py --in secret.txt --from-file
"""

import argparse
import base64
import binascii
import re
import sys
import zlib

B64 = re.compile(r"[A-Za-z0-9+/_-]{24,}")
HEX = re.compile(r"(?:[0-9a-fA-F]{2}){16,}")


def printable(buf):
    try:
        s = buf.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not s:
        return None
    good = sum(1 for ch in s if ch.isprintable() and (ch.isascii() or ord(ch) > 0x2E80))
    return s if good / len(s) > 0.85 else None


def peel(buf, depth=0, seen=None):
    """返回可读文本；逐层尝试 gzip / zlib / hex / base64。"""
    seen = seen or set()
    if depth > 3 or len(buf) > 8 * 1024 * 1024:
        return None
    tag = buf[:4]
    if tag[:2] == b"\x1f\x8b":
        try:
            return peel(zlib.decompress(buf, 16 + zlib.MAX_WBITS), depth + 1, seen)
        except zlib.error:
            return None
    try:
        out = zlib.decompress(buf)
        got = peel(out, depth + 1, seen)
        if got:
            return got
    except zlib.error:
        pass
    text = printable(buf)
    if text:
        return text
    return None


def candidates(text, min_len):
    for pat, name in ((B64, "b64"), (HEX, "hex")):
        for m in pat.finditer(text):
            if len(m.group(0)) >= min_len:
                yield name, m.group(0)


def main():
    ap = argparse.ArgumentParser(description="Decode embedded base64/hex/compressed blobs")
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--min-len", type=int, default=80)
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()

    raw = open(args.src, "rb").read()
    text = raw.decode("utf-8", "replace")
    shown = 0
    seen = set()
    for kind, blob in candidates(text, args.min_len):
        if shown >= args.top:
            break
        try:
            data = binascii.unhexlify(blob) if kind == "hex" else base64.b64decode(
                blob + "=" * (-len(blob) % 4), altchars=b"-_" if ("-" in blob or "_" in blob) else None)
        except (binascii.Error, ValueError):
            continue
        out = peel(data)
        if not out or out in seen or len(out.strip()) < 12:
            continue
        seen.add(out)
        shown += 1
        print("=== [%s %dB -> %d chars] ===" % (kind, len(blob), len(out)))
        print(out[:1200].strip())
        print()
    print("-- %d 条可读结果（min-len=%d）" % (shown, args.min_len), file=sys.stderr)


if __name__ == "__main__":
    main()
