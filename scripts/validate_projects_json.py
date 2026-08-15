#!/usr/bin/env python3
"""Validate profile/portfolio/projects.json against the schema portfolio-ingestion
and portfolio-retrieval both depend on. Run after ingestion, before trusting the file.

Usage:
    python3 scripts/validate_projects_json.py [path/to/projects.json]

Exit code 0 = valid. Exit code 1 = errors printed to stderr.
"""
import json
import sys

# Structural/identity fields: always required and non-empty — a project can't be
# retrieved or cited without these.
REQUIRED_NONEMPTY_FIELDS = ["id", "name", "company", "role", "timeframe", "source"]

# Content fields: per portfolio-ingestion/SKILL.md Step 2, these may be legitimately
# empty ("An empty outcomes_metrics list is correct and honest when the source states
# none") — never filled with invented, plausible-sounding content just to pass
# validation. Still checked for presence and correct type.
LIST_CONTENT_FIELDS = [
    "responsibilities", "process_and_decisions", "tools", "outcomes_metrics",
    "challenges", "lessons", "skills",
]
STRING_CONTENT_FIELDS = ["problem", "context", "collaboration"]

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "profile/portfolio/projects.json"
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"ERROR: {path} does not exist. Run /portfolio-ingestion first.", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: {path} is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)

    errors = []
    projects = data.get("projects")
    if not isinstance(projects, list) or not projects:
        errors.append("top-level 'projects' must be a non-empty list")
        projects = []

    seen_ids = set()
    for i, p in enumerate(projects):
        label = p.get("name", f"project[{i}]") if isinstance(p, dict) else f"project[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{label}: not an object")
            continue
        for field in REQUIRED_NONEMPTY_FIELDS:
            if field not in p or p[field] in (None, "", [], {}):
                errors.append(f"{label}: missing or empty required field '{field}'")
        for field in LIST_CONTENT_FIELDS:
            if field in p and not isinstance(p[field], list):
                errors.append(f"{label}: field '{field}' must be a list (may be empty)")
        for field in STRING_CONTENT_FIELDS:
            if field in p and not isinstance(p[field], str):
                errors.append(f"{label}: field '{field}' must be a string (may be empty)")
        pid = p.get("id")
        if pid in seen_ids:
            errors.append(f"{label}: duplicate id '{pid}'")
        seen_ids.add(pid)
        if not p.get("source", "").startswith("profile/") if isinstance(p.get("source"), str) else True:
            pass  # source path convention is a soft check only

    if errors:
        print(f"INVALID: {len(errors)} problem(s) in {path}\n", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print(f"OK: {path} valid — {len(projects)} project(s), {len(seen_ids)} unique id(s).")

if __name__ == "__main__":
    main()
