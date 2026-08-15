---
name: job-evaluation
description: Score a discovered job against the user's profile and preferences using a configurable weighted rubric, and return an APPLY/CONSIDER/SKIP recommendation with reasoning. Use when the user wants to evaluate, score, or rank discovered jobs, or after job-discovery finds new postings.
---

# Job evaluation

Decides whether a discovered job is worth pursuing. Never runs before `/job-discovery` has
produced normalized postings, and never runs a browser or writes application content — this
skill only reads, reasons, and scores.

## Step 0 — Never re-recommend an already-applied job

Before evaluating, check `jobs/applied/` (and `data/applications.json` if it exists) for this
job's id. If the user has already applied, skip evaluation and say so — do not produce a new
recommendation for it unless the user explicitly asks to re-evaluate.

## Step 1 — Load inputs

- `profile/profile.json`, `profile/resume.md` — the user's background.
- `profile/portfolio/projects.json` — via `/portfolio-retrieval`, not a raw read, so evidence
  lookups stay consistent with how `/application-answer` will later cite the same projects.
- `profile/preferences.json` — target roles, locations, salary floor, industries to
  prioritize/avoid, companies to avoid, and `scoring_weights`.
- The job itself from `jobs/discovered/<id>.json`.

## Step 2 — Score each category (0–100)

Default categories and weights (all configurable in `profile/preferences.json` →
`scoring_weights`; do not hardcode these as permanent — always read the live config):

| Category | Default weight | What it measures |
|---|---|---|
| `role_fit` | 25% | How closely the posting's responsibilities/requirements match the user's actual skills and experience level (from `profile.json` + portfolio, not just title match). |
| `career_upside` | 20% | Scope growth, seniority trajectory, mentorship/leadership surface versus the user's current role. |
| `design_maturity` | 15% | Signals of design practice quality at the company — dedicated design org, research function, design system, design in the product narrative — versus "design" being an afterthought in the posting. |
| `ai_relevance` | 15% | How much the role involves AI-assisted design workflows or AI-facing product surface, matched against `profile.json` → `ai_relevant_experience`. |
| `compensation` | 10% | Posted salary vs. `preferences.json` → `salary_minimum`. Score 0 if no salary is posted **and** treat that as a listed weakness — don't silently skip the category. |
| `location` | 10% | Match against `preferred_locations` / `remote_preference`. |
| `personal_interest` | 5% | Industry match against `industries.prioritize` / `industries.avoid`, and company match against `companies.prioritize` / `companies.avoid`. |

Score each category on evidence: quote or reference the specific line in the job description
and the specific fact in the profile/portfolio that justifies the number. A subscore without a
stated reason is not usable — the point of this step is that the final recommendation can be
audited later.

## Step 3 — Compute the weighted score

```
echo '{"role_fit": 85, "career_upside": 70, "design_maturity": 60, "ai_relevance": 90,
       "compensation": 50, "location": 100, "personal_interest": 75}' \
  | python3 scripts/score_job.py
```

The script reads `scoring_weights` and `recommendation_thresholds` from
`profile/preferences.json`, validates weights sum to 1.0, and returns the weighted `score` (0-100)
and `recommendation` (`APPLY` / `CONSIDER` / `SKIP`). Use its output — don't hand-compute the
weighted average yourself, so the arithmetic can't silently drift from the config.

## Step 4 — Gather qualitative output

Alongside the score, produce:
- **strengths** — the strongest 2-4 matches between the user and this role.
- **weaknesses** — real gaps, stated plainly (e.g. "posting wants 3+ years of B2B SaaS; user's
  SaaS experience is at an early-stage startup, not enterprise").
- **risks** — things that aren't disqualifying but are worth flagging (short posted timeframe
  suggesting urgency/backfill, vague equity-heavy comp, a company on a layoffs watchlist if
  known).
- **missing_requirements** — requirements the profile/portfolio has no evidence for at all.
- **relevant_portfolio_projects** — call `/portfolio-retrieval` with the job's key requirements
  and list which projects came back as strong evidence. Don't guess at relevance yourself when a
  dedicated retrieval skill exists for exactly this.
- **reasoning** — 3-5 sentences, written for the user, explaining the recommendation in plain
  language, not a restatement of the subscores.

## Output format

```
SCORE: 82/100
RECOMMENDATION: APPLY

STRENGTHS:
- ...

WEAKNESSES:
- ...

RISKS:
- ...

MISSING REQUIREMENTS:
- ...

RELEVANT PORTFOLIO PROJECTS:
- ...

REASONING:
...
```

## Step 5 — Move on APPLY/CONSIDER

If the recommendation is `APPLY` or `CONSIDER` and the user wants to proceed, move the job file
from `jobs/discovered/<id>.json` to `jobs/shortlisted/<id>.json`, adding the score, subscores,
and recommendation to the saved record, and set `"status": "SHORTLISTED"`. `SKIP` jobs stay in
`jobs/discovered/` (don't delete — the user may want to review skipped jobs later) but should be
excluded from future recommendation runs unless the user asks to revisit them.

## Non-goals

- Does not generate application answers (`/application-answer`).
- Does not open a browser or touch any ATS (`/browser-application`).
- Does not permanently fix the rubric weights — they live in `profile/preferences.json` and are
  meant to be edited per user.
