---
name: application-review
description: Produce a concise pre-submission review of a prepared application and gate submission behind user approval (REVIEW mode, default) or automated safety checks (AUTO mode). Use before any application is submitted.
---

# Application review

> **Status:** Implemented and demonstrated on two real applications — all five safety checks
> passed both times and the verdict was READY TO SUBMIT. On the first-ever run of the
> submission path, the pause-for-approval behavior was enforced regardless of
> `automatic_submission_mode: "AUTO"`, as a one-time first-run safety measure, not a bug in the
> AUTO logic itself. After watching that run go correctly, the user asked for straight-through
> AUTO behavior (no extra pause) going forward — see `preferences.json → automatic_submission_mode`.

## Input

`applications/<job_id>.json`, the `/job-evaluation` score for the job, and the field log
`/browser-application` produced up to (but not including) submission.

## Safety checks (all must pass before AUTO can submit, or before REVIEW shows "ready")

- Resume attached and matches `preferences.json → preferred_resume` (or an intentional variant).
- Every required ATS question has an answer with `confidence` of High or Medium — Low-confidence
  or missing answers block auto-submission and must be flagged.
- No `unsupported_claims` remain on any answer.
- Job is not already in `jobs/applied/` (no accidental double-apply).
- `/browser-application`'s field log shows no unresolved errors.

## Output

```
JOB:
<Company> — <Role>

SCORE:
<score>/100

WHY:
- <3-5 reasons from job-evaluation's strengths/reasoning>

APPLICATION:
Resume: ready | missing
Portfolio: relevant | thin
ATS questions: answered (n/n) | incomplete
Cover letter: ready | not required | missing

EVIDENCE:
- <projects used, from application-personalization>

RISK:
- <anything unusual: low-confidence answer, missing salary data, unresolved form field>

STATUS:
READY TO SUBMIT | BLOCKED — <reason>
```

## Modes

- **REVIEW (default)** — always stop here and wait for explicit user approval before
  `/browser-application` clicks submit, even if every safety check passes.
- **AUTO** — only skip the pause if every safety check above passes; a single failed check
  forces REVIEW behavior regardless of configured mode. AUTO never overrides a safety failure.

`preferences.json → automatic_submission_mode` sets the default; a user can still override to
REVIEW for a specific job at review time even if AUTO is globally configured.

## Non-goals

- Does not generate or edit application content (`/application-personalization`,
  `/application-answer`).
- Does not click submit itself — that action lives in `/browser-application`, gated on this
  skill's verdict.
