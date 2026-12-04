# TrueFare: Jason's handoff

PR #1 contains the evaluation work, CSV import and multilingual frontend changes. This folder adds the supporting material for review.

## Files

- [Evaluation review](TrueFare_Evaluation_Review.md): rubric, findings and known limitations.
- [Reviewed answers](results_reviewed.csv): original responses and automated checks with separate review columns.
- [Slide deck PDF](TrueFare_Slides_Draft.pdf): eight slides, including the latest reported 82/82 backend test count.
- [Slide text and speaker notes](TrueFare_Slides_Draft.md): editable content accompanying the PDF.

The PDF preserves the slide layout as rendered pages. Use the Markdown companion to reuse the wording and notes. Jason retains the editable visual deck in ChatGPT.

## What is ready for review

- 30 evaluation questions, including five Spanish questions; runner and saved baseline.
- CSV import with the blank-hours validation fix.
- Mobile layouts, English/Spanish/Bengali beta interface, logo/favicon and model attribution.
- Bob task log, with outstanding evidence clearly marked.
- Draft slides and the separate AI-assisted evaluation review.

## Validation and interpretation

Bob's latest reported result is 82/82 backend tests: 17 CSV plus 65 pre-existing tests. These are reported results, not a new run performed while assembling this handoff. The separate frontend browser checks passed 30/30 using mocked API responses.

The saved live evaluation completed 30/30 requests with IBM Granite. Its 21/30 (70.0%) combined keyword-and-expected-URL match rate is not verified answer accuracy. The separate AI-assisted review accepted both content and inline citation support for 20/30 answers. Independent human review is still needed.

## Backend issues for Yusuf's review

See the review report and CSV for exact examples:
- Vehicle-expense answers and changing deduction methods.
- Citation numbering and support for the referenced claims.
- Two responses with no substantive answer after content removal.
- Calculator context: a question about earnings after entered gas and costs received the broader car-cost metric instead.
- Removal counts: the saved CSV review identifies three affected rows; the original terminal summary reported two.

These findings are documented for the backend owner. This handoff does not claim those model-answer issues have been fixed.

## Remaining submission evidence

- Bob prompt/result screenshots are now indexed in [the evidence folder](../bob-evidence/README.md) and linked from BOB_LOG.md. Session date: December 3, 2026, inferred from the Today history grouping; individual prompt times are not shown.
- Confirm Jason's SkillsBuild certificate PDF is in the team's Drive folder.
- Confirm BeMyApp registration and that Yusuf has Jason's registration email.

No additional frontend or CSV feature is required for this handoff. Yusuf owns review/merge, backend AI fixes and deployment.

