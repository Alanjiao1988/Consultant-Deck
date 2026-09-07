# Exhibit planning

Every slide must have a page brief before production. A page brief is not only a layout instruction; it is the analytical contract for the page.

Use `references/content-density.md` as the default quality bar. Unless the user explicitly asks for a short executive brief, analytical decks should use research-heavy consulting mode.

Start with the decision question, issue decomposition and falsifiable hypotheses in `references/problem-framing.md`, then draft a provisional storyline and page briefs. Keep them revisable through Evidence Research; do not freeze conclusions to make parallel page planning easier.

The top-level `analysis_plan` lives inside private `briefs.yaml`, alongside `pages`. Hypothesis `page_ids` are the canonical mapping; individual pages need not repeat hypothesis IDs. Review problem coverage separately from page coverage. At freeze, every non-exempt core page must be mapped, and each hypothesis's supporting/counter evidence must appear among the `evidence_ids` of its linked briefs.

## Page brief template

| Field | Description |
|---|---|
| Page role | Core argument, supporting analysis, recommendation, decision or appendix |
| Key question | The business question this page answers |
| Action title | The evidence-backed conclusion placed at the top of the slide |
| Title quantification | Numeric anchor for the title, a dedicated research task, or a justified non-numeric rationale |
| Evidence IDs | Facts and calculations already registered in `evidence.json` |
| Required data points | Specific numbers, definitions, quotes or facts that must appear on the page |
| Quantification | The core baseline, target, gap, range or metric the page will establish |
| Comparison basis | The analytical comparison type: peer, historical period, segment, geography or scenario |
| Benchmark | The actual comparable entity, value, range or threshold, including its source |
| Analysis method | Trend, bridge, benchmark, decomposition, scoring, sensitivity, scenario or synthesis |
| Primary exhibit | The chart, table or analytical visual that proves the title |
| Insight annotations | Two to four implications to call out directly on the exhibit |
| Decision implication | What this means for the audience's decision or next action |
| Implementation check | Recommendation/roadmap blocker, capacity and release-condition assessment; requires manual review where applicable |
| Data source | Source, retrieval date, calculation basis or explicit `team assumption` |
| Caveat | Limitations, assumptions, counter-evidence or uncertainty |
| Appendix link | Backup page containing methodology, detail or source table |
| Density target | Executive, standard, research-heavy or the existing qualitative-exhibit alternative contract |
| Minimum registered numbers | Optional page-specific override for final PPTX density QA |
| Unresolved gaps | Missing evidence that must be researched, assumed visibly or removed |

`Comparison basis` and `Benchmark` are deliberately separate. `Comparison basis` describes the method, such as peer comparison. `Benchmark` identifies the actual comparator and value, such as `peer median = 35%, derived from Peer A/B/C FY2025 filings`.

## Recommended YAML structure

Fictional page-level excerpt for the `pages` list; the values and source labels below are illustrative, not verified facts. A complete private draft must also contain the applicable `analysis_plan` and registered evidence.

```yaml
page: 5
page_role: core_argument
key_question: What is driving the margin gap versus peers?
action_title: Product mix and service-delivery cost explain most of the 6.2-point margin gap
title_quantification:
  status: resolved
  metric: margin gap
  value: 6.2
  unit: percentage_points
content_density_target: research-heavy
min_registered_numbers: 3
evidence_ids: [F018, F019, F020, F021, C006]
required_data_points:
  - company gross margin for the last five years
  - peer median and interquartile range
  - revenue mix by segment
  - delivery-cost bridge by major driver
quantification:
  baseline: company margin 24.8%
  target: peer median 31.0%
  gap: 6.2 percentage points
comparison_basis:
  type: peer_and_historical
  periods: [FY2022, FY2023, FY2024, FY2025, LTM]
benchmark:
  type: peer_median
  entities: [Peer A, Peer B, Peer C]
  value: 31.0
  unit: "%"
  source: peer filings and team calculation
analysis_method: variance_bridge
primary_exhibit: margin bridge plus five-year peer benchmark
insight_annotations:
  - mix shift explains roughly half of the gap
  - delivery cost remains structurally above peer median
  - pricing is a secondary rather than primary driver
decision_implication: prioritize service-delivery redesign before broad price increases
data_source:
  - company filings
  - peer filings
  - team calculation
caveat: segment disclosures are not perfectly comparable
appendix_link: A7
unresolved_gaps: []
```

## Action-title quantification workflow

If the proposed action title has no number, range or threshold, create a dedicated `title_quantification` research task during planning, unless it is a genuinely qualitative decision using the explicit justification path below.

Example:

```yaml
title_quantification:
  status: research_task
  task: Find a defensible quantified delivery-cycle reduction versus the current baseline
  required_output:
    - current median cycle time
    - target or observed cycle time
    - sample and period
    - source and caveat
  attempts: 0
```

After at least three actual, reasonable searches with no defensible result, the task may become `justified_non_numeric`. This fictional completion example is a schema illustration, not a claim that searches were executed; replace it with the real query record:

```yaml
title_quantification:
  status: justified_non_numeric
  rationale: No comparable cycle-time disclosures were found in the logged searches; registered qualitative evidence supports only a bounded non-numeric conclusion
  attempts: 3
  search_log: research-log.md#page-5-title
```

A genuinely qualitative decision may instead use:

```yaml
title_quantification:
  status: justified_non_numeric
  basis: qualitative_decision
  rationale: The decision assigns an accountable release role rather than asserting a measurable performance improvement
```

At freeze, a non-numeric analytical title requires `status: justified_non_numeric`, a substantive `rationale`, and either actual `attempts >= 3` plus `search_log`, or `basis: qualitative_decision`. Do not invent searches for a qualitative governance decision. Neither path waives the page's ordinary or qualitative-exhibit evidence contract.

Numeric titles need not supply `title_quantification`. If supplied, it must be completed: `resolved` with `metric`, `value` and `unit`, or a justified rationale through the applicable path above. A pending `research_task` never passes freeze, even when the current title already contains digits. The default research-stage check allows unfinished planning; it does not authorize baseline freeze.

Do not insert an unsupported number merely to make the title look stronger.

## Quantification quality

A valid `quantification` field should identify at least one of:

- baseline → target → gap;
- current value versus benchmark;
- historical start and end values plus growth;
- downside/base/upside range;
- component values that reconcile to a total;
- threshold and actual performance;
- scope, budget and exit gate by implementation wave.

A label such as `cost improvement` is not quantification.

## Benchmark quality

A valid benchmark should identify the comparator, number and definition. Useful benchmark types include:

- own historical performance;
- named peers or peer median;
- industry average or best-in-class threshold;
- contractual SLA or regulatory threshold;
- management guidance;
- base case versus upside/downside;
- approved budget, hurdle rate or target KPI.

When no external benchmark is available, use a clearly labeled internal threshold or scenario and explain the limitation.

For analytical pages at freeze, `benchmark` must be a mapping with:

- `entity` or `entities`, **or** a named `type` paired with an explicit `threshold`;
- a numeric `value`, `values`, `range` or `threshold`;
- `source` or benchmark `evidence_ids` referencing registered evidence.

A type alone, such as `type: peer_median`, is insufficient. `comparison_basis: peer` describes a method, not a concrete benchmark. A named threshold must still be real or visibly labeled as an assumption; structural validation does not prove comparability or approval. For a qualitative exhibit, use its named reviewed universe and actual coverage as the comparator, not an invented magnitude or score. The alternative body-density contract remains governed by `references/content-density.md`.

## Implementation check for recommendations

Recommendation and roadmap page briefs may use an `implementation_check` mapping. The main agent/human must review it for applicable recommendations; the structural core QA does not decide whether implementation is feasible.

| Field | Review question |
|---|---|
| `why_not_already` | What persistent constraint explains why this has not happened? |
| `previous_attempts` | What was actually attempted, with what result? Mark unknown client history as unknown |
| `blocker_evidence_ids` | Which registered evidence supports the blocker? If discovery is needed, record an explicitly unverified assumption instead of inventing evidence |
| `capacity_gap` | Which skills, time, funding, authority or operational capacity are missing? |
| `mitigation` | How does this recommendation remove or reduce the specific blocker, rather than repeat earlier advice? |
| `accountable_owner` | Who owns removal of the blocker? Distinguish a proposed role from a confirmed assignment |
| `release_condition` | What verified condition must hold before the recommendation or wave proceeds? |

Fictional discovery-stage example:

```yaml
implementation_check:
  why_not_already: "Unverified assumption: release permissions may prevent local queue changes"
  previous_attempts: "Unknown; no client history supplied"
  blocker_evidence_ids: []
  capacity_gap: "Unverified; service-owner availability needs discovery"
  mitigation: Validate permissions and capacity before scheduling the pilot
  accountable_owner: "Proposed service-owner role; assignment unconfirmed"
  release_condition: Hold rollout until authority and delivery capacity are verified
```

This supplements the existing roadmap's owners, deliverables, KPI gates, resources, dependencies and critical path, and the risk page's triggers and residual risk. It does not replace either. Never invent prior failed attempts or imply that an unverified blocker has been removed.

## Quality bar

- No evidence, no page.
- No quantification or approved qualitative-exhibit contract, no analytical page.
- No comparison method and concrete benchmark (or approved classification/coverage universe), no analytical page.
- The exhibit must prove the action title, not merely decorate the page.
- Core analytical pages normally require 4–8 evidence items; two is the minimum floor.
- Research-heavy page bodies must normally expose at least 3 unique registered numeric facts; the existing qualitative-exhibit substitute contract must be explicit when used.
- A single statistic without history, peer, segment or scenario context is usually insufficient.
- If the evidence is complex, retain the conclusion in the core deck and move methodology, source tables and sensitivities into a linked appendix page.
- If a data point is illustrative, label it clearly and register it as an assumption.
- Generic frameworks, icon rows and architecture boxes must be supplemented with quantified baselines, targets, design decisions, trade-offs or implementation detail.
- If the action title is stronger than the available evidence, weaken the title or continue research.

## Research task derivation

Convert every unresolved field into a research task before production. Tasks should be granular enough that a researcher can return usable facts rather than a general summary.

Bad task:

```text
Research the cloud market.
```

Good task:

```text
For page 4, retrieve 2022–2026 public-cloud revenue or market-size estimates from at least one primary or recognized institutional source; return at least three time points, calculate CAGR, compare one to two relevant providers or an industry benchmark, define included service categories, and find one credible source that challenges the base forecast.
```

A research task that returns only one isolated number is incomplete unless the source itself exposes no time series or comparables and the limitation is recorded.

Link each task to `hypothesis_ids` and record `decision_impact`, priority with rationale, `reversal_condition`, `must_resolve_unknowns`, `research_budget`, `stop_reason` and `stop_rationale` as specified in `references/orchestration.md`. Budget exhaustion or unavailable data does not resolve a critical unknown. Keep actual queries and rejected sources in private `research-log.md`.

## Completion test

A page brief is ready for production only when:

1. the action title is supported by registered evidence;
2. any supplied title task is complete, and a non-numeric title satisfies one of the explicit freeze paths above;
3. the required data points are available or visibly marked as assumptions;
4. `quantification` identifies the central metric, gap, range or decomposition, or the approved qualitative-exhibit contract is explicit;
5. a comparison basis and concrete benchmark are defined, or the qualitative exhibit has its defined classification/coverage universe;
6. the page has two to four planned insight annotations;
7. the decision implication is explicit;
8. detailed backup has an appendix destination where needed;
9. retained unresolved noncritical hypotheses have a bounded disposition and uncertainty owner; critical unknowns have resolved or the recommendation has changed;
10. the applicable `analysis_plan` and page/evidence mappings pass `qa_briefs.py --stage freeze` with facts supplied;
11. applicable recommendations have a manually reviewed implementation check, including how persistent blockers will be removed.

Covers, section dividers and explicitly requested conceptual-framework pages are exempt from numeric minimums, but not from storyline relevance. Explicit framework pages should remain within the deck-level limit defined in `references/content-density.md`.

After freeze and rendering, use the actual pages and appendix links for Q&A preparation and private `delivery_readiness` review. A complete page brief or structural QA pass is not proof that stakeholders have reviewed or accepted the recommendation.
