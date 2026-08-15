# Architecture

## Why nine skills instead of one

A single prompt that discovers jobs, scores them, writes answers, and drives a browser is easy
to build and impossible to trust. If evidence retrieval, answer generation, and form-filling all
happen inside one undifferentiated pass, there's no point at which you can inspect *why* the
system did something, and no boundary that prevents a bad guess in one part (e.g. a
misread job requirement) from silently propagating into an irreversible action (submitting a
form). Splitting the system into skills with one responsibility each buys three things:

1. **Inspectable intermediate state.** `projects.json`, `jobs/shortlisted/*.json`, and (once
   built) `applications/*.json` are all plain files you can read. Every decision the system
   makes has a paper trail.
2. **A place to put a safety boundary.** Retrieval-before-generation and review-before-submit
   are only enforceable because retrieval, generation, review, and submission are separate
   steps with separate skills. A monolithic prompt can't have a gate in the middle of it.
3. **Independent iteration.** The scoring rubric can change without touching how jobs are
   discovered. A new ATS adapter can be added to `browser-application` without touching
   `application-answer`. A designer forking this repo can swap out `job-discovery`'s sources
   entirely and nothing downstream needs to know.

## The five design decisions that shaped the skill boundaries

### 1. Evidence before generation

`portfolio-retrieval` and `application-answer` are two different skills, not one, specifically
so that "find the evidence" cannot be skipped on the way to "write the answer." Every
downstream skill that produces text about the user (`application-answer`,
`application-personalization`) is required to call retrieval first. This is the system's central
truthfulness guarantee, and it only works because it's structural — enforced by which skill can
call which — not just a prompt instruction that could be quietly ignored under time pressure.

### 2. Discovery is separate from decision-making

`job-discovery` finds postings; `job-evaluation` decides if they're worth pursuing.
Discovery is deliberately "dumb but thorough" — it saves every non-duplicate match regardless of
quality — so that a bad search config never quietly filters out something evaluation would have
scored highly. If discovery and evaluation were merged, a single skill's mistake could remove a
job from consideration before the user ever saw it.

### 3. Reasoning is separate from execution

`job-evaluation`'s subscores and `application-answer`'s drafts are reasoning. Clicking "submit"
in `browser-application` is execution with real-world, hard-to-reverse consequences. These are
kept as far apart in the pipeline as possible, with `application-review` as an explicit gate
between them. The gate exists as its own skill (not a step inside `browser-application`) so it
can enforce the same safety checks regardless of which ATS adapter is filling the form.

### 4. Deterministic computation lives in scripts, judgment lives in the skill

`scripts/score_job.py`, `scripts/dedupe_jobs.py`, `scripts/keyword_search.py`, and
`scripts/validate_projects_json.py` do arithmetic, hashing, and enumeration — nothing that
requires understanding a job description or a case study. Producing the *inputs* to those
scripts (subscores, extracted project facts, a search query) requires reading and judgment,
which stays in the SKILL.md instructions for the calling agent to do. This split means the
weighted-scoring math can be unit-tested and audited independently of any single evaluation, and
a bug in "how do we compute the weighted average" can never be confused with a bug in "how do we
judge role fit."

### 5. State lives in the filesystem, not in a skill's memory

A job's status (`DISCOVERED` → `SHORTLISTED` → ... → `APPLIED`) is a field in a JSON file, not
something any skill "remembers" across a run. This is what makes "never recommend a job you've
already applied to" enforceable — every skill that surfaces jobs checks the same on-disk state
rather than trusting its own prior output. It's also what makes the system resumable: a run that
gets interrupted after discovery but before evaluation leaves `jobs/discovered/` in a valid,
inspectable state that the next run picks up correctly.

## Build sequencing

The spec's own milestone structure follows from these decisions. `portfolio-ingestion` and
`portfolio-retrieval` had to exist before anything could honestly claim to be evidence-grounded.
`job-discovery` and `job-evaluation` had to exist and be demonstrated together — discovery
without evaluation just produces an unfiltered pile of postings, and evaluation without a real
discovery feed can't be validated against real job descriptions. Building those four first and
proving `portfolio → job posting → score → evidence → recommendation` end-to-end (see the
`jobs/shortlisted/` example in this repo, sourced from a live Greenhouse API call) validates the
truthfulness and scoring architecture before any skill gains the ability to take an action a
human can't easily undo.

`application-answer` and `application-personalization` come next because they depend on
retrieval being trustworthy, not on browser automation being built. `browser-application` is
last on purpose — it's the skill with the largest blast radius (it acts on real application
forms under the user's identity), so it should be built against the most mature possible
upstream: proven evidence retrieval, proven answer generation, and an `application-review` gate
that already knows what "safe to submit" means.

## Why filesystem-as-database instead of a real database

At the scale this system operates at (tens of jobs discovered per day, a handful of projects in
a portfolio), a directory of JSON files is easier to inspect, diff, back up, and hand-edit than a
database would be, and it requires zero setup for a designer cloning the repo. `jobs/discovered/`,
`jobs/shortlisted/`, and `jobs/applied/` double as a visible pipeline — you can see the whole
system's state by listing three directories. `data/applications.json` (the
`application-tracking` skill's consolidated view) exists for query convenience once the system
has enough history that reading individual files stops scaling, without replacing the
individual per-job files as the source of truth.

## What would need to change to publish this

Nothing architectural — the skill boundaries above don't reference any individual's data. What
would need to happen is purely content replacement (see README → "Configuring your own
profile"): a new user's `profile/`, a fresh `/portfolio-ingestion` run, and their own
`preferences.json`. The `.claude/skills/*/SKILL.md` files, `scripts/`, and this document are
already generic.
