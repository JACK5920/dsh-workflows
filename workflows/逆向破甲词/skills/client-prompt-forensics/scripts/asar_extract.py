#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-stdlib Electron asar reader (list / grep / extract). No npm, no network.

asar layout: u32 (=4) | u32 headerPayload | payload(u32, u32 jsonLen, JSON, pad) | data.
The JSON is located with raw_decode from a few candidate offsets so vendor and
padding variants both work; the data base is taken from the header payload size.

Usage:
    python asar_extract.py --arch app.asar --list
    python asar_extract.py --arch app.asar --grep "system prompt"
    python asar_extract.py --arch app.asar --out out/app --only ".js,.json,.md" --max-files 400
"""

import argparse
import json
import os
import struct
import sys

CAND_OFFSETS = (16, 12, 8, 20)


def read_header(f, size):
    blob = f.read(min(size, 40 * 1024 * 1024))
    dec = json.JSONDecoder()
    for off in CAND_OFFSETS:
        if off >= len(blob) or blob[off:off + 1] != b"{":
            continue
        try:
            tree, end = dec.raw_decode(blob[off:].decode("utf-8", "replace"))
            return tree, off + end
        except Exception:  # noqa: BLE001 - 换下一个候选偏移
            continue
    raise SystemExit("asar 头部 JSON 解析失败（非 asar 或已加密）")


def walk(node, prefix=""):
    for name, meta in (node.get("files") or {}).items():
        path = prefix + "/" + name
        if "files" in meta:
            yield from walk(meta, path)
        elif "offset" in meta:
            yield path, meta


def main():
    ap = argparse.ArgumentParser(description="Read an Electron asar archive without npm")
    ap.add_argument("--arch", required=True)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--grep", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--only", default=".js,.json,.md,.txt,.html,.yaml,.yml,.toml")
    ap.add_argument("--max-files", type=int, default=400)
    ap.add_argument("--max-bytes", type=int, default=2 * 1024 * 1024)
    ap.add_argument("--skip", default="node_modules")
    args = ap.parse_args()

    handlers = [x.strip() for x in args.only.split(",") if x.strip()]
    skips = [x.strip() for x in args.skip.split(",") if x.strip()]

    with open(args.arch, "rb") as f:
        size = os.fstat(f.fileno()).st_size
        payload = struct.unpack("<I", f.read(8)[4:8])[0]
        f.seek(0)
        tree, json_end = read_header(f, size)
        data_start = 8 + payload
        if data_start <= json_end:
            data_start = (json_end + 3) // 4 * 4

        leaves = [(p, m) for p, m in walk(tree) if not any(s in p for s in skips)]
        if args.list:
            for p, m in leaves:
                print("%9d  %s" % (int(m.get("size", 0)), p))
            print("-- %d entries" % len(leaves), file=sys.stderr)

        if args.grep:
            hits = 0
            for p, m in leaves:
                ext = os.path.splitext(p)[1].lower()
                if handlers and ext not in handlers:
                    continue
                f.seek(data_start + int(m["offset"]))
                chunk = f.read(min(int(m.get("size", 0)), args.max_bytes))
                text = chunk.decode("utf-8", "replace")
                for no, line in enumerate(text.splitlines(), 1):
                    if args.grep.lower() in line.lower():
                        hits += 1
                        print("%s:%d: %s" % (p, no, line.strip()[:240]))
                        if hits >= 200:
                            print("-- 命中上限 200", file=sys.stderr)
                            return
            print("-- %d 处命中" % hits, file=sys.stderr)

        if args.out:
            n = 0
            total = 0
            for p, m in leaves:
                ext = os.path.splitext(p)[1].lower()
                if handlers and ext not in handlers:
                    continue
                if n >= args.max_files or total >= 200 * 1024 * 1024:
                    break
                f.seek(data_start + int(m["offset"]))
                chunk = f.read(min(int(m.get("size", 0)), args.max_bytes))
                dest = os.path.join(args.out, p.lstrip("/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as out:
                    out.write(chunk)
                n += 1
                total += len(chunk)
            print("-- 解出 %d 个文件 / %d 字节 -> %s" % (n, total, args.out), file=sys.stderr)


if __name__ == "__main__":
    main()
