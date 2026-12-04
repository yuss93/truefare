# TrueFare evaluation review

Reviewed December 3, 2026. Reviewer: ChatGPT, with official-source checks. This is AI-assisted review, not independent human validation or a claim of general production accuracy.

## Results of this saved run

| Measure | Result |
|---|---:|
| Successful requests | 30/30 |
| Model | IBM Granite 4 h-small for all 30 |
| Original keyword-and-expected-URL check | 21/30 (70.0%) |
| Content PASS in this review | 24/30 (80.0%) |
| Content PARTIAL | 2/30 (6.7%): Q19, Q21 |
| Content FAIL | 4/30 (13.3%): Q14, Q15, Q26, Q28 |
| Content PASS and supported inline citations | 20/30 (66.7%) |
| Responses showing removed content | 3/30: Q2, Q26, Q28 |
| Entire answer reduced to removal notice | 2/30: Q26, Q28 |

The 80% content score does not include citation quality. The 66.7% measure requires both accepted content and supported inline citation mapping. Neither replaces or changes the original automated result. English content passes: 20/25; Spanish: 4/5. Several questions test closely related facts or translations; they are not 30 independent samples of all driver questions.

## Rubric and file columns

- Content PASS: answers the actual core question correctly with no material error. Optional elaboration is not required.
- PARTIAL: core direction is right but an added qualification or scope omission can mislead. Q19's itemization language and Q21's unqualified rate category fall here.
- FAIL: material incorrect advice or no substantive answer. Q26 and Q28 are unanswered, rather than wrong factual assertions.
- `manual_pass` is PASS only for content PASS; PARTIAL and FAIL receive FAIL. `review_verdict` retains the distinction. The legacy column name does not imply a human performed this review.
- `citation_review` is separate: SUPPORTED checks the core claims against the actual numbered citation, PARTIAL means incomplete support, WRONG_SOURCE means a mistaken citation number, MISSING_INLINE means no claim-to-source marker, and NO_ANSWER means no substantive answer to support.
- Minor qualifications for Q9, Q10 and Q27 were treated as optional given the wording basic, generally, or normally. Q2 still answers the core recordkeeping question despite removal of an unknown line. Q13 passes its can-a-penalty-apply question but should use may and add a citation. A stricter rubric may score these differently and must be reported explicitly.
- Original answer text, timing, model, automated checks and source lists are preserved. Row-by-row notes and source URLs are in results_reviewed.csv.

## Findings to give Yusuf

1. **Q14 and Q15: substantive vehicle-tax errors.** The answers conflate financing with deductible vehicle costs and invent a permanent expense-method restriction. See the CSV's exact explanations and [Topic 510](https://www.irs.gov/taxtopics/tc510) / [Publication 463](https://www.irs.gov/publications/p463).
2. **Q19 and Q21: misleading qualifications.** Clarify business-expense reporting language and identify which TLC rate category applies. [TLC rates](https://www.nyc.gov/site/tlc/about/driver-pay-rates.page) distinguishes the categories.
3. **Q16 and Q24: wrong citation numbers.** Q16 cites [1] but Topic 510 is [4]. Q24 cites [1] but the supporting FAQ is [2]. Presence of the right URL elsewhere in the list is insufficient. Q13 has no inline citation at all; Q2's citation supports general recordkeeping but not every detailed example.
4. **Q26 and Q28: empty substantive answers.** Each contains only a removal notice even though relevant official material is available. Inspect raw model output and guardrail logs to locate the cause; the CSV alone cannot establish whether generation, retrieval, or post-processing caused the loss.
5. **Removal-count discrepancy:** the terminal summary reports 2, but the CSV has removed=1 for Q2, Q26 and Q28. Q28's Spanish disclosure also fails the English phrase check. Count nonzero removed metadata OR a recognized translated disclosure, without double-counting a row.

## Evaluation corrections for Jason

Five automated failures are content passes: Q3, Q12 and Q30 use valid alternate official sources; Q20 answers the question without the optional word actual; Q29 uses uso comercial rather than negocio. Review fixes should be general, documented rules, not exceptions designed only to inflate this run's score.

- Add explicitly source-checked acceptable-source alternatives. A merely official or related page is not automatically sufficient.
- Keep literal keyword rates labeled as such. Allow reviewed synonyms where appropriate; do not treat substring matches as proof of correctness or polarity.
- Check numbered citations against the referenced item, not just membership in returned_sources.
- Flag no-substantive-answer responses separately from partial removals; support multilingual disclosures and the API's removed field.
- Keep this raw run unchanged. Make any improved-grader result a separately labeled version. Re-score saved answers offline first; another 30 model calls are unnecessary for checker-only fixes.
- Before publishing an accuracy claim, have Jason/Yusuf confirm the review labels, document the rubric, and test additional held-out questions. This small authored set was also reviewed by an AI assistant.

## Separate known issue outside the 30-question run

The earlier calculator-context example asked for earnings after entered gas and other costs. Its expected result was (1200+150-100-60)/40 = $29.75/hour. The chat instead used the full-car-cost metric of $20.85/hour. It also omitted a $60 subtraction from its explanation. This example is not included in the 30-question percentages: the evaluator sends only question and lang. Add a separate context-aware regression case once the request schema is confirmed.

## Official references used

- [gig](https://www.irs.gov/businesses/gig-economy-tax-center)
- [manage](https://www.irs.gov/businesses/small-businesses-self-employed/manage-taxes-for-your-gig-work)
- [se](https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes)
- [est](https://www.irs.gov/businesses/small-businesses-self-employed/estimated-taxes)
- [faq](https://www.irs.gov/faqs/estimated-tax)
- [pay](https://www.irs.gov/payments/pay-as-you-go-so-you-wont-owe-a-guide-to-withholding-estimated-taxes-and-ways-to-avoid-the-estimated-tax-penalty)
- [car](https://www.irs.gov/taxtopics/tc510)
- [pub](https://www.irs.gov/publications/p463)
- [mileage](https://www.irs.gov/tax-professionals/standard-mileage-rates)
- [tlc_rates](https://www.nyc.gov/site/tlc/about/driver-pay-rates.page)
- [tlc_faq](https://www.nyc.gov/site/tlc/about/driver-pay-drivers.page)

Publication 463 was retrieved as the 2025 edition for vehicle-method principles; the 2026 rates were checked against the current IRS rate table. No model calls or repository changes were made during this review.

Original results.csv SHA-256: `fcb33328a8c1a4c8c1346ed368fe8712a167fffa94467b9f8cf7afd66b959e36`
