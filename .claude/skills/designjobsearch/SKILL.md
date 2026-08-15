---
name: designjobsearch
description: The single entry point for this whole system. Handles first-time setup (collecting portfolio/resume/LinkedIn) automatically if it hasn't run yet, then searches, evaluates, and prepares design job applications end to end, producing a daily report. Use whenever the user runs /designjobsearch, or asks in plain language to search for design jobs, evaluate a posting, check their pipeline, or set up their profile — this is the one command a user should need to remember.
---

# /designjobsearch — the master command

This is the only command a user of this system needs to type. Internally it's a router over the
other nine skills in `.claude/skills/` (`portfolio-ingestion`, `portfolio-retrieval`,
`job-discovery`, `job-evaluation`, `application-answer`, `application-personalization`,
`browser-application`, `application-review`, `application-tracking`) — those stay as separate
skills for the architectural reasons in `ARCHITECTURE.md` (inspectable state, safety gates,
independent iteration), but a user should never have to know their individual names to use the
system day to day. Power users can still invoke any sub-skill directly by name if they want to
run one step in isolation.

## Step 0 — Check whether onboarding is needed, before anything else

Before reading the user's request for intent, check whether
`profile/portfolio/projects.json` exists and is non-empty, and whether `profile/resume.*`
exists. If either is missing, this is a first run (or the user is re-onboarding) — go straight
to **Onboarding** and ask for the three inputs immediately, in your very first response. Don't
run discovery, evaluation, or anything else first, and don't wait for the user to ask for setup
explicitly — an empty or missing portfolio makes every other skill either unusable or unsafe to
run (evaluation and answer generation both depend on `projects.json` existing).

If onboarding is already complete, read the user's request. It's usually one of:

- **"Find me jobs" / "run my daily search" / "apply to jobs" / bare `/designjobsearch`** → go to
  **Daily run**.
- **"How's my pipeline looking" / "what have I applied to"** → delegate straight to
  `/application-tracking`'s query behavior.
- **A specific job URL or description was pasted** → skip discovery, run that one job through
  **Evaluate a single job** below.
- **"Set up my profile again" / "redo onboarding"** → go to **Onboarding** even though it's not
  a first run.

## Onboarding (first run, or whenever profile/portfolio is missing, stale, or explicitly requested)

The moment `/designjobsearch` runs and onboarding is needed, ask for all three inputs together,
right away, in one message — don't trickle the ask out one item at a time or wait for the user to
volunteer them:

1. **LinkedIn URL** — your profile URL (e.g. `linkedin.com/in/yourname`). Used for reference only
   — this system never scrapes LinkedIn's authenticated surface or automates login. If you'd
   rather it read your LinkedIn content directly, export it yourself via LinkedIn → "Save to
   PDF" and provide that file instead.
2. **Portfolio site** — the URL of your hosted portfolio (or, if you don't have one online, the
   files/PDFs/screenshots to use instead).
3. **Resume** — as a PDF or PNG/JPG file path. Read it directly; don't ask the user to retype it
   as markdown.

Once all three are provided: fetch/read each one, save durable local copies into
`profile/portfolio/raw/` (per `portfolio-ingestion`'s Step 0 — e.g. portfolio site content as
`portfolio-site.md`, so it isn't re-fetched on every future run), then call
`/portfolio-ingestion` to turn everything into `profile/portfolio/projects.json`.

Then ask the user to fill in or confirm `profile/preferences.json` (target roles, locations,
salary floor, `automatic_submission_mode` — default `REVIEW`) before continuing — don't guess
their preferences.

As part of that same preferences conversation, also ask these two questions directly (don't
bury them — they determine both how aggressive the daily run is and whether it runs at all
without the user present):

1. **"How many jobs should the system apply to per day?"** — writes to
   `preferences.json → daily_application_target.min/max`. Push back gently if the number seems
   high relative to `recommendation_thresholds` and the user's stated role — a target of 10
   only makes sense if enough APPLY/CONSIDER-tier jobs actually exist most days.
2. **"Do you want this to run automatically every morning, and if so, what time?"** — if yes,
   this needs local (not cloud) scheduling, because `/browser-application` requires the user's
   actual logged-in Chrome session via the Claude-in-Chrome extension, which a cloud sandbox
   cannot reach. Generate the scheduling artifacts but do **not** self-activate them:
   - Fill in `scripts/com.aijobsearch.schedule.plist.template`'s `{{REPO_DIR}}`, `{{HOUR}}`,
     `{{MINUTE}}` placeholders and write the result to
     `~/Library/LaunchAgents/com.aijobsearch.schedule.plist` (via the file-write tool, not Bash).
   - Confirm `scripts/run_daily_search.sh` exists (it ships with the repo) and point out what it
     does: invokes `claude -p "/designjobsearch"` with `--dangerously-skip-permissions`, which
     means every future run submits real applications with nobody reviewing them, gated only by
     `application-review`'s safety checks and today's `daily_application_target`.
   - Print the exact activation commands for the user to run themselves — do not run
     `launchctl load` (or `chmod`) automatically. Something like:
     ```
     chmod +x scripts/run_daily_search.sh
     launchctl load ~/Library/LaunchAgents/com.aijobsearch.schedule.plist
     ```
   - Tell them how to check it's working (`cat data/run_logs/history.log` after the first
     scheduled fire) and how to turn it off
     (`launchctl unload ~/Library/LaunchAgents/com.aijobsearch.schedule.plist`).
   - If they say no to scheduling, skip all of this — the user can still run `/designjobsearch`
     manually whenever they want.

If the user only wants to test/inspect ingestion right now rather than run a full search, stop
here after ingestion and report what was extracted (project count, any low-confidence
extractions) — don't force the daily pipeline to run just because onboarding finished.

## Daily run

Once onboarding is confirmed complete, run the full pipeline:

1. Load `profile/profile.json` and `profile/preferences.json`.
2. `/job-discovery` — search configured sources within `posting_age_days_max`.
3. `/job-evaluation` — score every newly discovered job (internally calls
   `/portfolio-retrieval`).
4. Select the highest-scoring jobs up to `daily_application_target.max`, preferring `APPLY` over
   `CONSIDER`; never fill the quota by lowering the bar. Stop at whatever the real count of
   qualifying jobs is — never lower the recommendation bar just to hit the target number.
5. `/application-personalization` — prepare materials for each selected job.
6. `/browser-application` — fill the real ATS form in the browser via Claude-in-Chrome, then
   `/application-review` — gate the actual submit action per `automatic_submission_mode`
   (`REVIEW` always pauses for explicit approval; `AUTO` submits once every safety check
   passes). This step needs the Claude-in-Chrome extension connected — if it isn't, stop and
   tell the user rather than silently skipping the fill/submit steps.
7. `/application-tracking` — record everything, including jobs that were prepared but not
   submitted (e.g. review blocked, or the user declined).
8. Produce the **daily report** (format below).

## Evaluate a single job

If the user pastes a job URL or description instead of asking for a full search: skip
`/job-discovery`, normalize the one job into the standard schema yourself, save it to
`jobs/discovered/<id>.json` via `scripts/dedupe_jobs.py` (so it enters the same tracked state as
anything found by search), then run `/job-evaluation` on it and report the result directly —
don't run the rest of the daily pipeline unless asked.

## Daily report format

```
JOBS DISCOVERED
<n>

STRONG MATCHES
<n scored APPLY or CONSIDER>

APPLICATIONS PREPARED
<n>

APPLICATIONS SUBMITTED
<n>

SKIPPED
<n>
```

Then, per prepared/submitted application:

```
1. <Company> — <Role>
   Score: <n>
   Key match: <short phrase from job-evaluation strengths>
   Portfolio evidence: <project names used>
```

Then, always present even when empty:

```
FAILURES
<none, or what errored and why>

SKIPPED APPLICATIONS
<none, or job — reason skipped>

QUESTIONS REQUIRING USER INPUT
<none, or anything a sub-skill couldn't resolve on its own>
```

## Non-goals

- Does not duplicate the logic of any sub-skill — it routes to them and assembles their output.
- Does not skip onboarding just because the user seems eager to see results — ungrounded
  evaluation against an empty portfolio produces exactly the fabrication risk this whole system
  exists to prevent.
