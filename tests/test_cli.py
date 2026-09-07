from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.create_template import main as template_main
from scripts.demo_generate_deck import build_demo_briefs, main as demo_main
from scripts.qa_briefs import run_qa as brief_qa


def test_create_template_cli_honors_output(tmp_path):
    output = tmp_path / "custom_template.pptx"
    assert template_main(["--output", str(output)]) == 0
    assert output.exists() and output.stat().st_size > 0


def test_demo_cli_honors_all_output_paths(tmp_path):
    output = tmp_path / "custom_demo.pptx"
    evidence = tmp_path / "custom_evidence.json"
    briefs = tmp_path / "custom_briefs.yaml"
    assert demo_main(
        [
            "--output", str(output),
            "--evidence-output", str(evidence),
            "--briefs-output", str(briefs),
        ]
    ) == 0
    assert output.exists() and output.stat().st_size > 0
    assert evidence.exists() and evidence.stat().st_size > 0
    assert briefs.exists() and briefs.stat().st_size > 0
    assert brief_qa(briefs, evidence, stage="freeze") == []


def test_qualitative_map_briefs_pass_freeze():
    assert brief_qa(
        ROOT / "examples" / "demo_regulatory_map.briefs.yaml",
        ROOT / "examples" / "demo_regulatory_map.evidence.json",
        stage="freeze",
    ) == []


def test_demo_does_not_render_before_freeze(tmp_path, monkeypatch):
    document = build_demo_briefs()
    document["analysis_plan"]["hypotheses"][0]["status"] = "unresolved"
    monkeypatch.setattr("scripts.demo_generate_deck.build_demo_briefs", lambda: document)
    monkeypatch.setattr("scripts.demo_generate_deck.Presentation", lambda: pytest.fail("Rendering started before freeze"))
    output = tmp_path / "blocked.pptx"
    with pytest.raises(ValueError, match="not ready to freeze"):
        demo_main(["--output", str(output)])
    assert not output.exists()


def test_map_demo_does_not_render_before_freeze(tmp_path, monkeypatch):
    from scripts import demo_generate_jurisdiction_map
    from scripts.qa_briefs import Finding

    monkeypatch.setattr(demo_generate_jurisdiction_map, "run_brief_qa", lambda *args, **kwargs: [
        Finding("error", 1, "hypothesis", "Unresolved decision-critical hypothesis"),
    ])
    monkeypatch.setattr(demo_generate_jurisdiction_map, "Presentation", lambda: pytest.fail("Rendering started before freeze"))
    output = tmp_path / "blocked_map.pptx"
    with pytest.raises(ValueError, match="not ready to freeze"):
        demo_generate_jurisdiction_map.generate(output)
    assert not output.exists()
