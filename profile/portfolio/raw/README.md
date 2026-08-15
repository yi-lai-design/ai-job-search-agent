# Raw portfolio source material

Drop your real source material here before running `/portfolio-ingestion`. Any mix of:

- Markdown or text case studies
- HTML exports (e.g. from a portfolio site)
- PDFs (case study decks, resume)
- PNGs/JPGs (resume screenshot, portfolio screenshots, LinkedIn "Save to PDF" export)

Nothing in this folder is read by any other skill directly — `portfolio-ingestion` reads it once
and writes structured, cited output to `profile/portfolio/projects.json`. Everything downstream
(`portfolio-retrieval`, `application-answer`, etc.) reads only `projects.json`.

The three files in this folder (`camino-design-system.md`, `fernwood-scheduling.md`,
`ai-damage-inspection.md`) are placeholder case studies for a fictional persona ("Jordan Ellis"),
used to demonstrate the pipeline end-to-end. Delete them and add your own before using this
system for real applications.
