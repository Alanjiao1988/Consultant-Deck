"""Validate consulting deck page briefs before PowerPoint production.

This QA complements ``qa_pptx.py``. It checks whether the analytical plan is
complete enough to produce a research-heavy deck, rather than trying to infer
content quality from a rendered PPTX.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

EXEMPT_ROLES = {"cover", "section_divider", "divider", "navigation", "agenda"}
CONCEPT_ROLES = {"conceptual_framework", "concept", "framework"}
REQUIRED_FIELDS = {
    "action_title": "Missing action title",
    "required_data_points": "Missing required data points",
    "quantification": "Missing core quantification",
    "comparison_basis": "Missing comparison basis",
    "benchmark": "Missing benchmark object or threshold",
    "analysis_method": "Missing analysis method",
    "primary_exhibit": "Missing primary exhibit",
    "insight_annotations": "Missing insight annotations",
    "decision_implication": "Missing decision implication",
}


@dataclass
class Finding:
    severity: str
    page: int | str | None
    check: str
    message: str


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return bool(value)
    return True


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]


def _load_yaml(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {}, data
    if not isinstance(data, dict):
        raise ValueError("briefs YAML must be a list or a mapping with a 'pages' list")
    pages = data.get("pages")
    if not isinstance(pages, list):
        raise ValueError("briefs YAML mapping must contain a 'pages' list")
    return data, pages


def _load_evidence(path: Path | None) -> tuple[dict[str, dict[str, Any]], set[str], list[Finding]]:
    if path is None:
        return {}, set(), []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("evidence JSON must be a mapping")
    records: dict[str, dict[str, Any]] = {}
    sources: set[str] = set()
    findings: list[Finding] = []
    for section in ("facts", "calculations"):
        items = data.get(section, [])
        if not isinstance(items, list):
            raise ValueError(f"evidence '{section}' must be a list")
        for item in items:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id", "")).strip()
            if not item_id:
                continue
            if item_id in records:
                findings.append(Finding("error", None, "evidence_reference", f"Duplicate evidence ID: {item_id}"))
                continue
            records[item_id] = item
            source = str(item.get("source", "")).strip()
            if source:
                sources.add(source)
    return records, sources, findings


def _page_number(page: dict[str, Any], index: int) -> int | str:
    return page.get("page", page.get("page_num", index + 1))


def _page_role(page: dict[str, Any]) -> str:
    return str(page.get("page_role", page.get("role", "core_argument"))).strip().lower()


def _density(page: dict[str, Any], deck_meta: dict[str, Any]) -> str:
    value = page.get("content_density_target", deck_meta.get("content_density_target", "research-heavy"))
    return str(value).strip().lower().replace("_", "-")


def _is_exempt(page: dict[str, Any]) -> bool:
    role = _page_role(page)
    if role in EXEMPT_ROLES:
        return True
    if role in CONCEPT_ROLES and bool(page.get("explicitly_requested")):
        return True
    return False


def _has_numeric_title(title: str) -> bool:
    return re.search(r"\d", title or "") is not None


def _has_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _reference_ids(value: Any, findings: list[Finding], page: int | str | None,
                   check: str, field: str) -> list[str]:
    result: list[str] = []
    for item in _as_list(value):
        if not _has_text(item):
            findings.append(Finding("error", page, check, f"{field} must contain non-empty string IDs"))
            continue
        item_id = item.strip()
        if item_id in result:
            findings.append(Finding("error", page, check, f"Duplicate ID in {field}: {item_id}"))
        else:
            result.append(item_id)
    return result


def _has_numeric_anchor(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return bool(value) and all(_has_numeric_anchor(item) for item in value)
    if isinstance(value, dict):
        return bool(value) and all(_has_numeric_anchor(item) for item in value.values())
    if isinstance(value, str):
        tokens = re.findall(r"[-+]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?", value)
        return bool(tokens) and all(math.isfinite(float(token.replace(",", ""))) for token in tokens)
    return False


def _freeze_title_qa(page: dict[str, Any], page_num: int | str) -> list[Finding]:
    title = str(page.get("action_title", ""))
    task = page.get("title_quantification")
    if task is None and _has_numeric_title(title):
        return []
    if not isinstance(task, dict):
        return [Finding("error", page_num, "title_quantification", "Freeze requires a completed title-quantification mapping")]
    status = task.get("status")
    if status == "resolved":
        if not (_has_numeric_title(title) and _has_text(task.get("metric"))
                and _has_numeric_anchor(task.get("value")) and _has_text(task.get("unit"))):
            return [Finding("error", page_num, "title_quantification", "A resolved title task needs a numeric title, metric, finite value and unit")]
    elif status == "justified_non_numeric":
        if not _has_text(task.get("rationale")):
            return [Finding("error", page_num, "title_quantification", "A non-numeric title needs a substantive rationale")]
        if task.get("basis") != "qualitative_decision":
            attempts = task.get("attempts")
            if (not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 3
                    or not _has_text(task.get("search_log"))):
                return [Finding("error", page_num, "title_quantification", "Search-based title justification needs at least three attempts and a search_log; a genuinely qualitative decision must explicitly set basis=qualitative_decision")]
    else:
        return [Finding("error", page_num, "title_quantification", f"Title research is not complete at freeze: {status!r}")]
    return []


def _freeze_benchmark_qa(page: dict[str, Any], page_num: int | str,
                         evidence: dict[str, dict[str, Any]]) -> list[Finding]:
    benchmark = page.get("benchmark")
    if not isinstance(benchmark, dict):
        return [Finding("error", page_num, "benchmark", "Freeze requires a structured, concrete benchmark")]
    findings: list[Finding] = []
    entities = _as_list(benchmark.get("entities"))
    comparator = _has_text(benchmark.get("entity")) or (bool(entities) and all(_has_text(item) for item in entities))
    named_threshold = _has_text(benchmark.get("type")) and _has_numeric_anchor(benchmark.get("threshold"))
    if not comparator and not named_threshold:
        findings.append(Finding("error", page_num, "benchmark", "Benchmark needs a named entity/entities or a named type with an explicit numeric threshold"))
    if not any(_has_numeric_anchor(benchmark.get(key)) for key in ("value", "values", "range", "threshold")):
        findings.append(Finding("error", page_num, "benchmark", "Benchmark needs a finite numeric value, range or threshold, not only a comparison label"))
    ids = _reference_ids(benchmark.get("evidence_ids"), findings, page_num, "benchmark", "benchmark.evidence_ids")
    if not _has_text(benchmark.get("source")) and not ids:
        findings.append(Finding("error", page_num, "benchmark", "Benchmark needs a source or registered evidence_ids"))
    for item_id in ids:
        if item_id not in evidence:
            findings.append(Finding("error", page_num, "evidence_reference", f"Unknown benchmark evidence ID: {item_id}"))
    return findings


def _analysis_plan_qa(deck_meta: dict[str, Any], pages: list[dict[str, Any]],
                      evidence: dict[str, dict[str, Any]], evidence_supplied: bool,
                      stage: str) -> list[Finding]:
    page_map = {
        _page_number(page, index): page for index, page in enumerate(pages)
        if isinstance(page, dict) and isinstance(_page_number(page, index), int)
        and not isinstance(_page_number(page, index), bool) and _page_number(page, index) > 0
    }
    core_pages = {number for number, page in page_map.items() if not _is_exempt(page) and _page_role(page) != "appendix"}
    plan = deck_meta.get("analysis_plan")
    if plan is None:
        if stage == "freeze" and core_pages:
            return [Finding("error", None, "analysis_plan", "Freeze requires an analysis_plan linking the decision, issues, hypotheses, evidence and core pages")]
        return []
    if not isinstance(plan, dict):
        return [Finding("error", None, "analysis_plan", "analysis_plan must be a mapping")]
    findings: list[Finding] = []
    completeness = "error" if stage == "freeze" else "warning"
    if not _has_text(plan.get("decision_question")):
        findings.append(Finding(completeness, None, "analysis_plan", "Missing decision_question"))

    def index_records(field: str) -> dict[str, dict[str, Any]]:
        items = plan.get(field)
        if not isinstance(items, list) or not items:
            findings.append(Finding(completeness, None, "analysis_plan", f"{field} must be a non-empty list"))
            return {}
        indexed: dict[str, dict[str, Any]] = {}
        for item in items:
            if not isinstance(item, dict) or not _has_text(item.get("id")):
                findings.append(Finding("error", None, "analysis_plan", f"Each {field} record needs a non-empty string id"))
                continue
            item_id = item["id"].strip()
            if item_id in indexed:
                findings.append(Finding("error", None, "analysis_plan", f"Duplicate {field} ID: {item_id}"))
                continue
            indexed[item_id] = item
        return indexed

    issues = index_records("issues")
    hypotheses = index_records("hypotheses")
    parents: dict[str, str] = {}
    for issue_id, issue in issues.items():
        for field in ("question", "decomposition_basis"):
            if not _has_text(issue.get(field)):
                findings.append(Finding(completeness, None, "analysis_plan", f"Issue {issue_id} needs {field}"))
        parent = issue.get("parent_id")
        if parent is not None:
            if not _has_text(parent) or parent.strip() not in issues:
                findings.append(Finding("error", None, "analysis_reference", f"Issue {issue_id} has an unknown parent_id: {parent!r}"))
            else:
                parents[issue_id] = parent.strip()

    checked: set[str] = set()
    for issue_id in issues:
        visiting: set[str] = set()
        current: str | None = issue_id
        while current is not None and current not in checked:
            if current in visiting:
                findings.append(Finding("error", None, "analysis_reference", f"Issue hierarchy contains a cycle involving {current}"))
                break
            visiting.add(current)
            current = parents.get(current)
        checked.update(visiting)

    covered_issues: set[str] = set()
    covered_pages: set[int] = set()
    for hypothesis_id, hypothesis in hypotheses.items():
        for field in ("claim", "must_be_true", "disproof_test", "counter_search_summary", "disposition"):
            if not _has_text(hypothesis.get(field)):
                findings.append(Finding(completeness, None, "hypothesis", f"Hypothesis {hypothesis_id} needs {field}"))
        issue_id = hypothesis.get("issue_id")
        if not _has_text(issue_id) or issue_id.strip() not in issues:
            findings.append(Finding("error", None, "analysis_reference", f"Hypothesis {hypothesis_id} has an unknown issue_id: {issue_id!r}"))
        else:
            covered_issues.add(issue_id.strip())

        status = hypothesis.get("status")
        critical = hypothesis.get("decision_critical")
        if not isinstance(critical, bool):
            findings.append(Finding(completeness, None, "hypothesis", f"Hypothesis {hypothesis_id} needs an explicit decision_critical boolean"))
        if status not in ("supported", "refuted", "unresolved"):
            findings.append(Finding("error", None, "hypothesis", f"Hypothesis {hypothesis_id} has an invalid status: {status!r}"))
        elif status == "unresolved":
            if critical is not False:
                findings.append(Finding(completeness, None, "hypothesis", f"Decision-critical hypothesis {hypothesis_id} remains unresolved"))
            elif not _has_text(hypothesis.get("uncertainty_owner")):
                findings.append(Finding(completeness, None, "hypothesis", f"Unresolved noncritical hypothesis {hypothesis_id} needs an uncertainty_owner and a bounded disposition"))

        support = _reference_ids(hypothesis.get("supporting_evidence_ids"), findings, None, "analysis_reference", f"{hypothesis_id}.supporting_evidence_ids")
        counter = _reference_ids(hypothesis.get("counter_evidence_ids"), findings, None, "analysis_reference", f"{hypothesis_id}.counter_evidence_ids")
        if status == "supported" and not support:
            findings.append(Finding(completeness, None, "hypothesis", f"Supported hypothesis {hypothesis_id} needs supporting evidence"))
        if status == "refuted" and not counter:
            findings.append(Finding(completeness, None, "hypothesis", f"Refuted hypothesis {hypothesis_id} needs counter-evidence"))
        for item_id in set(support + counter):
            if evidence_supplied and item_id not in evidence:
                findings.append(Finding("error", None, "analysis_reference", f"Hypothesis {hypothesis_id} references unknown evidence: {item_id}"))

        linked_pages = hypothesis.get("page_ids")
        if not isinstance(linked_pages, list) or not linked_pages:
            findings.append(Finding(completeness, None, "analysis_reference", f"Hypothesis {hypothesis_id} needs page_ids"))
            linked_pages = []
        seen_pages: set[int] = set()
        visible_ids: set[str] = set()
        for number in linked_pages:
            if not isinstance(number, int) or isinstance(number, bool) or number not in page_map:
                findings.append(Finding("error", None, "analysis_reference", f"Hypothesis {hypothesis_id} references an unknown page: {number!r}"))
                continue
            if number in seen_pages:
                findings.append(Finding("error", number, "analysis_reference", f"Duplicate page in hypothesis {hypothesis_id}: {number}"))
                continue
            seen_pages.add(number)
            covered_pages.add(number)
            visible_ids.update(item.strip() for item in _as_list(page_map[number].get("evidence_ids")) if _has_text(item))
        if stage == "freeze":
            for item_id in sorted(set(support + counter) - visible_ids):
                findings.append(Finding("error", None, "analysis_reference", f"Hypothesis {hypothesis_id} evidence {item_id} is absent from its linked page briefs"))

    for issue_id in sorted(set(issues) - set(parents.values()) - covered_issues):
        findings.append(Finding(completeness, None, "analysis_coverage", f"Leaf issue {issue_id} has no hypothesis"))
    for number in sorted(core_pages - covered_pages):
        findings.append(Finding(completeness, number, "analysis_coverage", "Core page is not linked to an analysis hypothesis"))
    return findings


def run_qa(briefs_path: Path, evidence_path: Path | None = None, *, stage: str = "research") -> list[Finding]:
    if stage not in ("research", "freeze"):
        raise ValueError("stage must be 'research' or 'freeze'")
    deck_meta, pages = _load_yaml(briefs_path)
    evidence, sources, findings = _load_evidence(evidence_path)
    evidence_count = len(evidence)
    core_pages: list[dict[str, Any]] = []
    appendix_pages = 0
    conceptual_pages = 0
    eligible_pages = 0
    seen_pages: set[str] = set()

    if not pages:
        return [Finding("error", None, "briefs", "No pages found in briefs YAML")]

    for index, page in enumerate(pages):
        if not isinstance(page, dict):
            findings.append(Finding("error", index + 1, "briefs", "Page brief must be a mapping"))
            continue

        page_num = _page_number(page, index)
        if str(page_num) in seen_pages:
            findings.append(Finding("error", page_num, "briefs", f"Duplicate page number: {page_num}"))
        seen_pages.add(str(page_num))
        if stage == "freeze" and (not isinstance(page_num, int) or isinstance(page_num, bool) or page_num < 1):
            findings.append(Finding("error", str(page_num), "briefs", "Freeze requires positive integer page numbers"))
        role = _page_role(page)
        if role == "appendix":
            appendix_pages += 1
        elif role not in EXEMPT_ROLES:
            core_pages.append(page)
        if role not in EXEMPT_ROLES:
            eligible_pages += 1
        if role in CONCEPT_ROLES and bool(page.get("explicitly_requested")):
            conceptual_pages += 1

        if _is_exempt(page):
            continue

        for field, message in REQUIRED_FIELDS.items():
            if not _nonempty(page.get(field)):
                findings.append(Finding("error", page_num, field, message))

        title = str(page.get("action_title", ""))
        if stage == "freeze":
            findings.extend(_freeze_title_qa(page, page_num))
        elif not _has_numeric_title(title):
            title_quantification = page.get("title_quantification")
            if not _nonempty(title_quantification):
                findings.append(Finding(
                    "error", page_num, "title_quantification",
                    "A non-numeric action title requires a quantification research task or a justified non-numeric rationale",
                ))

        data_points = _as_list(page.get("required_data_points"))
        insights = _as_list(page.get("insight_annotations"))
        evidence_ids = _reference_ids(page.get("evidence_ids"), findings, page_num, "evidence_reference", "evidence_ids")
        density = _density(page, deck_meta)

        if len(data_points) < 1:
            findings.append(Finding("error", page_num, "content_depth", "At least one required data point is needed"))
        elif density == "research-heavy" and len(data_points) < 3:
            findings.append(Finding("warning", page_num, "content_depth", "Research-heavy pages should normally define at least three required data points"))

        if len(insights) < 2:
            findings.append(Finding("error", page_num, "content_depth", "At least two insight annotations are required"))

        if len(evidence_ids) < 2:
            findings.append(Finding("error", page_num, "evidence_budget", "Core analytical pages require at least two evidence IDs"))
        elif density == "research-heavy" and len(evidence_ids) < 4:
            findings.append(Finding("warning", page_num, "evidence_budget", "Research-heavy pages should normally use four to eight evidence items"))

        quantification = page.get("quantification")
        if isinstance(quantification, dict):
            if not any(_nonempty(quantification.get(key)) for key in ("baseline", "target", "gap", "range", "metric", "values")):
                findings.append(Finding(
                    "error", page_num, "quantification",
                    "Quantification must specify a baseline, target, gap, range, metric or values",
                ))

        benchmark = page.get("benchmark")
        if stage == "freeze":
            findings.extend(_freeze_benchmark_qa(page, page_num, evidence))
        elif isinstance(benchmark, dict):
            if not any(_nonempty(benchmark.get(key)) for key in ("entity", "entities", "value", "values", "threshold", "source", "type")):
                findings.append(Finding(
                    "error", page_num, "benchmark",
                    "Benchmark must identify an entity, value, threshold, type or source",
                ))

        for evidence_id in evidence_ids:
            if evidence_path is not None and evidence_id not in evidence:
                findings.append(Finding("error", page_num, "evidence_reference", f"Unknown evidence ID: {evidence_id}"))
                continue
            item = evidence.get(evidence_id)
            if item:
                used_pages = {str(value) for value in _as_list(item.get("used_on_pages"))}
                if used_pages and str(page_num) not in used_pages:
                    findings.append(Finding("warning", page_num, "evidence_reference", f"Evidence {evidence_id} does not list this page in used_on_pages"))

        gaps = [str(item).strip() for item in _as_list(page.get("unresolved_gaps")) if str(item).strip()]
        if gaps:
            findings.append(Finding("error", page_num, "unresolved_gaps", f"Unresolved evidence gaps remain: {', '.join(gaps)}"))

        caveat = page.get("caveat")
        if not _nonempty(caveat):
            findings.append(Finding("warning", page_num, "caveat", "No caveat or boundary condition is recorded"))

        if density == "research-heavy" and not _nonempty(page.get("appendix_link")):
            findings.append(Finding("warning", page_num, "appendix_link", "Research-heavy core pages should link to backup where detail or methodology is material"))

    if stage == "freeze" and any(isinstance(page, dict) and not _is_exempt(page) for page in pages):
        if evidence_path is None or not evidence:
            findings.append(Finding("error", None, "evidence_reference", "Freeze requires a non-empty evidence.json for analytical pages"))
    findings.extend(_analysis_plan_qa(deck_meta, pages, evidence, evidence_path is not None, stage))

    mode = str(deck_meta.get("content_density_target", "research-heavy")).strip().lower().replace("_", "-")
    core_count = len(core_pages)
    if mode == "research-heavy" and core_count:
        if evidence_path is None:
            findings.append(Finding("warning", None, "deck_density", "No evidence.json supplied for deck-level density checks"))
        else:
            evidence_floor = max(2 * core_count, 12 if core_count >= 6 else 0)
            if evidence_count < evidence_floor:
                findings.append(Finding("warning", None, "deck_density", f"Only {evidence_count} facts/calculations for {core_count} core pages; expected at least about {evidence_floor}"))
            source_floor = max(4, math.ceil(core_count * 0.6))
            if len(sources) < source_floor:
                findings.append(Finding("warning", None, "deck_density", f"Only {len(sources)} distinct sources for {core_count} core pages; expected at least about {source_floor}"))

        appendix_floor = max(1, math.ceil(core_count * 0.25)) if core_count >= 4 else 0
        if appendix_pages < appendix_floor:
            findings.append(Finding("warning", None, "appendix_depth", f"Only {appendix_pages} appendix pages for {core_count} core pages; expected at least about {appendix_floor}"))

    # Framework share is meaningful only for a multi-page deck. A one-page or
    # very small explicitly requested framework artifact should not be rejected.
    if eligible_pages >= 4:
        max_framework_share = deck_meta.get("max_framework_share", 0.25)
        try:
            max_framework_share = float(max_framework_share)
        except (TypeError, ValueError):
            max_framework_share = 0.25
        share = conceptual_pages / eligible_pages
        if share > max_framework_share:
            findings.append(Finding(
                "error", None, "framework_share",
                f"Conceptual framework pages are {share:.0%} of eligible pages; maximum is {max_framework_share:.0%}",
            ))

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate consulting deck page briefs and content budgets")
    parser.add_argument("briefs", type=Path, help="Path to briefs.yaml")
    parser.add_argument("--facts", type=Path, default=None, help="Optional evidence.json for evidence-reference and deck-density checks")
    parser.add_argument("--stage", choices=("research", "freeze"), default="research",
                        help="Research permits draft title tasks; freeze enforces completion and analysis traceability")
    parser.add_argument("--json", action="store_true", help="Print findings as JSON")
    parser.add_argument("--fail-on-warning", action="store_true", help="Return a non-zero exit code for warnings as well as errors")
    args = parser.parse_args(argv)

    findings = run_qa(args.briefs, args.facts, stage=args.stage)
    if args.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    else:
        for item in findings:
            where = f"page {item.page}" if item.page is not None else "deck"
            print(f"[{item.severity}] {where} {item.check}: {item.message}")

    if any(item.severity == "error" for item in findings):
        return 1
    if args.fail_on_warning and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
