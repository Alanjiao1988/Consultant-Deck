from pathlib import Path
from copy import deepcopy
import json
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.qa_briefs import main, run_qa


def write_yaml(path, data):
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def evidence_records(page=2):
    return {
        "facts": [
            {
                "id": f"F00{i}",
                "claim": f"Fact {i}",
                "value": i * 10,
                "unit": "%",
                "period": "FY2025",
                "definition": "Test fact",
                "source_type": "filing",
                "source_tier": 1,
                "source": f"Source {i}",
                "retrieved": "2026-07-10",
                "used_on_pages": [page],
            }
            for i in range(1, 5)
        ],
        "calculations": [],
    }


def valid_page():
    return {
        "page": 2,
        "page_role": "core_argument",
        "key_question": "What drives the performance gap?",
        "action_title": "3 operating drivers explain most of the 6-point performance gap",
        "content_density_target": "research-heavy",
        "evidence_ids": ["F001", "F002", "F003", "F004"],
        "required_data_points": [
            "five-year company trend",
            "peer median",
            "segment decomposition",
        ],
        "quantification": {"baseline": "24%", "target": "30%", "gap": "6 points"},
        "comparison_basis": {"type": "peer_and_historical", "periods": ["FY2024", "FY2025"]},
        "benchmark": {"type": "peer median", "value": "30%", "source": "Source 2"},
        "analysis_method": "variance_bridge",
        "primary_exhibit": "driver bridge plus peer benchmark",
        "insight_annotations": ["Driver A explains half the gap", "Driver B remains above peer median"],
        "decision_implication": "Prioritize operating redesign before pricing changes",
        "data_source": ["Source 1", "Source 2", "Source 3", "Source 4"],
        "caveat": "Peer definitions are not perfectly comparable",
        "appendix_link": "A2",
        "unresolved_gaps": [],
    }


def freeze_document():
    page = valid_page()
    page["benchmark"]["entities"] = ["Peer A", "Peer B"]
    return {
        "content_density_target": "research-heavy",
        "analysis_plan": {
            "decision_question": "Should operating redesign precede pricing changes?",
            "issues": [
                {"id": "I1", "question": "What explains the performance gap?", "decomposition_basis": "Operating versus pricing drivers"}
            ],
            "hypotheses": [
                {
                    "id": "H1",
                    "issue_id": "I1",
                    "claim": "Operating redesign should precede pricing changes",
                    "must_be_true": "Operating drivers explain the material gap",
                    "disproof_test": "Comparable pricing effects explain more of the gap",
                    "status": "supported",
                    "supporting_evidence_ids": ["F001", "F002"],
                    "counter_evidence_ids": ["F004"],
                    "counter_search_summary": "Synthetic competing-driver evidence is retained",
                    "decision_critical": True,
                    "disposition": "Prioritize operating redesign, subject to peer comparability",
                    "page_ids": [2],
                }
            ],
        },
        "pages": [page],
    }


def freeze_findings(tmp_path, document=None, facts=None):
    briefs = write_yaml(tmp_path / "briefs.yaml", freeze_document() if document is None else document)
    evidence = write_json(tmp_path / "evidence.json", evidence_records() if facts is None else facts)
    return run_qa(briefs, evidence, stage="freeze")


def test_valid_research_heavy_page_passes(tmp_path):
    briefs = write_yaml(
        tmp_path / "briefs.yaml",
        {"content_density_target": "research-heavy", "pages": [valid_page()]},
    )
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    assert run_qa(briefs, facts) == []


def test_missing_analytical_fields_fail(tmp_path):
    page = valid_page()
    page["quantification"] = None
    page["benchmark"] = {}
    page["comparison_basis"] = None
    page["analysis_method"] = ""
    page["insight_annotations"] = ["Only one insight"]
    page["evidence_ids"] = ["F001"]
    briefs = write_yaml(tmp_path / "briefs.yaml", {"pages": [page]})
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    findings = run_qa(briefs, facts)
    checks = {(finding.severity, finding.check) for finding in findings}
    assert ("error", "quantification") in checks
    assert ("error", "benchmark") in checks
    assert ("error", "comparison_basis") in checks
    assert ("error", "analysis_method") in checks
    assert ("error", "content_depth") in checks
    assert ("error", "evidence_budget") in checks


def test_non_numeric_title_requires_quantification_task(tmp_path):
    page = valid_page()
    page["action_title"] = "Operating redesign should precede pricing changes"
    briefs = write_yaml(tmp_path / "briefs.yaml", {"pages": [page]})
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    findings = run_qa(briefs, facts)
    assert any(f.check == "title_quantification" and f.severity == "error" for f in findings)

    page["title_quantification"] = {
        "status": "research_task",
        "task": "Find a defensible margin-gap number for the title",
    }
    briefs = write_yaml(tmp_path / "briefs_with_task.yaml", {"pages": [page]})
    findings = run_qa(briefs, facts)
    assert not any(f.check == "title_quantification" for f in findings)


def test_unknown_evidence_id_fails(tmp_path):
    page = valid_page()
    page["evidence_ids"] = ["F001", "F002", "F003", "F999"]
    briefs = write_yaml(tmp_path / "briefs.yaml", {"pages": [page]})
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    findings = run_qa(briefs, facts)
    assert any(finding.severity == "error" and finding.check == "evidence_reference" and "F999" in finding.message for finding in findings)


def test_unresolved_gaps_fail(tmp_path):
    page = valid_page()
    page["unresolved_gaps"] = ["Missing peer capex definition"]
    briefs = write_yaml(tmp_path / "briefs.yaml", {"pages": [page]})
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    findings = run_qa(briefs, facts)
    assert any(finding.severity == "error" and finding.check == "unresolved_gaps" for finding in findings)


def test_explicit_conceptual_framework_is_exempt(tmp_path):
    briefs = write_yaml(
        tmp_path / "briefs.yaml",
        {
            "content_density_target": "research-heavy",
            "pages": [
                {
                    "page": 2,
                    "page_role": "conceptual_framework",
                    "explicitly_requested": True,
                    "action_title": "The requested framework organizes the discussion into four domains",
                }
            ],
        },
    )
    findings = run_qa(briefs)
    assert not any(finding.severity == "error" for finding in findings)


def test_framework_share_above_limit_fails(tmp_path):
    concept = {
        "page_role": "conceptual_framework",
        "explicitly_requested": True,
        "action_title": "Requested framework",
    }
    pages = [
        {"page": 2, **concept},
        {"page": 3, **concept},
        valid_page() | {"page": 4},
        valid_page() | {"page": 5},
    ]
    briefs = write_yaml(
        tmp_path / "briefs.yaml",
        {"content_density_target": "research-heavy", "max_framework_share": 0.25, "pages": pages},
    )
    findings = run_qa(briefs)
    assert any(f.check == "framework_share" and f.severity == "error" for f in findings)


def test_complete_analysis_plan_passes_freeze(tmp_path):
    assert freeze_findings(tmp_path) == []


@pytest.mark.parametrize("numeric_title", [False, True])
def test_unfinished_title_task_blocks_only_freeze(tmp_path, numeric_title):
    document = freeze_document()
    page = document["pages"][0]
    if not numeric_title:
        page["action_title"] = "Operating redesign should precede pricing changes"
    page["title_quantification"] = {"status": "research_task", "task": "Find a defensible margin gap"}
    briefs = write_yaml(tmp_path / "briefs.yaml", document)
    evidence = write_json(tmp_path / "evidence.json", evidence_records())
    assert run_qa(briefs, evidence, stage="research") == []
    assert any(f.check == "title_quantification" for f in run_qa(briefs, evidence, stage="freeze"))


@pytest.mark.parametrize("attempts", [0, 2, True, "3", 3.0])
def test_search_justification_requires_three_real_attempts(tmp_path, attempts):
    document = freeze_document()
    page = document["pages"][0]
    page["action_title"] = "Operating redesign should precede pricing changes"
    page["title_quantification"] = {
        "status": "justified_non_numeric", "rationale": "No comparable quantified outcome",
        "attempts": attempts, "search_log": "research-log.md#title",
    }
    assert any(f.check == "title_quantification" for f in freeze_findings(tmp_path, document))
    page["title_quantification"]["attempts"] = 3
    assert freeze_findings(tmp_path, document) == []
    del page["title_quantification"]["search_log"]
    assert any(f.check == "title_quantification" for f in freeze_findings(tmp_path, document))


def test_genuinely_qualitative_title_does_not_require_fake_searches(tmp_path):
    document = freeze_document()
    page = document["pages"][0]
    page["action_title"] = "Operating redesign should precede pricing changes"
    page["title_quantification"] = {
        "status": "justified_non_numeric", "basis": "qualitative_decision",
        "rationale": "This title states sequencing, not an estimated effect",
    }
    assert freeze_findings(tmp_path, document) == []
    page["title_quantification"]["rationale"] = ""
    assert any(f.check == "title_quantification" for f in freeze_findings(tmp_path, document))


@pytest.mark.parametrize("value", [None, True, float("nan"), float("inf"), "1e309"])
def test_resolved_title_requires_finite_value(tmp_path, value):
    document = freeze_document()
    document["pages"][0]["title_quantification"] = {
        "status": "resolved", "metric": "gap", "value": value, "unit": "percentage points",
    }
    assert any(f.check == "title_quantification" for f in freeze_findings(tmp_path, document))
    document["pages"][0]["title_quantification"]["value"] = 6
    assert freeze_findings(tmp_path, document) == []


@pytest.mark.parametrize("benchmark", [
    {"type": "peer comparison"},
    {"entity": "Peer A", "source": "Source 2"},
    {"entity": "Peer A", "value": 30},
    {"entity": "Peer A", "value": True, "source": "Source 2"},
    {"entity": "Peer A", "value": float("inf"), "source": "Source 2"},
    {"entity": "Peer A", "value": "1e309", "source": "Source 2"},
    {"entity": "Peer A", "value": "pending", "source": "Source 2"},
    "peer comparison",
])
def test_incomplete_benchmarks_block_freeze(tmp_path, benchmark):
    document = freeze_document()
    document["pages"][0]["benchmark"] = benchmark
    assert any(f.check == "benchmark" for f in freeze_findings(tmp_path, document))


@pytest.mark.parametrize("benchmark", [
    {"type": "investment hurdle", "threshold": "payback below 24 months", "source": "Team assumption"},
    {"entity": "Peer A", "value": "30%", "evidence_ids": ["F002"]},
    {"entity": "Historical range", "range": [20, 30], "source": "Source 2"},
    {"entity": "Budget", "value": "$1,200.50", "source": "Source 2"},
])
def test_concrete_thresholds_and_evidence_backed_benchmarks_pass(tmp_path, benchmark):
    document = freeze_document()
    document["pages"][0]["benchmark"] = benchmark
    assert freeze_findings(tmp_path, document) == []


def test_unknown_benchmark_evidence_is_rejected(tmp_path):
    document = freeze_document()
    document["pages"][0]["benchmark"] = {"entity": "Peer A", "value": 30, "evidence_ids": ["F999"]}
    assert any(f.check == "evidence_reference" and "F999" in f.message for f in freeze_findings(tmp_path, document))


def test_repeated_page_evidence_does_not_inflate_budget(tmp_path):
    page = valid_page()
    page["evidence_ids"] = ["F001", " F001 ", "F001", "F001"]
    briefs = write_yaml(tmp_path / "briefs.yaml", {"pages": [page]})
    evidence = write_json(tmp_path / "evidence.json", evidence_records())
    findings = run_qa(briefs, evidence)
    assert any(f.check == "evidence_reference" and "Duplicate ID" in f.message for f in findings)
    assert any(f.check == "evidence_budget" and f.severity == "error" for f in findings)


def test_duplicate_registry_ids_are_rejected_across_sections(tmp_path):
    facts = evidence_records()
    facts["calculations"].append(deepcopy(facts["facts"][0]))
    findings = freeze_findings(tmp_path, facts=facts)
    assert any(f.check == "evidence_reference" and "Duplicate evidence ID: F001" in f.message for f in findings)


def test_legacy_briefs_need_analysis_plan_only_at_freeze(tmp_path):
    document = freeze_document()
    del document["analysis_plan"]
    briefs = write_yaml(tmp_path / "briefs.yaml", document)
    evidence = write_json(tmp_path / "evidence.json", evidence_records())
    assert run_qa(briefs, evidence) == []
    assert any(f.check == "analysis_plan" for f in run_qa(briefs, evidence, stage="freeze"))


def test_freeze_requires_facts_but_cover_only_does_not(tmp_path):
    briefs = write_yaml(tmp_path / "briefs.yaml", freeze_document())
    assert any(f.check == "evidence_reference" and "non-empty evidence.json" in f.message for f in run_qa(briefs, stage="freeze"))
    document = {"pages": [{"page": 1, "page_role": "cover", "action_title": "Synthetic cover"}]}
    assert run_qa(write_yaml(briefs, document), stage="freeze") == []


@pytest.mark.parametrize("field", ["claim", "must_be_true", "disproof_test", "counter_search_summary", "disposition", "decision_critical"])
def test_hypothesis_contract_fields_are_required(tmp_path, field):
    document = freeze_document()
    del document["analysis_plan"]["hypotheses"][0][field]
    assert any(f.check == "hypothesis" and field in f.message for f in freeze_findings(tmp_path, document))


@pytest.mark.parametrize("field,value,check", [
    ("issue_id", "missing-issue", "analysis_reference"),
    ("supporting_evidence_ids", ["F999"], "analysis_reference"),
    ("supporting_evidence_ids", [], "hypothesis"),
    ("counter_evidence_ids", ["F004", "F004"], "analysis_reference"),
    ("page_ids", [99], "analysis_reference"),
    ("page_ids", [2, 2], "analysis_reference"),
    ("page_ids", [True], "analysis_reference"),
    ("page_ids", [{}], "analysis_reference"),
    ("status", "approved", "hypothesis"),
    ("decision_critical", "false", "hypothesis"),
])
def test_invalid_hypothesis_references_and_states_fail(tmp_path, field, value, check):
    document = freeze_document()
    document["analysis_plan"]["hypotheses"][0][field] = value
    assert any(f.check == check and f.severity == "error" for f in freeze_findings(tmp_path, document))


def test_unresolved_critical_hypothesis_blocks_freeze(tmp_path):
    document = freeze_document()
    hypothesis = document["analysis_plan"]["hypotheses"][0]
    hypothesis["status"] = "unresolved"
    assert any(f.check == "hypothesis" and "Decision-critical" in f.message for f in freeze_findings(tmp_path, document))
    hypothesis["decision_critical"] = False
    assert any(f.check == "hypothesis" and "uncertainty_owner" in f.message for f in freeze_findings(tmp_path, document))
    hypothesis["uncertainty_owner"] = "Operating-model owner"
    hypothesis["disposition"] = "Remaining uncertainty affects sequencing detail, not the initial diagnostic decision"
    assert freeze_findings(tmp_path, document) == []


def test_refuted_hypothesis_retains_counter_evidence_and_disposition(tmp_path):
    document = freeze_document()
    hypothesis = document["analysis_plan"]["hypotheses"][0]
    hypothesis["status"] = "refuted"
    hypothesis["supporting_evidence_ids"] = []
    hypothesis["disposition"] = "Reject this option and retain the counter-case on the linked page"
    assert freeze_findings(tmp_path, document) == []
    hypothesis["counter_evidence_ids"] = []
    assert any(f.check == "hypothesis" and "counter-evidence" in f.message for f in freeze_findings(tmp_path, document))


def test_hypothesis_evidence_must_reach_its_linked_page_briefs(tmp_path):
    document = freeze_document()
    document["analysis_plan"]["hypotheses"][0]["counter_evidence_ids"] = ["F005"]
    facts = evidence_records()
    facts["facts"].append(dict(facts["facts"][0], id="F005"))
    findings = freeze_findings(tmp_path, document, facts)
    assert any(f.check == "analysis_reference" and "F005 is absent" in f.message for f in findings)


@pytest.mark.parametrize("parent_id", ["I1", "missing"])
def test_issue_cycles_and_unknown_parents_fail(tmp_path, parent_id):
    document = freeze_document()
    document["analysis_plan"]["issues"][0]["parent_id"] = parent_id
    assert any(f.check == "analysis_reference" for f in freeze_findings(tmp_path, document))


def test_multilevel_issue_cycle_is_rejected(tmp_path):
    document = freeze_document()
    issues = document["analysis_plan"]["issues"]
    issues[0]["parent_id"] = "I2"
    issues.append(dict(issues[0], id="I2", parent_id="I1"))
    assert any("cycle" in f.message for f in freeze_findings(tmp_path, document))


def test_uncovered_leaf_issue_and_core_page_are_reported(tmp_path):
    document = freeze_document()
    document["analysis_plan"]["issues"].append({
        "id": "I2", "parent_id": "I1", "question": "What is the implementation constraint?",
        "decomposition_basis": "Resources versus timing",
    })
    document["pages"].append(dict(deepcopy(document["pages"][0]), page=3))
    findings = freeze_findings(tmp_path, document)
    assert any(f.check == "analysis_coverage" and "I2" in f.message for f in findings)
    assert any(f.check == "analysis_coverage" and f.page == 3 for f in findings)


@pytest.mark.parametrize("field", ["issues", "hypotheses"])
def test_duplicate_analysis_ids_are_rejected(tmp_path, field):
    document = freeze_document()
    records = document["analysis_plan"][field]
    records.append(deepcopy(records[0]))
    assert any(f.check == "analysis_plan" and "Duplicate" in f.message for f in freeze_findings(tmp_path, document))


def test_duplicate_page_numbers_are_rejected(tmp_path):
    document = freeze_document()
    document["pages"].append(deepcopy(document["pages"][0]))
    assert any(f.check == "briefs" and "Duplicate page number" in f.message for f in freeze_findings(tmp_path, document))


def test_invalid_stage_is_an_explicit_error(tmp_path):
    with pytest.raises(ValueError, match="stage"):
        run_qa(tmp_path / "unused.yaml", stage="production")


def test_freeze_cli_reports_findings_and_exit_status(tmp_path, capsys):
    document = freeze_document()
    briefs = write_yaml(tmp_path / "briefs.yaml", document)
    facts = write_json(tmp_path / "evidence.json", evidence_records())
    args = [str(briefs), "--facts", str(facts), "--stage", "freeze", "--fail-on-warning", "--json"]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out) == []
    document["analysis_plan"]["hypotheses"][0]["status"] = "unresolved"
    write_yaml(briefs, document)
    assert main(args) == 1
    assert any(item["check"] == "hypothesis" for item in json.loads(capsys.readouterr().out))
