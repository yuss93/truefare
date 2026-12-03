# How IBM Bob was used

Log every task Bob helps with, and take a screenshot each time. This log becomes the "How IBM Bob Was Used" section of the project page and part of the video.

| Date | Task | What Bob did | What I changed | Screenshot |
|---|---|---|---|---|
| | e.g. Add CSV import endpoint | Generated parser + tests | Fixed date format | img/bob-01.png |


<!-- truefare-jason-bob-records-2026-12-03-v1 -->

## Jason's IBM Bob task records

Draft assembled on December 3, 2026 from the Bob summaries, terminal output and app screenshots supplied by Jason. Session date is December 3, 2026, inferred from the screenshots' Today history grouping; individual prompt execution times are not shown. Test results below retain their original evidence status; the newest backend result reported by Bob is **82/82 passed (17 CSV tests + 65 pre-existing tests)**.

| Date | Task | What Bob did | What I changed or verified | Screenshot |
|---|---|---|---|---|
| 2026-12-03 (session date inferred) | B — Evaluation runner | Created `backend/eval/run_eval.py` to read the YAML questions, call `/api/ask`, record keyword/source checks, model, latency and errors, and export the full answers and review columns to CSV. Added a 180-second request timeout and a three-second pause between requests. | Supplied the 30-question set prepared outside Bob and ran the evaluator. The pasted terminal output shows 30/30 successful requests, all using IBM Granite, with 21/30 passing both automated checks. No separate manual script edit is documented here. | [Prompt 1](docs/bob-evidence/eval-prompt-1.webp), [prompt 2](docs/bob-evidence/eval-prompt-2.webp), [result](docs/bob-evidence/eval-result.webp). |
| 2026-12-03 (session date inferred) | C — Initial CSV import | Added `POST /api/week/csv`, `_parse_csv_totals()`, multipart support, a fictional ten-trip sample CSV, frontend upload controls/translations and eight CSV tests. Fixed the partial `WeekInput` construction by returning totals from the parser and constructing the complete model in the endpoint. | Tried the sample CSV locally, reported the blank-hours failure, and demonstrated a successful upload after entering valid hours and costs. No separate manual code edit is documented here. | [Prompt 1](docs/bob-evidence/csv-prompt-1.webp), [prompt 2](docs/bob-evidence/csv-prompt-2.webp), [prompt 3](docs/bob-evidence/csv-prompt-3.webp), [result](docs/bob-evidence/csv-result.webp). |
| 2026-12-03 (session date inferred) | C — CSV validation regression fix | Corrected the duplicate Pydantic import. Removed the frontend blank-hours fallback to `"0"`, added validation and translated error keys, added backend numeric validation, mapped remaining Pydantic constraint failures to HTTP 422, and added nine regression tests. | Reported the blank-hours failure and supplied Bob's fix summary. Independent execution of the updated tests is not shown in the supplied evidence. No separate manual code edit is documented here. | [Prompt](docs/bob-evidence/csv-fix-prompt.webp), [result](docs/bob-evidence/csv-fix-result.webp). |

### Task B: recorded outcome

- Dataset: 30 questions, including five in Spanish.
- Successful API requests: 30/30. All reported `ibm/granite-4-h-small`.
- Automated keyword checks: 24/30 (80.0%).
- Expected-source URL present: 27/30 (90.0%).
- Both automated checks: 21/30 (70.0%).

These figures describe automated matching checks, not verified answer accuracy. The separate ChatGPT-assisted content/citation review should retain its own labels and provenance. The original terminal summary reported two answers with removed content; the saved CSV review found three. This log does not claim the evaluator's removal count has been corrected.

### Task C: initial implementation outcome

Bob reported 73/73 backend tests passing: eight new CSV tests plus 65 pre-existing tests. Bob also reported a successful frontend build. This is the earlier result, superseded by the regression-fix result below.

### Task C: validation fix and outcome

**Reported root cause:** the frontend expression `form.hours_online || "0"` turned blank hours into zero. FastAPI parsed zero as a number, but `WeekInput` required `hours_online > 0`. The resulting unhandled Pydantic validation failure returned HTTP 500.

**Reported changes:**

- `backend/app/main.py`: import `ValidationError` once; add `_validate_form_numbers()`; require finite hours greater than zero and finite costs greater than or equal to zero; catch `ValidationError` narrowly around `WeekInput(...)` and return HTTP 422.
- `frontend/src/App.jsx`: validate before submitting; require hours to be present, finite and positive; reject invalid costs; remove the blank-hours-to-zero fallback.
- `frontend/src/i18n.js`: add `hoursRequired` and `costsInvalid` in English and Spanish.
- `backend/tests/test_csv_upload.py`: add nine regression cases.

**Nine additional regression cases reported by Bob:**

1. Zero hours.
2. Negative hours.
3. Non-numeric hours.
4. Missing hours.
5. Blank hours.
6. Negative gas cost.
7. Negative other expenses.
8. Non-numeric gas cost.
9. A valid upload with zero costs still succeeds.

**Latest reported verification:** 17/17 CSV tests and 82/82 total backend tests passed. The frontend build completed in 531 ms with no errors or warnings. These results come from Bob's summary supplied by Jason, not a new test run performed while preparing this log.

### Attribution and remaining evidence

Task D frontend polish was prepared with ChatGPT and must not be attributed to Bob. Its 30 browser checks used mocked API responses and are separate from the 30-question live model evaluation.

Actual prompt/result screenshots are now linked above and indexed below. All three work items appear within one Bob conversation. The session date is inferred from the Today history grouping on the capture date; exact per-prompt execution times are not shown. The screenshots corroborate Bob's reports and do not constitute an independent test rerun.

<!-- truefare-bob-screenshot-evidence-v1 -->

## Original Bob screenshots — evidence added December 3, 2026

Nine original prompt/result screenshots are indexed in [docs/bob-evidence/README.md](docs/bob-evidence/README.md).

**Session date:** December 3, 2026, inferred from Bob's **Today** history grouping in screenshots captured that day. Individual prompt execution times are not shown; screenshot filename times are capture times only. These three work items appear in one Bob conversation.

| Work item | Original prompt | Bob result |
|---|---|---|
| B — Evaluation runner | [Part 1](docs/bob-evidence/eval-prompt-1.webp), [part 2](docs/bob-evidence/eval-prompt-2.webp) | [Script written and syntax clean](docs/bob-evidence/eval-result.webp) |
| C — Initial CSV import | [Part 1](docs/bob-evidence/csv-prompt-1.webp), [part 2](docs/bob-evidence/csv-prompt-2.webp), [part 3](docs/bob-evidence/csv-prompt-3.webp) | [8 CSV / 73 total tests reported passing](docs/bob-evidence/csv-result.webp) |
| C — CSV validation regression fix | [Prompt](docs/bob-evidence/csv-fix-prompt.webp) | [17 CSV / 82 total tests and clean build reported](docs/bob-evidence/csv-fix-result.webp) |

The screenshots corroborate Bob's reports. The command details are collapsed, and these files do not represent a new independent test run. Image contents are unchanged from Jason's uploads. The earlier prompt/result screenshot placeholders are superseded by this evidence.

<!-- /truefare-bob-screenshot-evidence-v1 -->
