---
name: portfolio-ingestion
description: Read a designer's portfolio, resume, and LinkedIn profile and convert them into a structured, cited, searchable knowledge base (profile/portfolio/projects.json). Use when the user wants to import, ingest, or re-index their portfolio, or when profile/portfolio/projects.json is missing/stale relative to the raw source material.
---

# Portfolio ingestion

Converts unstructured career material into `profile/portfolio/projects.json` — the single
source of truth every other skill in this system reads from. Nothing downstream reads raw
portfolio files directly; they all read this file.

This skill does the work once, carefully. Everything after it (`portfolio-retrieval`,
`application-answer`, `application-personalization`) trusts this output completely, so
extraction quality and source citation here determine whether every later claim about the
user is truthful.

## Step 0 — Collect inputs (first run only)

If `profile/portfolio/raw/` is empty or missing and no resume/LinkedIn material exists under
`profile/`, this is a first run. Before doing anything else, ask the user for three things:

1. **Portfolio** — a hosted portfolio URL, or files (case study docs, PDFs, exported HTML,
   screenshots) to save into `profile/portfolio/raw/`.
2. **Resume** — as a PDF or PNG/JPG. Save it to `profile/resume.pdf` or `profile/resume.png`.
   Do not ask the user to retype it as markdown — read the file directly (see Step 1).
3. **LinkedIn** — LinkedIn blocks automated scraping and sits behind a login wall, so do not
   attempt to fetch it with a browser tool. Ask the user to either:
   - paste their profile URL for you to reference manually, or
   - export it themselves via LinkedIn → "Save to PDF" and save that file to
     `profile/linkedin.pdf`.

If a portfolio URL is given instead of files, fetch it with WebFetch and save the extracted
text into `profile/portfolio/raw/portfolio-site.md` before proceeding to Step 1, so there is
always a durable, re-readable local source — don't re-fetch the live site on every ingestion
run.

Skip this step entirely on re-runs where source material already exists; just re-ingest
whatever is present (see "Re-running / incremental ingestion" below).

## Step 1 — Discover source material

Run:

```
python3 scripts/list_portfolio_sources.py
```

This enumerates every file under `profile/portfolio/raw/`, plus `profile/resume.*` and
`profile/linkedin.*`, classified as `text`, `document` (PDF), or `image`. It does not extract
content — it only tells you what to read next so nothing gets missed.

Read every listed file with the `Read` tool:
- `text` files (`.md`, `.html`, `.txt`) — read directly.
- `document` files (`.pdf`) — Read handles PDFs natively; for resumes/decks over ~10 pages,
  pass a `pages` range and read in chunks.
- `image` files (`.png`, `.jpg`) — Read renders images for vision; extract every fact visible
  (roles, dates, project names, described outcomes) exactly as written, don't paraphrase
  numbers or titles.

If `unknown_kind_warning` lists any files, read them anyway if plausible (e.g. `.docx`, `.key`)
and note in that project's `source` field that extraction quality may be lower.

## Step 2 — Extract, one project at a time

For **every distinct project, role, or case study** found across all sources, extract:

| Field | Notes |
|---|---|
| `id` | kebab-case slug, unique |
| `name` | project/case-study name |
| `company` | employer or client |
| `role` | title held during this project |
| `timeframe` | `{"start": "YYYY-MM", "end": "YYYY-MM"}` (`"present"` allowed for end) |
| `problem` | what was broken/needed, in the source's own framing |
| `context` | situation before the work started |
| `responsibilities` | list — what the user personally owned |
| `process_and_decisions` | list — key decisions and why, in enough detail to be usable as evidence later |
| `collaboration` | who they worked with and how |
| `tools` | list of named tools/technologies |
| `outcomes_metrics` | list — **only** numbers/outcomes the source actually states; never estimate or round up |
| `challenges` | list |
| `lessons` | list |
| `skills` | list — competencies this project demonstrates (used for retrieval matching) |
| `evidence` | list of `{type, description, source}` — screenshots, docs, links mentioned |
| `source` | file path this project was primarily extracted from |
| `additional_sources` | list of other file paths that contributed facts to this project, if any |
| `extraction_confidence` | `high` \| `medium` \| `low` — `low` if the source was sparse, image-only with hard-to-read text, or ambiguous |

**Do not summarize away detail.** This file is a retrieval corpus, not a reader-facing document.
A process decision like "chose a conservative confidence threshold that favored false positives
over false negatives, based on precision/recall data" is far more useful downstream than
"tuned the model." Keep the source's specificity.

**Every fact must trace to a source.** If you cannot point to where a claim came from, do not
include it. If the resume says a metric but the case study doesn't (or vice versa), include it
once and cite whichever source stated it.

**Never invent.** If a section has no evidence in any source (e.g. no stated outcome/metric for
a project), leave that list empty or omit the field — do not fill it with a plausible-sounding
placeholder. An empty `outcomes_metrics` list is correct and honest when the source states none.

## Step 3 — Write and validate

Merge all extracted projects into `profile/portfolio/projects.json`:

```json
{
  "generated_at": "<ISO 8601 timestamp>",
  "source_root": "profile/portfolio/raw",
  "projects": [ /* one object per project, per the schema above */ ]
}
```

Then validate:

```
python3 scripts/validate_projects_json.py
```

Fix any reported errors (missing required fields, duplicate ids) before finishing. Report to
the user: how many projects were extracted, from how many source files, and any project with
`extraction_confidence: "low"` so they know where to add more source material.

## Re-running / incremental ingestion

If `profile/portfolio/projects.json` already exists, don't discard it. Re-run discovery, diff
against `source` / `additional_sources` already recorded, and only re-extract projects whose
underlying files changed or are new. Preserve `id`s across re-runs so downstream references
(applications that cite a project) don't break.

## Non-goals

- This skill does not decide which project is relevant to which job — that's
  `/portfolio-retrieval`.
- This skill does not write application answers — that's `/application-answer`.
- This skill does not judge design quality — it extracts what the source says, faithfully.
