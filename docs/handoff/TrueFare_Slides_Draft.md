# TrueFare: draft slide text and speaker notes

Portable text companion to [the eight-slide PDF](TrueFare_Slides_Draft.pdf). Prepared December 3, 2026. The visual deck is a draft; reported tests and evaluation limits remain qualified below.

## Slide 1: TrueFare

See what you really earn
and what you owe

AI assistance for NYC
rideshare and delivery drivers

Jason Perez and Yusuf

December 3, 2026

IBM AI Builders Challenge prototype draft

### Speaker notes

- Open with a driver looking at an app payout and asking what is left after the costs of doing the work. TrueFare combines a weekly calculator with questions grounded in official sources. This is a prototype pitch, with validation work still open.
- Suggested speaking time: 20 seconds.
### Evidence

- Team brief: upload/JASON_BRIEF.md, updated Dec 3. Original teammate task split in this conversation.
- Cover artwork: AI-generated editorial illustration; not a photo or measured financial example. User-supplied TrueFare logo.

## Slide 2: Gross earnings leave costs out

A fictional week shows why a driver needs more than the app payout

| Weekly inputs | Amount |
| --- | --- |
| App earnings before tips | $1,200 |
| Tips | $150 |
| Gas | −$100 |
| Other entered costs | −$60 |
| Cash after entered costs | $1,190 |

40 hours online

$33.75

per hour before costs

$29.75

per hour after entered costs
and before taxes

*Source: TrueFare illustrative inputs and arithmetic, not driver research*

### Speaker notes

- Walk through the actual cash arithmetic. The same week looks different once gas and other costs are included.
- This example excludes unentered costs such as depreciation and does not estimate tax owed. It does not validate mileage rates or NYC pay compliance.
- Suggested speaking time: 25 seconds.
### Evidence

- Inputs from Jason’s supplied TrueFare example: 1200 app earnings, 150 tips, 40 hours, 100 gas, 60 other costs.
- Arithmetic: (1200+150)/40=33.75; (1200+150−100−60)/40=29.75.

## Slide 3: One week, one place

Enter trips, inspect estimates, then ask a question using the same week

01

Bring the week

Enter totals manually or upload a CSV of trips.

Add hours online, gas and other costs.

02

Read the estimates

Compare earnings after entered costs with a broader car-cost estimate.

View tax and eligible NYC trip-pay estimates.

03

Ask a question

Ask about records, deductions or payment rules.

Open the cited sources and see which model answered.

*Source: TrueFare frontend and CSV workflow*

### Speaker notes

- The intended demo is manual entry or CSV, calculation, then a short question with source links. The calculator response can travel with the next question as context.
- CSV columns are date, earnings, tips, miles and minutes. The CSV supplies trip totals; online hours and costs come from the form.
- The full-car-cost output is an estimate/proxy. The NYC TLC check has limited eligibility and is not a general guarantee for every delivery worker.
- Suggested speaking time: 30 seconds.
### Evidence

- truefare-task-d-work/frontend/src/App.jsx: calculate(), uploadCsv(), ask() and result labels.
- JASON_BRIEF.md sections 1 and Task C.

## Slide 4: Access in English, Spanish and Bengali beta

The same weekly workflow is available across the interface

Language access

English and Spanish

Bengali interface in beta

Phone layout

Fields and source links wrap on small screens.

Bengali needs further language evaluation.

*Source: Jason’s local TrueFare screenshot, Dec 3; frontend language files*

### Speaker notes

- This screenshot comes from Jason’s running app after a successful CSV import. It shows actual UI rendering, not evidence of answer accuracy.
- The native Choose File control follows the browser UI language and remains English in this screenshot. CSV column names intentionally remain fixed.
- English, Spanish and Bengali were checked at widths 320, 375, 768 and 1280 pixels with mocked API responses. This is layout validation, not live model evaluation.
- Suggested speaking time: 20 seconds.
### Evidence

- Screenshot 2026-12-03 at 4.39.16 PM.webp, supplied by Jason.
- task-d-checks/browser-smoke-results.json: 30 checks.
- frontend/src/i18n.js: en, es and bn translations.

## Slide 5: IBM Granite answers with retrieved context

Official source passages and the driver’s week inform the response

Fallback: Meta Llama 3.3 on watsonx when Granite remains unavailable

Output checks can remove unsupported numbers or references. Review is still necessary.

Driver question

Retrieve relevant
source passages

IBM Granite
on watsonx.ai

Answer, sources
and model label

Official IRS and
NYC TLC content

Weekly results
when available

*Source: TrueFare team backend brief, Dec 3; frontend request and model fields*

### Speaker notes

- The team brief describes a retrieval pipeline over official IRS and NYC TLC material, plus rate facts used by the calculator. The model gets relevant passages and optional weekly context.
- Granite is the primary model. The team brief reports three retries before a Llama 3.3 fallback on watsonx. All 30 evaluated responses in this saved run used Granite.
- Clarify that a retrieved official source or an output filter does not guarantee a correct answer. The evaluation found real failures.
- Suggested speaking time: 35 seconds.
### Evidence

- upload/JASON_BRIEF.md, section 1: 10 sources, 3 rate facts, 63 chunks, model/retry/fallback and guardrails. These are team-reported architecture details, not a fresh backend code audit.
- frontend/src/App.jsx: question, lang and week in the request; response.model for attribution.
- upload/results.csv: model values.

## Slide 6: Evaluation exposes answer and citation gaps

One saved run of 30 authored questions: 25 English and 5 Spanish

| Measure | Result |
| --- | --- |
| Successful requests | 30/30 |
| Keyword + expected URL checks | 21/30  (70.0%) |
| Content pass + supported inline citation | 20/30  (66.7%) |

What needs work

Vehicle-expense answers

Citation numbering

Two answers reduced to removal notices

The automated score measures matching checks. The second score uses AI-assisted review.
Independent human review and a larger held-out set are still needed.

*Source: TrueFare saved evaluation and AI-assisted source review, Dec 3*

### Speaker notes

- State the denominator each time: thirty authored cases. The automated 70% combines substring matching and expected-source URL membership. It is not a verified accuracy rate.
- The separate AI-assisted review accepted both content and inline citation support for 20 of 30 answers. Content-only review: 24 pass, 2 partial, 4 fail. Do not imply independent human validation.
- Three rows show removed content; two have no substantive answer. The original console counted only two removed responses. No Bengali cases or calculator-context requests appear in this set.
- Questions overlap and include translations, so these are not 30 independent samples of all driver needs.
- Suggested speaking time: 35 seconds.
### Evidence

- upload/results.csv: original saved responses and automated checks.
- review_output/TrueFare_Evaluation_Review.md: results, rubric and limitations.
- review_output/results_reviewed.csv: content and citation review columns.

## Slide 7: Bob helped build the runner and CSV import

Keep implementation evidence separate from model-answer evaluation

Evaluation runner

Reads the question set, calls the API, records checks and exports answers for review.

CSV import

Adds upload handling, input validation and regression tests for the weekly calculator.

82/82

Backend tests reported by Bob

30/30

Frontend checks with mocked API responses

*Source: Bob task summaries supplied by Jason; frontend browser-check results*

### Speaker notes

- Bob worked on the evaluation runner, the initial CSV import and the subsequent CSV validation fix. Capture the actual prompt and result for the judge evidence. The pasted summaries are available; Bob screenshots are still pending.
- The latest Bob summary reports 82/82 backend tests: 17 CSV and 65 pre-existing tests, plus a successful frontend build in 531 ms. This supersedes the earlier reported 73/73 count. These tests were not independently rerun for this deck update.
- The fix removes the blank-hours fallback to zero, checks finite positive hours and finite nonnegative costs, and maps remaining Pydantic ValidationError failures to HTTP 422. It adds nine regression cases.
- The separate frontend checks used 18 simulated API requests and no watsonx calls. Task D frontend polish was prepared with ChatGPT, not Bob. Keep the log accurate about authorship.
- Suggested speaking time: 25 seconds.
### Evidence

- Latest Bob CSV regression-fix summary pasted by Jason in this conversation: 82/82 backend tests, 17 CSV + 65 existing, frontend build in 531 ms.
- Earlier Bob task summaries supplied by Jason: evaluation runner and initial CSV implementation.
- task-d-checks/browser-smoke-results.json: 30 frontend checks with mocked API responses.
- task-d-package/truefare-task-d-update/TASK_D_NOTES.md: frontend attribution and validation scope.

## Slide 8: Next: validate answers with drivers

The prototype is ready for another cycle of fixes and evaluation

01

Resolve the known failures

Correct vehicle-expense answers and citation mapping.

02

Review the evidence independently

Check labels, add held-out questions and expand language coverage.

03

Complete deployment and demo

Finish the hosted flow, Bob evidence and project materials.

04

Test with drivers

Measure task completion and understanding in English and Spanish.

*Source: TrueFare review findings and team task split; planned work*

### Speaker notes

- Close by returning to the driver’s decision: how much did this week pay after costs, and where can I verify the rules that apply?
- Yusuf owns AI/retrieval and deployment. Jason owns evaluation, CSV import, frontend polish and the draft slides. Coordinate final fixes through a PR rather than editing the same files.
- Driver testing and deployment are plans. Do not imply measured user impact, a public URL or recruitment already exists. Certificates, BeMyApp registration and Bob screenshots still need confirmation.
- Suggested speaking time: 25 seconds.
### Evidence

- Original teammate task split and upload/JASON_BRIEF.md.
- review_output/TrueFare_Evaluation_Review.md: outstanding answer, citation and context issues.


