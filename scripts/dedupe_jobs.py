#!/usr/bin/env python3
"""Assign stable ids to newly discovered jobs and filter out ones already known.

A job's identity is company + role + application_url, hashed — not just the URL, since
some ATSs reuse tracking-parameter-laden URLs across postings, and not just company+role,
since a company can legitimately repost the same title later.

Reads a JSON array of normalized job objects (the schema in job-discovery/SKILL.md) from
stdin. Scans jobs/discovered/, jobs/shortlisted/, jobs/applied/ for existing job ids.

Usage:
    cat new_jobs.json | python3 scripts/dedupe_jobs.py

Output (stdout): {"new_jobs": [...with "id" assigned...], "duplicate_count": N,
                   "duplicate_ids": [...]}
"""
import hashlib
import json
import os
import re
import sys

JOB_DIRS = ["jobs/discovered", "jobs/shortlisted", "jobs/applied"]

def slugify(text):
    text = (text or "").lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:40]

def make_id(job):
    key = f"{job.get('company','')}|{job.get('title','')}|{job.get('application_url','')}"
    h = hashlib.sha256(key.encode()).hexdigest()[:8]
    return f"{slugify(job.get('company'))}-{slugify(job.get('title'))}-{h}"

def existing_ids():
    ids = set()
    for d in JOB_DIRS:
        if not os.path.isdir(d):
            continue
        for fname in os.listdir(d):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(d, fname)
            try:
                with open(path) as f:
                    data = json.load(f)
                ids.add(data.get("id") or os.path.splitext(fname)[0])
            except (json.JSONDecodeError, OSError):
                continue
    return ids

def main():
    raw = sys.stdin.read()
    try:
        jobs = json.loads(raw)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"invalid JSON on stdin: {e}"}), file=sys.stderr)
        sys.exit(1)

    if not isinstance(jobs, list):
        print(json.dumps({"error": "expected a JSON array of job objects"}), file=sys.stderr)
        sys.exit(1)

    known = existing_ids()
    new_jobs = []
    duplicate_ids = []
    seen_this_batch = set()

    for job in jobs:
        jid = make_id(job)
        if jid in known or jid in seen_this_batch:
            duplicate_ids.append(jid)
            continue
        seen_this_batch.add(jid)
        job_with_id = {"id": jid, **job}
        new_jobs.append(job_with_id)

    print(json.dumps({
        "new_jobs": new_jobs,
        "duplicate_count": len(duplicate_ids),
        "duplicate_ids": duplicate_ids,
    }, indent=2))

if __name__ == "__main__":
    main()
