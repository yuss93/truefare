# IBM Bob prompt and result evidence

These nine original screenshots were supplied by Jason Perez on December 3, 2026. Files were renamed for clarity; their image bytes were not edited.

## Session date and scope

Session date: December 3, 2026, inferred from Bob's **Today** history grouping in screenshots captured that day. Individual prompt execution times are not shown. Filename times below are screenshot capture times, not task execution times (Jason's local America/New_York time).

The three work items appear within one Bob conversation. They are distinct requests, not necessarily separate history sessions.

| Screenshot | What it shows | Capture time, December 3 |
|---|---|---|
| [eval-prompt-1.webp](eval-prompt-1.webp) | Evaluation runner prompt, part 1 | 5:24:23 PM |
| [eval-prompt-2.webp](eval-prompt-2.webp) | Evaluation runner prompt, part 2 | 5:24:30 PM |
| [eval-result.webp](eval-result.webp) | Evaluation runner result and syntax check | 5:26:45 PM |
| [csv-prompt-1.webp](csv-prompt-1.webp) | CSV import prompt, part 1 | 5:24:47 PM |
| [csv-prompt-2.webp](csv-prompt-2.webp) | CSV import prompt, part 2 | 5:24:56 PM |
| [csv-prompt-3.webp](csv-prompt-3.webp) | CSV import prompt, part 3 | 5:25:06 PM |
| [csv-result.webp](csv-result.webp) | CSV import result: 8 CSV tests / 73 total | 5:27:07 PM |
| [csv-fix-prompt.webp](csv-fix-prompt.webp) | CSV validation-fix prompt | 5:25:22 PM |
| [csv-fix-result.webp](csv-fix-result.webp) | Validation-fix result: 17 CSV tests / 82 total and clean build | 5:27:26 PM |

## What the evidence supports

- Evaluation runner: Bob wrote `backend/eval/run_eval.py` and reported a clean syntax check. This screenshot is not the later live evaluation run.
- Initial CSV import: Bob's chat reports eight CSV tests and 73 total backend tests passing.
- CSV validation fix: Bob's chat reports 17 CSV tests and 82 total backend tests passing, followed by a clean frontend build.

The command details are collapsed in the screenshots. Test counts remain Bob-reported results, not an independent test rerun performed while assembling this evidence. The broader implementation and build-duration details in BOB_LOG.md also draw on the textual Bob summaries Jason supplied earlier.

Task D frontend polish was performed with ChatGPT and is not attributed to Bob. The 70% automated evaluation match rate is separate from the software test counts shown here.
