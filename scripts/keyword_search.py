#!/usr/bin/env python3
"""Shortlist candidate projects from projects.json for a retrieval query.

This is a cheap, deterministic pre-filter — NOT the final relevance judgment.
portfolio-retrieval uses this to narrow a large projects.json down to a
handful of candidates, then reads those candidates in full and applies
semantic judgment (does this evidence actually answer the question, and how
strongly) which a keyword scorer cannot do on its own.

Usage:
    python3 scripts/keyword_search.py "<query>" [path/to/projects.json] [top_n]

Output: JSON list of {id, name, score, matched_fields} to stdout, sorted
descending by score.
"""
import json
import re
import sys

FIELD_WEIGHTS = {
    "name": 3,
    "role": 2,
    "skills": 3,
    "tools": 2,
    "problem": 1,
    "context": 1,
    "responsibilities": 2,
    "process_and_decisions": 2,
    "outcomes_metrics": 2,
    "challenges": 1,
    "lessons": 1,
    "collaboration": 1,
    "company": 1,
}

def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

def field_text(value):
    if isinstance(value, list):
        return " ".join(str(v) for v in value)
    if isinstance(value, dict):
        return " ".join(str(v) for v in value.values())
    return str(value or "")

def main():
    if len(sys.argv) < 2:
        print("usage: keyword_search.py <query> [projects.json] [top_n]", file=sys.stderr)
        sys.exit(1)
    query = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else "profile/portfolio/projects.json"
    top_n = int(sys.argv[3]) if len(sys.argv) > 3 else 5

    query_terms = tokenize(query)
    if not query_terms:
        print(json.dumps([]))
        return

    with open(path) as f:
        data = json.load(f)

    results = []
    for p in data.get("projects", []):
        score = 0.0
        matched_fields = []
        for field, weight in FIELD_WEIGHTS.items():
            text = field_text(p.get(field))
            terms = tokenize(text)
            overlap = query_terms & terms
            if overlap:
                score += weight * len(overlap)
                matched_fields.append(field)
        if score > 0:
            results.append({
                "id": p.get("id"),
                "name": p.get("name"),
                "score": round(score, 2),
                "matched_fields": matched_fields,
            })

    results.sort(key=lambda r: r["score"], reverse=True)
    print(json.dumps(results[:top_n], indent=2))

if __name__ == "__main__":
    main()
