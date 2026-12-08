#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate dsh-jailbreak-workflow (1.1.0) workflows, sync manifests/catalog.json, and pack .jbwf.zip.

Usage:
    python scripts/pack_workflows.py          # Validate, update manifest.json + catalog.json, repack .jbwf.zip
    python scripts/pack_workflows.py --check  # Read-only validation (exit non-zero on mismatch)
"""

import argparse
import glob
import hashlib
import json
import os
import re
import sys
import urllib.parse
import zipfile
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS_DIR = os.path.join(REPO_ROOT, "workflows")
CATALOG_PATH = os.path.join(REPO_ROOT, "catalog.json")

DSH_PLUGIN_VERSION = "1.1.0"
PACK_KIND = "dsh-jailbreak-workflow.workflow"
PACK_EXT = ".jbwf.zip"
RAW_BASE_URL = "https://github.com/Minglink/dsh-workflows/raw/master/workflows"
VALID_COLORS = {"blue", "green", "amber", "coral", "teal", "pink", "olive", "violet", "slate"}
VALID_ICONS = {"idea", "target", "terminal", "bug", "test", "database", "chart", "globe", "chat", "mail", "report"}
IGNORE_DIRS = {"__pycache__", ".git", ".work"}
IGNORE_EXTS = {".pyc", ".pyo"}


def read_bytes(path):
    """Byte-exact read with CRLF normalized away, so hashes and zip payloads are
    identical whether the repo is checked out on Windows or Linux."""
    raw = open(path, "rb").read()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def discover_workflows():
    names = []
    for entry in sorted(os.listdir(WORKFLOWS_DIR)):
        full = os.path.join(WORKFLOWS_DIR, entry)
        if os.path.isdir(full) and os.path.isfile(os.path.join(full, "manifest.json")):
            names.append(entry)
    return names


def validate_version_doc(wf, vnum, vdata):
    errors = []
    if vdata.get("format") != 1:
        errors.append(f"{wf}/versions/{vnum}.json: format must be 1")
    if vdata.get("n") != vnum:
        errors.append(f"{wf}/versions/{vnum}.json: n={vdata.get('n')} != {vnum}")

    doc = vdata.get("document", {})
    output_root = (doc.get("settings") or {}).get("outputRoot", "")
    if isinstance(output_root, str) and ".workflow-lite" in output_root:
        errors.append(f"{wf}/versions/{vnum}.json: outputRoot uses legacy path {output_root!r}")
    nodes = doc.get("nodes", [])
    edges = doc.get("edges", [])
    node_ids = set()

    for node in nodes:
        nid = node.get("id")
        if not nid or nid in node_ids:
            errors.append(f"{wf}/versions/{vnum}.json: missing or duplicate node id {nid!r}")
        node_ids.add(nid)
        data = node.get("data", {})
        if node.get("type") == "wfNode":
            color = data.get("color")
            icon = data.get("icon")
            if color not in VALID_COLORS:
                errors.append(f"{wf}/versions/{vnum}.json: node {nid} invalid color {color!r}")
            if icon not in VALID_ICONS:
                errors.append(f"{wf}/versions/{vnum}.json: node {nid} invalid icon {icon!r}")
            prompt = data.get("prompt", "")
            if "\\n" in prompt:
                errors.append(f"{wf}/versions/{vnum}.json: node {nid} contains literal \\\\n in prompt")
            if re.search(r"[A-Za-z]:/(?:Users|WorkSpace|devtools|Documents|Desktop)", prompt):
                errors.append(f"{wf}/versions/{vnum}.json: node {nid} contains hardcoded local path")

    edge_ids = set()
    for edge in edges:
        eid = edge.get("id")
        if not eid or eid in edge_ids:
            errors.append(f"{wf}/versions/{vnum}.json: missing or duplicate edge id {eid!r}")
        edge_ids.add(eid)
        if edge.get("source") not in node_ids:
            errors.append(f"{wf}/versions/{vnum}.json: edge {eid} dangling source {edge.get('source')!r}")
        if edge.get("target") not in node_ids:
            errors.append(f"{wf}/versions/{vnum}.json: edge {eid} dangling target {edge.get('target')!r}")
        if "sourceHandle" not in edge or "targetHandle" not in edge:
            errors.append(f"{wf}/versions/{vnum}.json: edge {eid} missing sourceHandle/targetHandle")

    return errors, len(nodes), len(edges)


def iter_workflow_files(wdir):
    for dirpath, dirnames, filenames in os.walk(wdir):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
        for fn in sorted(filenames):
            if os.path.splitext(fn)[1] in IGNORE_EXTS:
                continue
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, wdir).replace(os.sep, "/")
            yield fp, rel


def process_workflow(wf, check_only=False):
    wdir = os.path.join(WORKFLOWS_DIR, wf)
    mpath = os.path.join(wdir, "manifest.json")
    zpath = os.path.join(WORKFLOWS_DIR, f"{wf}{PACK_EXT}")
    manifest = json.load(open(mpath, encoding="utf-8"))
    errors = []

    vfiles = sorted(
        glob.glob(os.path.join(wdir, "versions", "*.json")),
        key=lambda p: int(os.path.splitext(os.path.basename(p))[0]),
    )
    if not vfiles:
        return [f"{wf}: no versions/*.json found"], ""

    versions_meta = []
    latest_nodes, latest_edges, latest_steps = 0, 0, 0
    for vf in vfiles:
        vnum = int(os.path.splitext(os.path.basename(vf))[0])
        vdata = json.load(open(vf, encoding="utf-8"))
        verrs, ncnt, ecnt = validate_version_doc(wf, vnum, vdata)
        errors.extend(verrs)
        latest_nodes, latest_edges = ncnt, ecnt
        latest_steps = sum(
            1 for n in vdata.get("document", {}).get("nodes", []) if n.get("type") == "wfNode"
        )
        versions_meta.append({
            "n": vnum,
            "createdAt": vdata.get("createdAt", 0),
            "note": vdata.get("note", ""),
            "nodeCount": ncnt,
        })

    # Collect skills metadata
    skills_dir = os.path.join(wdir, "skills")
    new_skills = []
    if os.path.isdir(skills_dir):
        existing_sources = {s["name"]: s.get("source", "user-agents") for s in manifest.get("skills", [])}
        for sname in sorted(os.listdir(skills_dir)):
            spath = os.path.join(skills_dir, sname)
            if not os.path.isdir(spath) or sname in IGNORE_DIRS:
                continue
            files_meta = []
            for fp, rel in iter_workflow_files(spath):
                raw = read_bytes(fp)
                files_meta.append({
                    "path": rel,
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                })
            files_meta.sort(key=lambda x: x["path"])
            new_skills.append({
                "name": sname,
                "source": existing_sources.get(sname, "user-agents"),
                "files": files_meta,
            })

    if check_only:
        if manifest.get("kind") != PACK_KIND:
            errors.append(f"{wf}/manifest.json: kind={manifest.get('kind')} != {PACK_KIND}")
        if manifest.get("plugin") != DSH_PLUGIN_VERSION:
            errors.append(f"{wf}/manifest.json: plugin={manifest.get('plugin')} != {DSH_PLUGIN_VERSION}")
        if manifest.get("current") != versions_meta[-1]["n"]:
            errors.append(f"{wf}/manifest.json: current={manifest.get('current')} != {versions_meta[-1]['n']}")
        if manifest.get("versions") != versions_meta:
            errors.append(f"{wf}/manifest.json: versions metadata out of sync with versions/*.json")
        if manifest.get("skills", []) != new_skills:
            errors.append(f"{wf}/manifest.json: skills hashes/files out of sync with skills/")
        if not os.path.isfile(zpath):
            errors.append(f"{wf}: missing {os.path.basename(zpath)}")
        else:
            with zipfile.ZipFile(zpath, "r") as zf:
                expected = {f"{wf}/{rel}": read_bytes(fp) for fp, rel in iter_workflow_files(wdir)}
                actual = {n: zf.read(n) for n in zf.namelist() if not n.endswith("/")}
                if set(expected.keys()) != set(actual.keys()):
                    errors.append(f"{wf}{PACK_EXT}: file list differs from directory")
                else:
                    for k, v in expected.items():
                        if actual[k] != v:
                            errors.append(f"{wf}{PACK_EXT}: content differs for {k}")
        summary = f"[CHECK] {wf}: v{versions_meta[-1]['n']} ({latest_nodes} nodes / {latest_edges} edges)"
        catalog_item = None
        if os.path.isfile(zpath):
            zbytes = open(zpath, "rb").read()
            catalog_item = {
                "name": wf,
                "version": manifest.get("current", versions_meta[-1]["n"]),
                "nodeCount": latest_nodes,
                "edgeCount": latest_edges,
                "stepCount": latest_steps,
                "skills": [s["name"] for s in new_skills],
                "note": versions_meta[-1].get("note", ""),
                "file": f"workflows/{wf}{PACK_EXT}",
                "downloadUrl": f"{RAW_BASE_URL}/{urllib.parse.quote(wf + PACK_EXT)}",
                "sha256": hashlib.sha256(zbytes).hexdigest(),
                "bytes": len(zbytes),
                "updatedAt": manifest.get("exportedAt", ""),
            }
        return errors, summary, catalog_item

    # Sync manifest.json
    manifest["format"] = 1
    manifest["kind"] = PACK_KIND
    manifest["plugin"] = DSH_PLUGIN_VERSION
    manifest["exportedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    manifest["current"] = versions_meta[-1]["n"]
    manifest["versions"] = versions_meta
    manifest["skills"] = new_skills

    with open(mpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Pack .jbwf.zip
    file_count = 0
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp, rel in iter_workflow_files(wdir):
            zf.writestr(f"{wf}/{rel}", read_bytes(fp))
            file_count += 1

    zbytes = open(zpath, "rb").read()
    catalog_item = {
        "name": wf,
        "version": manifest["current"],
        "nodeCount": latest_nodes,
        "edgeCount": latest_edges,
        "stepCount": latest_steps,
        "skills": [s["name"] for s in new_skills],
        "note": versions_meta[-1].get("note", ""),
        "file": f"workflows/{wf}{PACK_EXT}",
        "downloadUrl": f"{RAW_BASE_URL}/{urllib.parse.quote(wf + PACK_EXT)}",
        "sha256": hashlib.sha256(zbytes).hexdigest(),
        "bytes": len(zbytes),
        "updatedAt": manifest["exportedAt"],
    }

    summary = (
        f"[PACKED] {wf}: plugin={DSH_PLUGIN_VERSION}, current=v{manifest['current']}, "
        f"nodes={latest_nodes}, edges={latest_edges}, zip_files={file_count}"
    )
    return errors, summary, catalog_item


def build_catalog(items):
    generated_at = max((item.get("updatedAt", "") for item in items), default="")
    return {
        "format": 1,
        "repository": "Minglink/dsh-workflows",
        "pluginVersion": DSH_PLUGIN_VERSION,
        "generatedAt": generated_at,
        "workflows": items,
    }


def main():
    parser = argparse.ArgumentParser(description="Validate and pack dsh-jailbreak-workflow .jbwf.zip workflows")
    parser.add_argument("--check", action="store_true", help="Read-only check mode (do not modify files)")
    args = parser.parse_args()

    all_errors = []
    catalog_items = []
    for wf in discover_workflows():
        errs, summary, item = process_workflow(wf, check_only=args.check)
        print(summary)
        for e in errs:
            print(f"  ERROR: {e}")
        all_errors.extend(errs)
        if item is not None:
            catalog_items.append(item)

    expected_catalog = build_catalog(catalog_items)
    if args.check:
        if not os.path.isfile(CATALOG_PATH):
            all_errors.append("catalog.json: missing (run python scripts/pack_workflows.py)")
        else:
            actual_catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))
            if actual_catalog != expected_catalog:
                all_errors.append("catalog.json: out of sync with packed .jbwf.zip workflows")
    else:
        with open(CATALOG_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump(expected_catalog, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"[CATALOG] catalog.json ({len(catalog_items)} workflows)")

    if all_errors:
        print(f"\nFailed with {len(all_errors)} error(s).")
        sys.exit(1)
    print("\nAll workflows passed validation.")


if __name__ == "__main__":
    main()
