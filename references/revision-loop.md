# Revision loop

Use this flow whenever a frozen baseline already exists in `<private-state-root>/deck-drafts/<YYYY-MM-DD>/<deck-title-slug>/baseline/`. Do not regenerate the full deck by default.

## Trigger condition

If the private project draft directory contains a frozen baseline snapshot, any change request enters revision mode. Revision mode applies even when the user asks for a small wording, chart, fact or page-order change.

A user complaint such as “内容太少”“太概念化”“缺乏数据”“没有细节”“像提纲而不像咨询报告” is a **content-depth revision**, not a wording or visual revision.

## Local revision rules

1. Diff against the frozen baseline before editing and state the intended change scope.
2. Modify only the target page brief and target page module unless dependencies require additional updates.
3. List impacted issues, hypotheses and pages before execution. Impacted pages include shared-number pages, executive summary pages, appendix pages, tracker pages and page-number changes.
4. Do not silently propagate changes. Every dependent update must be explicit.
5. When adding, deleting or reordering pages, update `storyline.md`, hypothesis `page_ids`, page numbers, trackers, executive summary references, appendix references and delivery-readiness `linked_pages`.
6. Persist every changed process artifact back to the same private draft path.
7. Do not copy real customer revision state into the public skill repository.
8. Do not repair a content-depth problem by merely adding paragraphs, icons or smaller text.
9. When a page is too dense after adding valid analysis, split it or move detail into a linked appendix page.
10. Keep `baseline/` immutable. Reconcile changes in the current private draft and rerun `qa_briefs.py --stage freeze` with facts before releasing revised inputs to the assembler.

## Analytical dependency review

Trace changes through decision question → issues → hypotheses → evidence/calculations → page briefs → storyline, summary, appendix and delivery preparation. Preserve problem coverage as well as page coverage.

- Revisit hypothesis `must_be_true`, `disproof_test`, status and disposition when evidence or decision scope changes. Preserve counter-search history; do not silently carry forward a supported status that new evidence undermines.
- Maintain valid issue parents, leaf-hypothesis coverage and canonical `page_ids` mappings. Support/counter IDs must remain represented among the evidence IDs of each hypothesis's linked briefs.
- Keep refuted hypotheses in rejection, risk or appendix analysis. Resolve new critical unknowns or change the recommendation; bounded unresolved noncritical hypotheses need a disposition and uncertainty owner.
- Update hypothesis-linked research priorities, reversal conditions, must-resolve unknowns, budgets and stop rationales. Record new actual queries and rejected sources rather than fabricating searches or treating budget exhaustion as success.
- Reassess applicable `implementation_check` records if blockers, capacity or release conditions change. Refresh Q&A backup and `delivery_readiness`; do not imply that a prior review covered materially changed content.

These are main-agent/human impact judgments. Valid references do not prove the updated recommendation is causal, feasible or accepted by stakeholders.

## Content-depth revision flow

When the feedback is that the deck is sparse or conceptual:

1. Re-open `references/content-density.md` and assess the affected pages against the page-type minimums.
2. Inspect `briefs.yaml` for missing `required_data_points`, `comparison_basis`, `analysis_method`, `evidence_ids`, `insight_annotations`, `decision_implication` and `appendix_link`.
3. Inspect `evidence.json` for insufficient facts, weak source tiers, missing periods/definitions, untraceable calculations or absent counter-evidence.
4. Create targeted hypothesis-linked research tasks for the missing content, with decision impact and stopping criteria; do not issue broad “research more” instructions.
5. Reconcile new findings into `evidence.json`, `research-log.md`, `briefs.yaml` and `assumptions.md`.
6. Decide whether the page should be enriched, split into two core pages, or supported with new appendix pages.
7. Update the executive summary if new analysis changes the quantified impact, recommendation, risk or decision request.
8. Rerun content-depth, deck-density, evidence, horizontal-logic and rendering QA for all impacted pages.

Examples:

- A market page with one CAGR becomes a historical trend + segment breakdown page, supported by a forecast-methodology appendix.
- An architecture page with five layers gains current-state constraints, target SLAs, design decisions, control points, trade-offs and an implementation-sequence appendix.
- A roadmap with three generic phases gains scoped assets, owners, deliverables, exit criteria, dependencies, target KPIs and critical-path markers.
- A vendor comparison with unsupported scores gains requirements traceability, evidence behind scores, TCO assumptions, risk/lock-in analysis and sensitivity.

## Revision QA routing

| Change type | Required QA rerun |
|---|---|
| Action title / conclusion change | Read-only title test, title-quantification completion, hypothesis disposition, horizontal logic and evidence-strength check |
| Number or calculation change | Update `evidence.json`, verify formula/input IDs and rerun deck-wide numeric consistency checks |
| Source or definition change | Evidence reconciliation, comparability review and all pages using the fact |
| Page add/delete/reorder | Problem/page coverage, hypothesis mapping, horizontal logic, tracker, page-number and appendix/delivery-reference checks |
| Content-depth expansion | Page brief gate, targeted Evidence Research, content-depth QA, deck-density QA, affected executive-summary/appendix checks and rendering QA |
| New appendix page | Core-page reference, source/methodology QA and page-number checks |
| Wording / layout only | Rendering review can stay scoped to the changed page unless claim strength changes; the current-draft freeze gate still applies |

After any revision, run the freeze brief gate on the **updated current draft**, not on or into `baseline/`:

```bash
python scripts/qa_briefs.py <private-draft-dir>/briefs.yaml \
  --facts <private-draft-dir>/evidence.json \
  --stage freeze \
  --json
```

The default research stage is useful while investigating changes, but does not authorize a revised release. Resolve errors and manually review evidence sufficiency, applicable implementation checks and any changed readiness claims. Supply the reconciled, freeze-gated revision state through assembler `ctx`; do not overwrite the original baseline to make workers see the updates.

After assembly, rerun final-file QA with both facts and current briefs, and render-check affected pages:

```bash
python scripts/qa_pptx.py <private-draft-dir>/output/<deck-name>_v<major>.<minor>.pptx \
  --facts <private-draft-dir>/evidence.json \
  --briefs <private-draft-dir>/briefs.yaml \
  --json
```

Reconcile and revalidate affected semantic exhibit manifests where applicable. Refresh Q&A against the revised rendered pages before recording the output version.

## Version discipline

Output file naming:

```text
<deck-name>_v<major>.<minor>.pptx
```

- `minor` increments for local revisions.
- `major` increments for structural storyline changes, material new research, new core pages or renewed confirmation.
- Every version must add one line to `changelog.md`: date, changed pages, reason, issue/hypothesis and evidence impact, density impact and QA performed; include changed implementation/readiness status where applicable.
- Record the gated current-draft revision and output version while retaining the immutable original baseline and prior history.
- Client-delivery versions must come from a frozen baseline plus recorded revisions. Do not deliver ad hoc outputs that bypass this loop.

## Evidence relationship

If a revision introduces a new factual, qualitative or numerical claim, that claim must run through Step 4 Evidence Research with both support and counter-evidence checks. New numbers must be registered in `evidence.json` before appearing on slides.

Derived calculations require a formula and input fact IDs. If new evidence weakens the old action title, revise the title rather than hiding the limitation in notes.

## Recommended revision prompt shape

When a user asks for a revision, the agent should respond internally with:

1. Baseline detected or not.
2. Private draft path.
3. Feedback classification: wording, visual, evidence, content depth or structural.
4. Target pages.
5. Dependent issues, hypotheses and pages.
6. Missing page-brief fields.
7. Required evidence, hypothesis status and research-task updates.
8. Core-page split or appendix additions.
9. Current-draft freeze gate, QA rerun scope and any implementation/readiness re-review.
10. New output version name.