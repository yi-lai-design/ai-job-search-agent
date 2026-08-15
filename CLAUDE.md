# CLAUDE.md

Instructions for Claude Code when working in this repository.

## What this repo is

A Claude Code skill system that automates a product designer's job search — see `README.md` for
the user-facing overview and `ARCHITECTURE.md` for why it's decomposed the way it is. Skills live
in `.claude/skills/*/SKILL.md` and are invoked by name (e.g. `/portfolio-ingestion`).

## Non-negotiable rules when working on or operating this system

1. **Never invent facts about the user.** Every claim in generated application content must
   trace to `profile/portfolio/projects.json`, `profile/profile.json`, or `profile/resume.md`.
   If evidence doesn't exist for something, say so — don't write a plausible-sounding answer.
2. **Evidence retrieval happens before answer generation, every time.** Don't let
   `application-answer`-shaped work skip straight to drafting without calling
   `/portfolio-retrieval` first.
3. **REVIEW is the default submission mode.** Never submit an application without explicit user
   approval unless `profile/preferences.json → automatic_submission_mode` is `"AUTO"` **and**
   every `/application-review` safety check passes.
4. **Check `jobs/applied/` before recommending a job.** Never resurface a job the user already
   applied to unless they explicitly ask to reconsider it.
5. **Don't scrape LinkedIn's authenticated surface.** Treat it as a `WebSearch`-only lead source
   or a user-provided PDF export — never automate login or the feed.
6. **Keep `.claude/skills/*/SKILL.md`, `scripts/`, `README.md`, and `ARCHITECTURE.md` free of
   personal data.** Those are the files meant to be public/shareable; `profile/`, `jobs/`,
   `applications/`, and `data/` hold personal content (currently a placeholder persona — see
   README's "Configuring your own profile").
7. **Deterministic math and enumeration go in `scripts/`; judgment stays in the skill.** Don't
   hand-roll weighted-average scoring or dedupe logic inline in a skill response when
   `scripts/score_job.py` / `scripts/dedupe_jobs.py` already do it — use them, so the arithmetic
   can't silently drift from what's documented.
8. **State lives in the filesystem.** A job's status is the `status` field in its JSON file
   under `jobs/`, not something to track only in conversation. When a job's stage changes, move/
   update the file — don't leave stale duplicates across `jobs/discovered/` `jobs/shortlisted/`
   `jobs/applied/`.

## Running things

- Skills are invoked by name once loaded by Claude Code (e.g. "run `/portfolio-ingestion`").
- Helper scripts are plain-stdlib Python 3, run directly: `python3 scripts/score_job.py`, etc.
  Each script's docstring documents its stdin/argv contract.
- `python3 scripts/validate_projects_json.py` after any manual edit to
  `profile/portfolio/projects.json`.

## Current implementation status

Implemented: `portfolio-ingestion`, `portfolio-retrieval`, `job-discovery`, `job-evaluation`,
`application-answer`, `application-personalization`, `browser-application`,
`application-review`, `application-tracking` — all nine skills are now built and each has been
demonstrated at least once end-to-end, including full live-browser runs against real
Greenhouse- and Ashby-hosted application forms (filled to 100% completion, reviewed, and
submitted). `designjobsearch`, the single master command users should invoke, can now run the
complete pipeline from onboarding through a submitted, review-gated application. Check the
individual `SKILL.md` status banners for what each skill's demonstration actually covered
before assuming a specific edge case is proven out.
