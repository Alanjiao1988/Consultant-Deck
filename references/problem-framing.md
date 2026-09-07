# Decision-first problem framing

Frame the problem before drafting the storyline. The issue structure identifies what must be understood to make a decision; the storyline explains the answer after testing it. Both remain revisable during Evidence Research.

Keep real issue trees, hypotheses, research priorities and stakeholder records inside the existing private draft directory described in `references/project-state.md`. The deck-level `analysis_plan` belongs inside `briefs.yaml`, not in a new public project artifact.

## Order and coverage

1. Define the decision question, scope, constraints, alternatives and known decision rights. Mark unconfirmed requirements as unconfirmed rather than implying sponsor agreement.
2. Decompose the question using an explicit basis, such as process stage, value driver, customer segment or decision alternative. Review sibling issues for overlaps and omissions; do not impose a fixed branch count.
3. Give each leaf issue at least one falsifiable hypothesis. State what must be true and what observation would disprove the claim. Distinguish symptoms, association and tested causal explanations.
4. Have one main agent draft provisional action titles and page briefs. Select an archetype as a communication aid, not as proof that the problem is fully covered.
5. Research support and counter-evidence, revise hypotheses and titles, and reconcile the evidence before the freeze gate. A preliminary conclusion is not an instruction to find only confirming evidence.

Review two separate maps:

- **Problem coverage:** decision question → issues → leaf hypotheses, including competing explanations and unresolved unknowns.
- **Page coverage:** hypotheses → page IDs → registered evidence, with rejection, risk and appendix analysis retained where needed.

A complete page list does not prove complete problem coverage. Conversely, not every issue needs its own slide: several hypotheses can share a page, and one hypothesis can require several pages. `driver_tree()` renders an exhibit; it does not establish a valid decomposition or causal model.

## `analysis_plan` contract

The Python entry point is `qa_briefs.run_qa(..., *, stage="research")`; the CLI accepts `--stage {research,freeze}`. The default `research` stage preserves legacy partial planning. Passing draft QA does not authorize a baseline freeze.

At `freeze`, supplied facts are required for analytical pages. A top-level `analysis_plan` is required when the deck contains non-exempt **core** pages. An appendix-only deck does not require this plan, although its analytical pages still require facts. Covers and other existing exemptions, including explicitly requested conceptual-framework pages, do not create the core-plan requirement. A qualitative-exhibit page is an alternative evidence contract, not a concept-page exemption.

| Plan field | Content |
|---|---|
| `decision_question` | Nonempty string stating the decision question |
| `issues` | List of issue mappings |
| `hypotheses` | List of hypothesis mappings |
| `research_tasks` | Optional home for the research records in `references/orchestration.md`; research sufficiency is not automatically determined |

Each issue contains `id`, `question`, `decomposition_basis` and optionally `parent_id`. Omit `parent_id` or use `null` for a root. Issue IDs must be unique, parents must exist, and parent relationships must not form cycles. Every leaf issue must have a hypothesis at freeze.

Each hypothesis records:

| Field | Content |
|---|---|
| `id`, `issue_id` | Unique hypothesis ID and the issue it tests |
| `claim` | Testable proposed explanation or decision claim |
| `must_be_true` | Necessary condition for accepting the claim |
| `disproof_test` | Observation or test that could invalidate the claim |
| `status` | `supported`, `refuted` or `unresolved` |
| `supporting_evidence_ids`, `counter_evidence_ids` | Registered evidence references; retain both sides |
| `counter_search_summary` | Actual counter-search outcome and limitations, not an invented search |
| `decision_critical` | Explicit boolean describing whether this uncertainty can change the decision |
| `disposition` | Consequence for the recommendation, further work or rejection |
| `uncertainty_owner` | Role or name responsible for a retained unresolved noncritical uncertainty; not invented approval |
| `page_ids` | Canonical mapping to page briefs; no duplicate hypothesis field is required on individual pages |

Freeze checks require:

- `supported` hypotheses to have at least one supporting evidence ID, and `refuted` hypotheses to have at least one counter-evidence ID;
- every terminal claim (`supported` or `refuted`) to retain a counter-search summary;
- no unresolved decision-critical hypothesis; an unresolved noncritical hypothesis needs an explicit disposition bounding decision impact and an `uncertainty_owner`;
- all referenced issues, pages and evidence to exist, and every non-exempt core page to be mapped by at least one hypothesis;
- the support and counter-evidence IDs for each hypothesis to appear in the **combined** `evidence_ids` of its linked page briefs. This does not require every linked page to repeat every fact.

Refuted hypotheses stay in the record. They may link to rejection, risk or appendix analysis; they must not become recommendations merely because contradictory analysis was omitted. The main agent must judge whether the disposition genuinely follows the evidence.

### Fictional planning excerpt

This excerpt illustrates an early hypothesis, not verified evidence or a freeze-ready draft. The unresolved critical hypothesis deliberately prevents freeze; its page IDs must resolve in the actual private draft.

```yaml
analysis_plan:
  decision_question: Should a fictional service team test queue redesign before adding capacity?
  issues:
    - id: I_WAIT
      question: What explains the waiting time?
      decomposition_basis: Process-stage delay, tested against workload and staffing
      parent_id: null
  hypotheses:
    - id: H_HANDOFF
      issue_id: I_WAIT
      claim: Handoff batching rather than staffing is the main waiting-time driver
      must_be_true: Comparable cases accumulate delay at handoffs outside peak-load periods
      disproof_test: Reject the claim if workload or case mix explains the observed delay
      status: unresolved
      supporting_evidence_ids: []
      counter_evidence_ids: []
      counter_search_summary: "Pending; stage-level and workload checks have not been performed"
      decision_critical: true
      disposition: Hold the redesign recommendation until competing explanations are tested
      page_ids: [2, 3]
```

## Research, implementation and delivery judgment

Use hypothesis-linked research tasks to prioritize unknowns that could change the decision. Record qualitative priority with a rationale, a reversal condition, must-resolve unknowns, a research budget and an honest stopping rationale. See `references/orchestration.md` for the record fields and stopping concepts.

Critical unknowns must resolve or the recommendation must change so it no longer depends on them. A budget limit or unavailable source is not evidence of success; escalate rather than weaken verification or density requirements. Do not turn a material uncertainty into a harmless one merely by changing its label.

For recommendations, manually review `implementation_check` in `references/exhibit-planning.md`: why the change has not happened, what is known about prior attempts, and how this recommendation removes the persistent blocker. Unknown client history must remain unknown.

After freeze and rendering, prepare likely Q&A using the actual pages, evidence and appendix backup. Maintain private `delivery_readiness` records, including unconfirmed decision rights and unresolved dissent. Preparation does not authorize contacting stakeholders or sending a deck; communication may be claimed only when user-provided evidence confirms it.

These are main-agent/human responsibilities. Structural QA checks records and references; it does **not** prove business MECE, causality, sufficient research, feasibility, sponsor agreement or client readiness. Source authority, counter-evidence, numerical density, qualitative-exhibit alternatives, serial storyline ownership, single-process PPTX assembly and typography rules remain unchanged.

## Conceptual provenance

This is original repository guidance. The comparison drew conceptual inspiration from the following third-party material pinned to commit `3ca573be6ae3b216c959cbb865c4eaf7d62fd0bb`:

- [Structured problem-solving prompts](https://github.com/MichaelRochonnn/mckinsey-bcg-consulting/blob/3ca573be6ae3b216c959cbb865c4eaf7d62fd0bb/structured-problem-solving-mckinsey/SKILL.md)
- [Proposal and implementation considerations](https://github.com/MichaelRochonnn/mckinsey-bcg-consulting/blob/3ca573be6ae3b216c959cbb865c4eaf7d62fd0bb/consulting-proposal-structures/references/advanced-techniques.md)
- [Presentation and audience preparation](https://github.com/MichaelRochonnn/mckinsey-bcg-consulting/blob/3ca573be6ae3b216c959cbb865c4eaf7d62fd0bb/effective-presentation-communication-2/SKILL.md)

These are independent third-party heuristics, not official McKinsey or BCG standards. No license was identified in that repository (license metadata was `null`); no third-party prose or code is reproduced here. This method does not adopt fixed research ratios, blanket no-correction windows, correlation-as-causation, coercive stakeholder tactics or broad numerical-error tolerances.
