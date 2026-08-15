#!/usr/bin/env python3
"""Enumerate raw portfolio source files so an agent knows exactly what to read.

Deliberately does NOT attempt text/PDF/image extraction itself — Claude Code's
Read tool already handles markdown, HTML, plain text, PDF, and image files
natively (including vision on images/PDFs), which is more reliable than a
bundled parser. This script's only job is discovery: list what exists so
nothing gets missed, and flag file types the ingestion skill should handle
with extra care.

Usage:
    python3 scripts/list_portfolio_sources.py [root_dir]

Output: JSON to stdout — a flat list of {path, ext, size_bytes, kind}.
"""
import glob
import json
import os
import sys

TEXTLIKE = {".md", ".markdown", ".txt", ".html", ".htm"}
DOC = {".pdf"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

def classify(ext):
    ext = ext.lower()
    if ext in TEXTLIKE:
        return "text"
    if ext in DOC:
        return "document"
    if ext in IMAGE:
        return "image"
    return "unknown"

def main():
    roots = sys.argv[1:] or (
        ["profile/portfolio/raw"]
        + glob.glob("profile/resume.*")
        + glob.glob("profile/linkedin.*")
    )
    results = []
    for root in roots:
        if not os.path.exists(root):
            continue
        if os.path.isfile(root):
            ext = os.path.splitext(root)[1]
            results.append({
                "path": root,
                "ext": ext,
                "size_bytes": os.path.getsize(root),
                "kind": classify(ext),
            })
            continue
        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                if fname.startswith("."):
                    continue
                full = os.path.join(dirpath, fname)
                ext = os.path.splitext(fname)[1]
                results.append({
                    "path": full,
                    "ext": ext,
                    "size_bytes": os.path.getsize(full),
                    "kind": classify(ext),
                })
    unknown = [r for r in results if r["kind"] == "unknown"]
    print(json.dumps({
        "sources": sorted(results, key=lambda r: r["path"]),
        "count": len(results),
        "unknown_kind_warning": [r["path"] for r in unknown] if unknown else None,
    }, indent=2))

if __name__ == "__main__":
    main()
