---
name: application-personalization
description: Assemble the complete set of tailored materials for one job — resume emphasis, cover letter when appropriate, short and long-form answers, and relevant portfolio projects. Use once a job is shortlisted (score APPLY/CONSIDER) and the user wants materials prepared.
---

# Application personalization

> **Status:** Implemented and demonstrated end-to-end against a real shortlisted job — see
> `applications/*.json` for the output shape once a real application has been prepared. Resume
> emphasis and internal summary were assembled before the live form was inspected; the
> cover-letter/answers decision was confirmed empty only after the real form confirmed neither
> was needed, not assumed in advance.

Assembles materials for one job. It is a **coordinator**, not a writer — every piece of written
content it produces should come from `/application-answer` (for question-shaped content) so
there is exactly one place in the system that generates prose about the user, and exactly one
place that enforces "evidence before generation."

## Input

A shortlisted job (`jobs/shortlisted/<id>.json`) plus its `/job-evaluation` output
(`relevant_portfolio_projects`, `strengths`, `weaknesses`).

## Workflow

1. **Resume emphasis** — not a rewrite. Identify which existing resume bullets (from
   `profile/resume.md`) are most relevant to this job and note an emphasis order; if the user
   maintains multiple resume variants (`profile/resume-*.md`), pick the best-fitting one and say
   why. Never invent a new bullet not already in the base resume.
2. **Cover letter (only when the ATS requests one or the user asks)** — treat each paragraph as
   an answer to an implicit question ("why this company", "why you're qualified") and generate
   it through `/application-answer` so the same evidence-before-generation discipline applies.
3. **Application summary** — a short internal note (not shown to the employer) for
   `/application-review`: which projects were used, what the resume emphasis was, and why.
4. **Short and long-form ATS responses** — for every known question on the application (from
   `/browser-application`'s form inspection, or a manually supplied question list), call
   `/application-answer` once per question.
5. **Relevant portfolio projects** — carry forward from `/job-evaluation`'s
   `relevant_portfolio_projects`, don't re-derive.

## Output

```json
{
  "job_id": "...",
  "resume_variant_used": "profile/resume.md",
  "resume_emphasis": ["bullet or theme to lead with", "..."],
  "cover_letter": "... | null",
  "answers": [ /* one application-answer output per question */ ],
  "portfolio_projects_used": ["Camino Design System"],
  "internal_summary": "..."
}
```

Write this to `applications/<job_id>.json` — this becomes the input to `/application-review`.

## Constraint

**Do not rewrite experience to match keywords.** If a job wants "enterprise SaaS" and the
user's experience is startup SaaS, say so honestly in `resume_emphasis`/answers rather than
reframing startup work with enterprise-sounding language it doesn't support.

## Non-goals

- Does not write prose directly — delegates all question-shaped content to
  `/application-answer`.
- Does not touch a browser or submit anything (`/browser-application`, `/application-review`).
