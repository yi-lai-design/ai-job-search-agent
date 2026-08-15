---
name: job-discovery
description: Discover recently posted design jobs from Greenhouse, Lever, Ashby, and LinkedIn, normalize them into a common schema, deduplicate, and save new postings to jobs/discovered/. Use when the user wants to find new job postings, run a job search, or refresh discovered jobs.
---

# Job discovery

Finds postings. Does **not** decide whether they're worth applying to — that's
`/job-evaluation`. Keeping discovery dumb-but-thorough and evaluation smart-but-separate means
a bad search doesn't silently bias which jobs get scored, and a change to the scoring rubric
never has to touch the search logic.

## Sources and how each is queried

Prioritize the public, structured sources over scraping — they're reliable, don't require
login, and are meant for programmatic consumption (job aggregators use the same endpoints).

| Source | Method |
|---|---|
| **Greenhouse** | Public board API: `https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true`. No auth needed. `board_token` is the company's slug (often visible in their careers URL, e.g. `boards.greenhouse.io/{board_token}`). |
| **Lever** | Public postings API: `https://api.lever.co/v0/postings/{company}?mode=json`. No auth needed. |
| **Ashby** | Public job board API: `https://api.ashbyhq.com/posting-api/job-board/{board_name}`. No auth needed. |
| **Workday** | No stable public API — lower priority. If a specific company target uses Workday, fetch their careers search page with WebFetch and extract listings from the rendered content; treat as best-effort. |
| **LinkedIn** | **Never automate login or scrape the authenticated feed** — that violates LinkedIn's terms and this system must not do it. Use `WebSearch` to find public LinkedIn job posting URLs (e.g. `site:linkedin.com/jobs "Product Designer" "Toronto"`) as a discovery signal only; treat results as leads to note, not a bulk source to crawl. |
| **Company boards you don't know the token for** | Use `WebSearch` for `"<company>" careers greenhouse.io` / `lever.co` / `ashbyhq.com` to find the board token, then hit that ATS's API directly. |

## Step 1 — Load search configuration

Read `profile/preferences.json`. Use `target_roles`, `seniority`, `preferred_locations`,
`remote_preference`, `posting_age_days_max`, and `job_sources` (which sources are enabled) to
scope the search. Don't search sources the user disabled.

If the user gave an ad hoc request instead ("find me AI design jobs at Series B startups"),
treat that as a one-off override of `target_roles`/`industries` for this run only — don't write
it back to `preferences.json` unless asked.

## Step 2 — Query each enabled source

For Greenhouse/Lever/Ashby: you need company board tokens. Either the user maintains a list
(ask if none exists yet — this is worth caching in `data/known_boards.json` as
`{"greenhouse": ["token1", ...], "lever": [...], "ashby": [...]}` so future runs don't
re-discover the same companies from scratch), or discover candidates via WebSearch for the
target roles and industries, then resolve each candidate company to a board token.

Fetch each board's job list, filter to postings whose title matches `target_roles` (fuzzy — "
Senior Product Designer" should match a `target_roles` entry of "Product Designer" too) and
whose posted date is within `posting_age_days_max`.

## Step 3 — Normalize

Every result becomes:

```json
{
  "title": "",
  "company": "",
  "location": "",
  "remote": "",
  "salary": "",
  "posted_date": "",
  "description": "",
  "source": "",
  "application_url": "",
  "company_url": ""
}
```

Notes on filling this in honestly:
- `salary` — only fill from an explicit posted range. Leave `""` if not stated; do not estimate.
- `remote` — normalize to `"remote"` / `"hybrid"` / `"onsite"` / `""` if unclear.
- `posted_date` — ISO `YYYY-MM-DD` where the source provides it; if a source only gives relative
  text ("3 days ago"), resolve it against today's date rather than storing the relative string.
- `source` — which of `greenhouse` / `lever` / `ashby` / `workday` / `linkedin` / `web_search`.
- `description` — keep the full posting text; downstream skills (`job-evaluation`,
  `application-answer`) need the real requirements, not a trimmed summary.

## Step 4 — Deduplicate

Collect the run's normalized jobs into a JSON array and pipe them through:

```
python3 scripts/dedupe_jobs.py < new_jobs.json
```

This assigns each job a stable `id` (hash of company+title+application_url) and filters out
anything already present in `jobs/discovered/`, `jobs/shortlisted/`, or `jobs/applied/` — so a
job the user already discovered, shortlisted, or applied to is never re-surfaced as new.

## Step 5 — Save

Write each job in the `new_jobs` output as its own file: `jobs/discovered/<id>.json`, with
`"status": "DISCOVERED"` and `"discovered_date"` (today, ISO format) added.

## Report

Tell the user: how many sources were queried, how many raw postings seen, how many new
(non-duplicate) postings saved, and how many were filtered as duplicates. This is discovery
output only — no scoring or recommendation happens here.

## Non-goals

- Does not score or rank jobs (`/job-evaluation`).
- Does not open application forms (`/browser-application`).
- Does not decide a job is worth pursuing — every non-duplicate match gets saved; filtering by
  quality happens in evaluation, not discovery.
