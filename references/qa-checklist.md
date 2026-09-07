# Consulting QA checklist

Use this checklist together with `references/content-density.md`. A visually correct deck can still fail consulting QA if it lacks evidence, comparison, analytical depth or implementation detail.

Structural checks validate fields and references, not business MECE, causality, research sufficiency, sponsor agreement or client readiness. The main agent/human owns those judgments; research-priority, implementation and delivery-preparation records are not additional automatic proof.

## Problem-framing QA

- The decision question, scope, constraints and alternatives were framed before provisional titles.
- Issue decomposition uses a stated basis; sibling overlaps and missing decision-relevant issues have been reviewed without a fixed branch-count rule.
- Problem coverage (issues and hypotheses) is reviewed separately from page coverage.
- Each leaf issue has a falsifiable hypothesis with `must_be_true` and `disproof_test`; plausible competing explanations are considered.
- Hypothesis status follows the evidence, not the desired recommendation; association alone does not establish causality.
- Supported/refuted hypotheses retain a counter-search summary, and refutations remain visible in rejection, risk or appendix analysis.
- Unresolved decision-critical hypotheses block freeze. Retained noncritical uncertainty has a disposition bounding decision impact and an `uncertainty_owner`, not invented approval.
- Hypothesis `page_ids` cover every non-exempt core page; support/counter IDs appear among the evidence IDs of the linked page briefs.

Use `references/problem-framing.md` for the `analysis_plan` schema and the distinction between structural validity and analytical judgment.

## Storyline QA

- Titles remained provisional through Evidence Research and were reconciled before baseline freeze.
- Horizontal logic: reading only action titles tells a complete story.
- Pyramid test: the deck leads with the answer, then supports it.
- SCQA: context, complication, question and answer are clear.
- Decision test: the requested decision or action is explicit.
- Coverage test: the storyline covers diagnosis, quantified impact, recommendation, implementation, risk and decision.
- Redundancy test: no page exists only because it is common in a consulting template.
- Quantified-title test: analytical titles contain a defensible number/range where available, or have a completed `title_quantification` task and documented rationale.

## Page QA

- One page, one message.
- Action title is a conclusion, not a topic label.
- Evidence on the page supports the title directly.
- So-what and now-what are explicit where needed.
- The page contains a comparison, trend, benchmark, decomposition, scenario or other defined analytical method.
- The page brief contains both a central `quantification` and a concrete `benchmark`, or the existing approved qualitative-exhibit contract.
- Core analytical pages contain at least 2 registered evidence IDs and normally 4–8 in research-heavy mode.
- Research-heavy analytical page bodies expose at least 3 unique registered numeric facts unless explicitly exempt or using the approved qualitative-exhibit substitute contract.
- The exhibit includes two to four insight annotations, not only raw numbers.
- A single statistic is not presented without period, definition and comparison context.
- Complex backup analysis is moved to a linked appendix page rather than omitted.
- Conceptual frameworks and architecture diagrams include quantified baselines or targets, design decisions, trade-offs and dependencies.
- Roadmaps include owners, deliverables, decision gates, measurable exit criteria, critical dependencies and quantified wave scope.
- Applicable recommendations have a manually reviewed `implementation_check`: persistent blocker, evidenced prior attempts or honestly unknown history, capacity gap, targeted mitigation, accountable owner and release condition.
- Strong qualitative statements such as `显著提升` or `rapidly growing` include a number, range, threshold or visible evidence basis.
- A categorical jurisdiction map names one classification dimension, shows reviewed/displayed coverage and as-of date, uses no more than 12 markers and 6 categories, and links to an appendix table.
- A map is not used as a decorative substitute for a benchmark bar, small multiple, heatmap or detailed jurisdiction matrix.

## Quantification test

For every non-exempt analytical page, ask three mandatory questions:

1. **Number or approved alternative:** Is the conclusion supported by visible, registered numeric facts/calculations, or by the existing qualitative-exhibit evidence contract?
2. **Benchmark:** Is the number compared with history, peers, a scenario, a threshold or a target using a consistent definition, or does the qualitative exhibit use its defined classification/coverage universe?
3. **Definition and source:** Are the unit, period, entity, calculation basis and source traceable?

If any answer is `no`, return the page to Step 4 Evidence Research. Do not repair the page by adding unsupported numbers, generic prose or smaller text.

Also verify:

- baseline, target and gap reconcile where applicable;
- time series contains enough comparable periods to establish direction;
- peer or scenario comparisons use the same definition;
- derived metrics identify formulas and input evidence IDs;
- chart labels, table values and evidence.json agree;
- a non-numeric title has `justified_non_numeric` plus rationale and either at least three actual attempts with a search-log reference or `basis: qualitative_decision`;
- no supplied `title_quantification` remains a pending `research_task`, even if the title already contains digits;
- a concrete numeric benchmark names an entity/entities or a type with explicit threshold, includes a numeric value/values/range/threshold and supplies a source or evidence IDs.

## Content-depth QA

For each core page, answer yes or no:

1. Does the page contain the specific facts promised in the page brief?
2. Is there enough evidence to challenge the conclusion rather than merely illustrate it?
3. Is there at least one meaningful comparison basis and concrete benchmark, or the approved qualitative exhibit's defined classification/coverage universe?
4. Are calculations reproducible from the stated inputs?
5. Does the page explain why the finding matters?
6. Does it identify a decision, action or implication?
7. Is the main caveat visible or available in the notes/appendix?
8. Would removing the page weaken the decision logic?

Any core page with two or more `no` answers must be revised or removed. A failed Quantification test is independently sufficient to return the page to Step 4.

## Deck-level density QA

For a typical 10-page core deck in research-heavy mode, verify that the deck contains approximately:

- 25–50 non-duplicative facts or calculations in `evidence.json`;
- 8–15 distinct, relevant sources;
- at least 5 data-bearing analytical exhibits;
- at least 3 appendix pages covering source detail, methodology, sensitivities or backup analysis;
- one primary source for each major conclusion when available;
- two independent source families for high-impact market, financial or regulatory claims;
- no more than approximately 25% explicitly requested conceptual-framework pages.

These are quality floors, not reasons to split facts artificially. If the topic genuinely has less evidence, record the limitation and weaken the conclusions.

## Evidence QA

- Every non-obvious factual claim is sourced or explicitly marked as an assumption.
- Estimates include calculation basis and formula.
- Demonstration data is visibly labelled as illustrative.
- Units, time periods, currencies and definitions are consistent.
- Major conclusions have both support and counter-evidence research.
- Source hierarchy favors primary and authoritative sources.
- Retrieval dates are recorded for current or changeable information.
- Management claims are distinguished from independently verified evidence.
- Derived metrics can be traced to registered source facts.
- Evidence IDs used on slides exist in `evidence.json` and are assigned to the correct pages.
- Data-density requirements never justify fabrication or unsupported extrapolation.
- Every jurisdiction classification has its own evidence coverage; a source for one group member is not silently generalized to the whole group.

## Research-decision QA

- Research tasks identify hypotheses, decision impact, `high`/`medium`/`low` priority with rationale, reversal conditions and must-resolve unknowns.
- Budgets are explicit planning assumptions; actual queries, rejected sources and definition conflicts remain in the private research log.
- Stopping records explain `evidence_sufficient`, `decision_stable_with_disclosed_uncertainty`, `data_unavailable` or `budget_exhausted`; the last two are not successes.
- Remaining critical unknowns are resolved or change the recommendation; they are not relabeled noncritical merely to pass freeze.
- Budget exhaustion escalates the gap rather than lowering verification, counter-evidence or density requirements.
- The main agent/human judges whether the tests and counter-search are sufficient. A query count, populated field or numeric fact budget does not decide that judgment.

## Executive summary QA

- The executive summary synthesizes 3–5 conclusions rather than repeating section names.
- Each conclusion links to supporting pages and evidence IDs.
- Expected impact is quantified.
- The decision required is explicit.
- The primary risk or success condition is visible.
- The recommendation is consistent with the detailed analysis and scenarios.

## Appendix QA

- Every appendix page has a clear purpose and source line.
- Core pages reference appendix backup where needed.
- Full peer tables, formulas, assumptions and sensitivity outputs are retained.
- Counter-evidence and rejected alternatives are not silently discarded.
- Appendix content is readable at approved font sizes.
- The appendix does not contain unexplained raw-data dumps.
- Map appendix tables retain jurisdiction, entity type, members, category, note, evidence IDs, as-of date, source and caveat.

## Visual QA

- Fonts include both Arial and Microsoft YaHei in XML.
- Layout stays within margins; automated QA uses conservative text-overflow and independent-textbox-overlap heuristics.
- Exact alignment, page-number continuity and complex intentional layering still require rendered-image or manual review.
- Palette uses approved theme tokens; categorical maps may use the bounded `map.category_palette` in `assets/theme.json`.
- Charts are PowerPoint-native when possible.
- Categorical maps use a vector SVG base plus native PowerPoint markers, labels, leader lines and insight rail; low-polygon continent shapes are not the default.
- Source line and page number are present where required.
- No font is reduced below the approved minimum to force excess content onto a page.
- Dense analysis uses tables, chart-plus-table combinations, benchmark bars, driver trees, small multiples, annotated charts, bridges and insight rails rather than paragraphs.
- If a page is unreadable, split it into two pages instead of shrinking text.
- Rendered map review confirms recognizable geography, readable labels, no material collisions, neutral political treatment and a visible caveat.

## Automated QA

Run page-brief and evidence-budget QA at the freeze stage before production:

```bash
python scripts/qa_briefs.py <private-draft-dir>/briefs.yaml \
  --facts <private-draft-dir>/evidence.json \
  --stage freeze \
  --json
```

The default `--stage research` preserves partial draft planning and is not permission to freeze. Freeze requires supplied facts for analytical pages and a top-level `analysis_plan` for non-exempt core pages, plus the hypothesis/reference, title-task and concrete-benchmark checks documented in `references/problem-framing.md` and `references/exhibit-planning.md`. Appendix-only decks and existing exempt pages do not independently create the core-plan requirement.

Resolve all errors before freezing the baseline. Review warnings explicitly; research-heavy evidence-budget and appendix-depth warnings should normally be fixed rather than ignored. For revisions, rerun the freeze gate on updated current briefs without overwriting the immutable baseline, then record the version.

For data-driven exhibits such as categorical jurisdiction maps, also run semantic manifest QA:

```bash
python scripts/qa_exhibits.py <output>/deck.exhibits.json \
  --facts <private-draft-dir>/evidence.json \
  --fail-on-warning \
  --json
```

This validates classification dimensions, legend/category consistency, jurisdiction notes, anchor registration, group membership, coverage, caveats, dates and evidence references. The manifest is the source of truth because a PPTX scanner cannot reliably infer business meaning from marker colours.

After PPTX generation, run:

```bash
python scripts/qa_pptx.py path/to/deck.pptx \
  --facts path/to/evidence.json \
  --briefs path/to/briefs.yaml \
  --json
```

For map pages, run the render smoke check and inspect the generated PNG:

```bash
python scripts/qa_map_render.py path/to/deck.pptx --json
```

`qa_pptx.py` checks registered-number density, unsupported strong qualitative claims, fact consistency, source-line signals, terminology, fonts and bounds. `qa_exhibits.py` checks semantic exhibit contracts. `qa_map_render.py` catches blank SVG output, gross clipping and structural render failures. Warnings should be reviewed manually; errors should be fixed before delivery. Automated QA does not replace source validation, calculation review, geopolitical review or executive skim testing.

## Delivery-readiness and Q&A review

After freeze and rendering, prepare answers using the actual deck, not only the provisional titles:

- Maintain private `delivery_readiness` records for stakeholder groups, decision rights, likely objections, `linked_pages`, `evidence_ids`, response/appendix backup, `pre_read_status` and `unresolved_dissent`.
- Check the recommendation, rejected alternatives, sensitivities, implementation blockers and uncertain assumptions against likely questions. Keep unsupported answers pending rather than inventing reassuring evidence.
- Use `pre_read_status` values `not_sent`, `shared` or `reviewed`; the last two need user-provided evidence that communication actually happened. Pending or not-requested preparation is honest.
- Distinguish confirmed decision rights and assignments from proposed roles. Do not claim sponsor agreement from a prepared record or silence.
- Keep dissent visible with its decision impact and response; agreement from every stakeholder is not required.
- Treat these as preparation records, not authorization to contact people or send decks. The main agent/human judges readiness; a structural pass does not establish it.
- If Q&A preparation changes evidence, recommendations or pages, use `references/revision-loop.md` and rerun the current-draft freeze gate.
