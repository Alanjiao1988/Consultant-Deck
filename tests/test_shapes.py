from pathlib import Path
from io import BytesIO
import json
import sys
import zipfile
import pytest
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Cm

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.consulting_layouts import SLIDE_W, SLIDE_H, add_action_title, add_footer, cover_page
from scripts import consulting_shapes as shapes
from scripts.consulting_shapes import add_textbox, waterfall, native_chart
from scripts.architecture_helpers import capability_map, layered_architecture
from scripts.demo_generate_deck import generate as generate_demo
from scripts.qa_pptx import run_qa


def blank_deck():
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    return prs, slide


def save_facts(path, facts):
    path.write_text(json.dumps({"facts": facts}, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_font_xml_contains_latin_and_ea(tmp_path):
    prs, slide = blank_deck()
    add_action_title(slide, "分三波迁移可在 18 个月内降低 TCO")
    add_textbox(slide, "中文 English 123", 1, 3, 10, 1)
    out = tmp_path / "font.pptx"
    prs.save(out)
    with zipfile.ZipFile(out) as zf:
        xml = "\n".join(zf.read(name).decode("utf-8", errors="ignore") for name in zf.namelist() if name.startswith("ppt/slides/slide"))
    assert 'typeface="Arial"' in xml
    assert 'typeface="Microsoft YaHei"' in xml


def test_waterfall_math_validation():
    _, slide = blank_deck()
    waterfall(slide, [("Base", 100, "start"), ("Saving", -20, "delta"), ("Target", 80, "end")], 1, 3, 10, 6)


@pytest.mark.parametrize("fill_pct", [0, 25, 50, 75, 100])
def test_harvey_ball_preserves_fraction_in_native_pie_geometry(fill_pct):
    prs, slide = blank_deck()
    ring = shapes.harvey_ball(slide, 2, 3, fill_pct, diameter=0.8)
    assert ring.auto_shape_type == MSO_SHAPE.OVAL
    assert (ring.left, ring.top, ring.width, ring.height) == (Cm(2), Cm(3), Cm(0.8), Cm(0.8))

    # Check the saved DrawingML, not just the shape count or its colour.
    stream = BytesIO()
    prs.save(stream)
    stream.seek(0)
    saved_slide = Presentation(stream).slides[0]
    pies = [shape for shape in saved_slide.shapes if shape.auto_shape_type == MSO_SHAPE.PIE]
    assert all(shape.shape_type == ring.shape_type for shape in saved_slide.shapes)
    if fill_pct in (0, 100):
        assert not pies
        assert str(ring.fill.fore_color.rgb) == ("FFFFFF" if fill_pct == 0 else shapes.PRIMARY)
        return

    assert len(pies) == 1
    pie = pies[0]
    assert (pie.left, pie.top, pie.width, pie.height) == (ring.left, ring.top, ring.width, ring.height)
    guides = {
        node.get("name"): int(node.get("fmla").split()[1])
        for node in pie._element.xpath("./p:spPr/a:prstGeom/a:avLst/a:gd")
    }
    assert guides["adj1"] == 270 * 60000  # Start at twelve o'clock.
    assert (guides["adj2"] - guides["adj1"]) % (360 * 60000) == fill_pct * 360 * 60000 // 100
    assert str(pie.fill.fore_color.rgb) == shapes.PRIMARY


@pytest.mark.parametrize("fill_pct", [-1, 101, float("nan"), float("inf"), True, "25"])
def test_harvey_ball_rejects_invalid_fraction_before_mutation(fill_pct):
    _, slide = blank_deck()
    add_textbox(slide, "Existing content", 1, 1, 5, 1)
    before = slide._element.xml
    with pytest.raises(ValueError, match="fill_pct"):
        shapes.harvey_ball(slide, 2, 3, fill_pct)
    assert slide._element.xml == before


@pytest.mark.parametrize(
    "start,delta,end",
    [(100, -20, 80), (-100, 20, -80), (-10, 30, 20), (10, -30, -20), (0, 0, 0), (0, -10, -10)],
)
def test_waterfall_signed_endpoints_and_labels_stay_in_complete_region(start, delta, end):
    _, slide = blank_deck()
    result = waterfall(
        slide, [("Base", start, "start"), ("Change", delta, "delta"), ("Target", end, "end")],
        2, 3, 12, 6, unit="m",
    )
    assert result is None
    for shape in slide.shapes:
        assert shape.left >= Cm(2) - 1
        assert shape.top >= Cm(3) - 1
        assert shape.left + shape.width <= Cm(14) + 1
        assert shape.top + shape.height <= Cm(9) + 1
        if shape.has_text_frame and shape.text:
            assert shape.text_frame.auto_size == MSO_AUTO_SIZE.NONE

    bars = [shape for shape in slide.shapes if shape.shape_type == 1]
    assert len(bars) == 3
    endpoints = [(0, start), (start, end), (0, end)]
    reference = next((i for i, (a, b) in enumerate(endpoints) if a != b), None)
    if reference is None:
        assert all(bar.height == 0 for bar in bars)
        assert len({bar.top for bar in bars}) == 1
    else:
        a, b = endpoints[reference]
        scale = bars[reference].height / abs(b - a)
        zero_y = bars[reference].top + max(a, b) * scale
        for bar, (a, b) in zip(bars, endpoints):
            assert bar.top == pytest.approx(zero_y - max(a, b) * scale, abs=2)
            assert bar.height == pytest.approx(abs(b - a) * scale, abs=2)
    texts = [shape.text for shape in slide.shapes if shape.has_text_frame]
    for expected in ("Base", "Change", "Target", f"{start:g}m", f"{delta:+g}m", f"{end:g}m"):
        assert expected in texts


def test_waterfall_reconciliation_error_still_precedes_mutation():
    _, slide = blank_deck()
    before = slide._element.xml
    with pytest.raises(ValueError, match="waterfall does not reconcile"):
        waterfall(slide, [("Base", 100, "start"), ("Saving", -20, "delta"), ("Target", 70, "end")],
                  1, 3, 12, 6)
    assert slide._element.xml == before


def test_waterfall_insufficient_label_budget_fails_before_mutation():
    _, slide = blank_deck()
    before = slide._element.xml
    with pytest.raises(ValueError, match="waterfall.*height"):
        waterfall(slide, [("Full source-qualified category " * 8, 100, "start")], 1, 3, 3, 1)
    assert slide._element.xml == before


@pytest.mark.parametrize("overload", ["rows", "late_note", "width"])
def test_capability_map_capacity_failure_leaves_no_partial_shapes(overload):
    _, slide = blank_deck()
    add_textbox(slide, "Existing evidence", 1, 1, 10, 1)
    domains = [("Domain A", [("Cap A", 2, "Synthetic note")]),
               ("Domain B", [("Cap B", 4, "Synthetic note")])]
    width, height = 12, 5
    if overload == "rows":
        domains[1][1].extend((f"Cap {i}", 3, "Synthetic note") for i in range(7))
    elif overload == "late_note":
        domains[1][1].append(("Full evidence", 3, "必须完整保留的来源和说明 " * 100))
    else:
        width = 0.2
    before = slide._element.xml
    with pytest.raises(ValueError, match="capability_map"):
        capability_map(slide, domains, 2, 3, width, height)
    assert slide._element.xml == before


def test_capability_map_normal_capacity_keeps_every_label_and_note():
    _, slide = blank_deck()
    caps = [(f"Capability {i}", i % 6, f"Synthetic KPI {i}: {i + 10}%") for i in range(8)]
    domains = [("Domain A", caps), ("Domain B", [("One more", 4, "Synthetic note")])]
    result = capability_map(slide, domains, 2, 3, 20, 12)
    assert result is None
    texts = [shape.text for shape in slide.shapes if shape.has_text_frame and shape.text]
    expected = ["Domain A", "Domain B", "One more", "Synthetic note"]
    for cap, _, note in caps:
        expected.extend([cap, note])
    assert sorted(texts) == sorted(expected)
    cards = [shape for shape in slide.shapes if shape.shape_type == 1]
    for shape in slide.shapes:
        assert shape.left >= Cm(2) - 1
        assert shape.top >= Cm(3) - 1
        assert shape.left + shape.width <= Cm(22) + 1
        assert shape.top + shape.height <= Cm(15) + 1
        if shape.has_text_frame and shape.text:
            assert shape.text_frame.auto_size == MSO_AUTO_SIZE.NONE
            if shape.text not in ("Domain A", "Domain B"):
                assert any(
                    card.left - 1 <= shape.left
                    and card.top - 1 <= shape.top
                    and shape.left + shape.width <= card.left + card.width + 1
                    and shape.top + shape.height <= card.top + card.height + 1
                    for card in cards
                )
        if shape.has_text_frame:
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    assert run.font.size.pt == 9
                    assert run._r.xpath("./a:rPr/a:latin/@typeface") == ["Arial"]
                    assert run._r.xpath("./a:rPr/a:ea/@typeface") == ["Microsoft YaHei"]


def test_capability_map_preserves_paragraph_notes_at_body_minimum():
    _, slide = blank_deck()
    note = "This synthetic assumption remains visible.\n\nIts constraint and source detail remain visible too."
    capability_map(slide, [("Domain", [("Capability", 3, note)])], 2, 3, 16, 6)
    box = next(shape for shape in slide.shapes if shape.has_text_frame and shape.text == note)
    assert box.text_frame.paragraphs[0].runs[0].font.size.pt == 10.5


def test_layered_architecture_row_titles_and_node_text_share_a_middle_anchor():
    _, slide = blank_deck()
    layers = [("Experience", ["Channel A", "用户应用"]), ("模型层", ["LLM", "Embedding", "评估"])]
    result = layered_architecture(slide, layers, 2, 3, 25, 6)
    assert result is None
    texts = {shape.text: shape for shape in slide.shapes if shape.has_text_frame and shape.text}
    assert set(texts) == {text for layer, components in layers for text in [layer, *components]}
    for layer, components in layers:
        title = texts[layer]
        assert title.text_frame.paragraphs[0].alignment == PP_ALIGN.LEFT
        for component in components:
            node = texts[component]
            assert node.text_frame.paragraphs[0].alignment == PP_ALIGN.CENTER
            assert title.top + title.height / 2 == pytest.approx(node.top + node.height / 2, abs=2)
            # Matching outer boxes alone did not fix the legacy TOP anchor.
            for shape in (title, node):
                assert shape.text_frame.vertical_anchor == MSO_ANCHOR.MIDDLE
                assert shape.text_frame.auto_size == MSO_AUTO_SIZE.NONE
                paragraph = shape.text_frame.paragraphs[0]
                assert paragraph.line_spacing == title.text_frame.paragraphs[0].line_spacing
                for run in paragraph.runs:
                    assert run.font.size.pt == 9
                    assert run._r.xpath("./a:rPr/a:latin/@typeface") == ["Arial"]
                    assert run._r.xpath("./a:rPr/a:ea/@typeface") == ["Microsoft YaHei"]


@pytest.mark.parametrize("width,component", [(5, "Component"), (20, "Full unabridged evidence " * 50)])
def test_layered_architecture_rejects_unfittable_text_before_mutation(width, component):
    _, slide = blank_deck()
    add_textbox(slide, "Existing evidence", 1, 1, 10, 1)
    before = slide._element.xml
    with pytest.raises(ValueError, match="layered_architecture"):
        layered_architecture(slide, [("Layer A", ["Fits"]), ("Layer B", [component])], 2, 3, width, 4)
    assert slide._element.xml == before


def test_native_chart_validates_series_length():
    _, slide = blank_deck()
    try:
        native_chart(slide, "bar", ["A", "B"], [("x", [1])], 1, 3, 10, 5)
    except ValueError:
        return
    raise AssertionError("Expected ValueError")


def test_theme_json_matches_shape_constants():
    theme = json.loads((ROOT / "assets" / "theme.json").read_text(encoding="utf-8"))
    assert theme["fonts"]["latin"] == shapes.FONT_LATIN
    assert theme["fonts"]["east_asian"] == shapes.FONT_EA
    assert theme["colors"]["primary"].lstrip("#") == shapes.PRIMARY
    assert theme["colors"]["accent"].lstrip("#") == shapes.ACCENT
    assert theme["colors"]["text"].lstrip("#") == shapes.GRAY_TEXT
    assert theme["colors"]["secondary_text"].lstrip("#") == shapes.GRAY_2
    assert theme["colors"]["light_text"].lstrip("#") == shapes.GRAY_3
    assert theme["colors"]["line"].lstrip("#") == shapes.GRAY_LINE
    assert theme["colors"]["fill"].lstrip("#") == shapes.GRAY_FILL


def test_demo_deck_has_no_qa_false_positive_findings_with_facts(tmp_path):
    out = tmp_path / "demo_ai_transformation.pptx"
    facts = tmp_path / "demo_ai_transformation.evidence.json"
    generate_demo(out, facts)
    findings = run_qa(out, facts)
    assert findings == []


def test_mixed_cover_terminology_is_checked(tmp_path):
    prs, slide = blank_deck()
    cover_page(slide, "某银行数字化转型 strategy", "Mixed-language cover", "Client", "2026-07-05")
    out = tmp_path / "mixed_cover.pptx"
    prs.save(out)
    findings = run_qa(out)
    assert any(f.check == "terminology" and f.slide == 1 for f in findings)


def test_pure_english_cover_has_no_terminology_warning(tmp_path):
    prs, slide = blank_deck()
    cover_page(slide, "Digital transformation strategy", "English cover", "Client", "2026-07-05")
    out = tmp_path / "english_cover.pptx"
    prs.save(out)
    findings = run_qa(out)
    assert not any(f.check == "terminology" for f in findings)


def test_registered_fact_passes_consistency_check(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover_page(cover, "Fact test deck", "English cover", "Client", "2026-07-05")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "Savings can reach 30% after process automation")
    add_textbox(slide, "Savings reach 30% in the base case.", 1.2, 3.2, 12, 1)
    add_footer(slide, 2, "Fact table")
    out = tmp_path / "registered_fact.pptx"
    prs.save(out)
    facts = save_facts(tmp_path / "evidence.json", [{"id": "F001", "claim": "Savings", "value": 30, "unit": "%", "definition": "Base case", "source_type": "assumption", "source": "Test", "retrieved": "2026-07-05", "counter_evidence": "n/a", "used_on_pages": [2]}])
    findings = run_qa(out, facts)
    assert not any(f.check == "fact_consistency" for f in findings)


def test_unregistered_number_warns(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover_page(cover, "Fact test deck", "English cover", "Client", "2026-07-05")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "Savings can reach 30% after process automation")
    add_textbox(slide, "Savings reach 30% in the base case.", 1.2, 3.2, 12, 1)
    add_footer(slide, 2, "Fact table")
    out = tmp_path / "unregistered_fact.pptx"
    prs.save(out)
    facts = save_facts(tmp_path / "evidence.json", [{"id": "F999", "claim": "Other", "value": 99, "unit": "%", "definition": "Other", "source_type": "assumption", "source": "Test", "retrieved": "2026-07-05", "counter_evidence": "n/a", "used_on_pages": []}])
    findings = run_qa(out, facts)
    assert any(f.severity == "warning" and f.check == "fact_consistency" and "Unregistered number" in f.message for f in findings)


def test_fact_value_mismatch_errors(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover_page(cover, "Fact test deck", "English cover", "Client", "2026-07-05")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "Savings can reach 25% after process automation")
    add_textbox(slide, "Savings reach 25% in the base case.", 1.2, 3.2, 12, 1)
    add_footer(slide, 2, "Fact table")
    out = tmp_path / "mismatch_fact.pptx"
    prs.save(out)
    facts = save_facts(tmp_path / "evidence.json", [{"id": "F001", "claim": "Savings", "value": 30, "unit": "%", "definition": "Base case", "source_type": "assumption", "source": "Test", "retrieved": "2026-07-05", "counter_evidence": "n/a", "used_on_pages": [2]}])
    findings = run_qa(out, facts)
    assert any(f.severity == "error" and f.check == "fact_consistency" and "F001" in f.message for f in findings)
