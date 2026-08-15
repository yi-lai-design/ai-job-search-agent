---
name: application-tracking
description: Maintain the persistent application database — every job's status, materials used, and outcome — so the agent never re-recommends an already-applied job and the user has a full history. Use whenever a job's status changes, or when the user asks for their application history/pipeline.
---

# Application tracking

> **Status:** Implemented and demonstrated end-to-end — `data/applications.json` reconciles
> cleanly against `jobs/discovered/`, `jobs/shortlisted/`, `jobs/applied/` with zero drift, and
> stays in sync as job statuses change. The full
> database (`data/applications.json`) formalizes what's currently implicit in the `jobs/*`
> folder structure.

## Data model

`data/applications.json` — a single JSON array, one record per job ever discovered:

```json
{
  "id": "northwind-senior-product-designer-a1b2c3d4",
  "company": "...",
  "role": "...",
  "url": "...",
  "date_discovered": "2026-08-01",
  "date_applied": "2026-08-03 | null",
  "score": 82,
  "resume_version": "profile/resume.md",
  "answers": [ /* application-answer outputs used */ ],
  "portfolio_projects_used": ["Camino Design System"],
  "status": "DISCOVERED",
  "interview_status": "null | phone_screen | onsite | offer | rejected",
  "rejection": { "date": null, "stage": null, "notes": null },
  "notes": "",
  "agent_reasoning": "the job-evaluation reasoning string, preserved for later review"
}
```

## Statuses

`DISCOVERED → SHORTLISTED → PREPARED → APPLIED → INTERVIEW → {REJECTED | OFFER} | WITHDRAWN`

Status transitions are driven by the other skills (`job-discovery` writes `DISCOVERED`,
`job-evaluation` writes `SHORTLISTED`, `application-personalization` writes `PREPARED`,
`browser-application` writes `APPLIED` on confirmed submission). `application-tracking` itself
is invoked to: record a status the user reports manually (an interview, a rejection email,
a withdrawal), reconcile `data/applications.json` against the `jobs/*` folders if they drift,
and answer "what's my pipeline look like" queries.

## The one hard rule

**Never recommend a job the user has already applied to, unless explicitly asked to
reconsider.** Every other skill that surfaces jobs (`job-discovery`'s dedupe,
`job-evaluation`'s step 0) checks this database (or the `jobs/applied/` folder, which must stay
in sync with it) — `application-tracking` is the source of truth both defer to.

## Workflow

1. **Record** — on any status-changing event from another skill, append/update the matching
   record in `data/applications.json` by `id`.
2. **Reconcile** — periodically (or on request), verify every file under `jobs/discovered/`,
   `jobs/shortlisted/`, `jobs/applied/` has a matching record with matching status; report and
   fix drift rather than silently trusting one source.
3. **Query** — answer questions like "what have I applied to this week", "what's still pending
   an answer", "show me everything at CONSIDER I haven't acted on".
4. **Manual updates** — when the user reports an outcome (interview scheduled, rejected, offer),
   update `interview_status`/`rejection`/`status` and ask if there's a note worth preserving
   (what was asked, feedback given) — this is high-value data future evaluation reasoning can't
   get anywhere else.

## Non-goals

- Does not decide what to do about a status (e.g. doesn't auto-withdraw or auto-follow-up) —
  purely a record-keeper the other skills and the user read from and write to.
