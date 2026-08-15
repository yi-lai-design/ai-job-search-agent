---
name: application-answer
description: Generate a truthful, evidence-grounded answer to a specific application question, using only portfolio evidence retrieved via portfolio-retrieval. Use when a job's ATS asks a free-text or short-answer question that needs a written response.
---

# Application answer generation

> **Status:** Implemented and demonstrated end-to-end, including against a real employer's
> published screening questions. Correctly produced a lower-confidence, explicitly-caveated
> answer rather than overstating thin evidence for one question — the evidence-before-generation
> discipline held under a real, unfavorable case.

Writes one answer to one question. Does not decide which questions a form has (that's
`/browser-application`'s job to discover) and does not decide overall application strategy
(`/application-personalization`). Single, narrow responsibility: given a question, produce a
truthful answer or say what's missing.

## Input

```json
{
  "job": { /* normalized job object, see job-discovery schema */ },
  "question": "Tell us about a time you used AI to improve your design process.",
  "question_type": "short_answer | long_form | multiple_choice | numeric | yes_no",
  "answer_constraints": { "max_words": 200, "options": null }
}
```

## Workflow

1. **Understand the question.** What is it actually asking, and what competency is the employer
   testing (leadership, ambiguity, collaboration, technical depth, culture fit)? State this
   before writing anything.
2. **Retrieve evidence.** Call `/portfolio-retrieval` with the question text (and the job
   description for context). Never skip straight to writing — evidence retrieval must happen
   first, every time. This is the system's core safety property: generation is not allowed to
   run ahead of grounding.
3. **Draft using only retrieved evidence.** Every specific claim (a project, a metric, a
   decision, a tool) must trace to something `/portfolio-retrieval` returned. General truthful
   statements about the user's stated skills (from `profile.json`) are fine; specifics are not
   allowed unless sourced.
4. **Tailor to the company/role** — reference the job's actual product/problem where it
   strengthens relevance, without padding or keyword-stuffing.
5. **Structure**: use Situation → Challenge → Action → Result → Learning when the question is
   behavioral ("tell us about a time..."). Don't force STAR onto questions that call for a
   different shape (opinions, "why us", technical explanations, yes/no with justification).
6. **Fact-check the draft.** Walk every sentence back against the evidence returned in step 2.
   Anything that doesn't trace to a source goes in `unsupported_claims` and gets rewritten or
   cut — never shipped.
7. **Respect constraints** — word/character limits, multiple-choice options actually offered.

## Output

```json
{
  "answer": "...",
  "evidence_used": [
    {"project": "Camino Design System", "fact": "...", "source": "profile/portfolio/raw/camino-design-system.md"}
  ],
  "confidence": "High | Medium | Low",
  "unsupported_claims": []
}
```

If `unsupported_claims` is non-empty when the draft is finished, the answer is not done — keep
rewriting until it's empty, or until the honest answer is "the portfolio doesn't have strong
evidence for this; here is the best truthful, if weaker, answer available" (say that explicitly
rather than quietly shipping a thin answer as if it were strong).

## Non-goals

- Does not retrieve evidence itself (delegates to `/portfolio-retrieval`).
- Does not decide which questions exist on a form (`/browser-application`).
- Does not fill the answer into a web form (`/browser-application`).
