---
name: portfolio-retrieval
description: Given a job requirement, ATS question, competency, or keyword, find and return the strongest relevant evidence from the user's ingested portfolio (profile/portfolio/projects.json). Use whenever another skill or the user needs to know "what evidence do we have for X" — this skill retrieves evidence only, it does not write answers.
---

# Portfolio retrieval

Finds the strongest evidence for a query. Does not generate prose answers — that's
`/application-answer`. Keeping retrieval separate from generation means the evidence-selection
step can be inspected and trusted on its own, before any writing happens.

## Input

One of:
- a job requirement ("5+ years of design systems experience")
- a full application question ("Tell us about a time you used AI to improve your design process")
- a named competency ("cross-functional collaboration")
- a bare keyword ("Figma", "0→1")

Plus, if available, the job description for context on what the employer actually means by the
query (a "0→1" requirement at a 10-person startup reads differently than at a 500-person co).

## Step 1 — Load and validate

Confirm `profile/portfolio/projects.json` exists. If missing, tell the user to run
`/portfolio-ingestion` first — do not attempt to answer from memory or guess at project details.

## Step 2 — Shortlist

Run:

```
python3 scripts/keyword_search.py "<query>" profile/portfolio/projects.json 5
```

This returns up to 5 candidate projects ranked by keyword overlap. It's a cheap pre-filter, not
the final answer — a project can be the best semantic match while scoring lower on raw keyword
overlap (e.g. a question about "ambiguity" might be best answered by a project whose source text
says "no formal handoff process" without using the word "ambiguity" itself).

If the shortlist looks thin (few/no matches, or the query uses different vocabulary than the
portfolio does — e.g. "0→1" vs "greenfield"), also read `projects.json` in full rather than
trusting the keyword shortlist alone. Portfolios are small enough that reading everything is
cheap; missing the best evidence because of a vocabulary mismatch is the actual failure mode to
avoid.

## Step 3 — Judge relevance

For each shortlisted (or full-read) project, decide:
- Does this project's `problem`/`process_and_decisions`/`outcomes_metrics`/`challenges` actually
  answer the query, or does it just share a keyword with it?
- Is there a single strongest project, or do multiple projects each supply a piece of the answer
  (common for broad competency questions like "cross-functional collaboration")?
- What's the confidence: **High** (direct, specific evidence), **Medium** (relevant but partial
  or requires some inference), **Low** (tangential — only return if nothing better exists, and
  say so).

If no project provides genuine evidence, say so explicitly. Returning "no strong evidence found"
is the correct output when it's true — this is what keeps `/application-answer` from fabricating
claims downstream.

## Output format

```
PROJECT:
<project name>

EVIDENCE:
<the specific fact(s) from the project that answer the query — quote or closely paraphrase
process_and_decisions / outcomes_metrics / challenges, not the summary>

RELATED EXPERIENCE:
<other projects that supply supporting or secondary evidence, if any — one line each>

CONFIDENCE:
High | Medium | Low

SOURCE:
<the project's `source` field — file path>
```

For queries where multiple projects are genuinely relevant, repeat the block per project in
descending confidence order rather than picking one arbitrarily.

## Worked example

QUESTION: "Tell us about a time you used AI to improve your design process."

```
PROJECT:
Camino Design System

EVIDENCE:
Used Claude and Figma's AI plugin to generate first-draft component variant sets (size × state ×
emphasis combinations) from a written spec, cutting first-draft production from an estimated 3
days to under a day for the initial button and form-field sets. Also set up a design-review
ritual where new component proposals were first critiqued by an LLM against the written token
spec and accessibility contrast rules before human review.

RELATED EXPERIENCE:
AI-Assisted Vehicle Damage Inspection — used Claude to draft and iterate staff-facing microcopy
explaining model confidence in plain language.

CONFIDENCE:
High

SOURCE:
profile/portfolio/raw/camino-design-system.md
```

## Non-goals

- Does not write the final application answer (`/application-answer`).
- Does not score job fit (`/job-evaluation`).
- Does not modify `projects.json` — read-only.
