---
name: browser-application
description: Open a job's application form in the browser, map known user information to fields, answer application questions via application-answer, upload documents, and submit when authorized. Use after application-personalization has prepared materials for a shortlisted job.
---

# Browser application

> **Status:** Implemented and demonstrated on two real, live application forms on two different
> ATS platforms (a Greenhouse-hosted multi-page wizard and an Ashby-hosted single-page form) —
> form inspection, field mapping from `profile.json`, resume upload, multi-page navigation, and
> submission all worked on both, confirming the approach generalizes rather than being tuned to
> one vendor's form shape. Real issues found and worked around, recorded in each run's field
> log: (1) an ATS's typeahead fields can silently auto-match to a wrong-but-real entity (e.g. a
> school name resolving to a different, similarly-named real institution) — always inspect the
> match, don't trust a non-empty result; (2) programmatic value-setting on some ATS's custom
> combobox/select pairs doesn't reliably persist — use real click-based selection and verify
> with a screenshot; (3) month/year date inputs sometimes require the month and year segments to
> be clicked and typed as two separate actions, not one combined string.

## Input

`applications/<job_id>.json` (from `/application-personalization`) plus the job's
`application_url`.

## Workflow

1. **Open** the `application_url` in a new tab.
2. **Identify the ATS** (Greenhouse/Lever/Ashby/Workday/other) from the URL/DOM — this determines
   which field-mapping adapter to use. Build adapters per-ATS rather than assuming a universal
   form shape; they genuinely differ (Workday's multi-page wizard vs. Greenhouse's single-page
   form vs. Ashby's embedded widget).
3. **Inspect the form** with `read_page` before touching anything — enumerate every field, its
   label, type, and whether it's required.
4. **Map known fields** (name, email, phone, location, links, resume upload, LinkedIn URL) from
   `profile/profile.json` directly — no generation needed for these.
5. **Answer open questions** by calling `/application-answer` per question — reuse the answers
   already prepared in `applications/<job_id>.json` when the question matches; only call fresh
   if the form asks something not anticipated.
6. **Upload documents** — resume (`preferred_resume` from preferences), and portfolio/cover
   letter when the form supports it.
7. **Handle multi-page forms** — re-run form inspection after each page transition; never assume
   page 2's fields without reading them.
8. **Never blindly fill an ambiguous field.** If a field's purpose isn't clear from its label/
   context, stop and ask the user rather than guessing — a wrong guess here is user-visible and
   hard to take back.
9. **Detect errors** (validation messages, failed uploads) and retry recoverable failures
   (e.g. a transient upload failure) up to a small fixed number of times; don't loop
   indefinitely.
10. **Stop and report** when a workflow can't be safely completed (CAPTCHA, login wall, a
    question with no supporting evidence and no way to leave it blank, an ATS pattern with no
    adapter yet).
11. **Submit only when authorized** — see the mode contract below. Submission is irreversible;
    treat it with the same care as any other hard-to-reverse action.

## Mode contract (shared with `/application-review`)

- **REVIEW** (default): stop before the final submit action; hand off to
  `/application-review` and wait for explicit user approval.
- **AUTO**: submit immediately once `/application-review`'s safety checks all pass, no user
  pause. Only run in this mode if the user has explicitly configured
  `preferences.json → automatic_submission_mode: "AUTO"`.

## Field log (write to `data/field_log/<job_id>.jsonl`, one line per action)

```json
{"page": 1, "field": "LinkedIn URL", "value": "https://linkedin.com/in/...", "source": "profile.json", "action": "fill", "result": "ok"}
```

Every fill/upload/click that touches the form gets a line. This is what makes a failed or
disputed application debuggable after the fact.

## Non-goals

- Does not generate answer text itself (`/application-answer`).
- Does not decide whether a job is worth applying to (`/job-evaluation` already did).
- Does not skip `/application-review` in REVIEW mode for any reason.
