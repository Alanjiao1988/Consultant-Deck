from pathlib import Path
import sys
import zipfile

import pytest
from pptx import Presentation
from pptx.util import Cm

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.component_meta import parse_shape_tag
from scripts.consulting_layouts import SLIDE_H, SLIDE_W
from scripts.consulting_shapes import add_textbox
from scripts.layout_engine import Grid, LayoutEngine, repeated_core_layout_runs
from scripts.page_canvas import PageCanvas
from scripts.qa_pptx import run_chart_axis_id_scan, run_visual_token_scan
from scripts.theme import DEFAULT_THEME, ThemeError, apply_visual_profile, validate_theme_data


def blank_deck():
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    return prs, prs.slides.add_slide(prs.slide_layouts[6])


def test_theme_v2_has_semantic_delivery_modes_and_grid():
    assert DEFAULT_THEME.data["schema_version"] == 2
    assert DEFAULT_THEME.allowed_type_sizes("pre_read") == {
        8.0, 9.0, 10.5, 11.0, 12.0, 14.0, 17.0, 19.0, 22.0, 30.0, 54.0,
    }
    grid = Grid(DEFAULT_THEME)
    full = grid.span(0, 12, 3.0, 4.0)
    assert full.x == pytest.approx(DEFAULT_THEME.grid["left_margin_cm"])
    assert full.right == pytest.approx(
        DEFAULT_THEME.slide_width_cm - DEFAULT_THEME.grid["right_margin_cm"]
    )


def test_theme_validation_rejects_missing_delivery_mode():
    data = {**DEFAULT_THEME.data, "delivery_modes": {**DEFAULT_THEME.data["delivery_modes"]}}
    data["delivery_modes"].pop("workshop")
    with pytest.raises(ThemeError, match="Missing delivery modes"):
        validate_theme_data(data)


def test_theme_validation_enforces_palette_and_type_scale_budgets():
    colors = {**DEFAULT_THEME.data["colors"], "extra": "#123456"}
    with pytest.raises(ThemeError, match="maximum is 12"):
        validate_theme_data({**DEFAULT_THEME.data, "colors": colors})

    modes = {name: {**config, "type_scale": dict(config["type_scale"])} for name, config in DEFAULT_THEME.data["delivery_modes"].items()}
    modes["pre_read"]["type_scale"]["extra"] = 7.5
    with pytest.raises(ThemeError, match="maximum is 11"):
        validate_theme_data({**DEFAULT_THEME.data, "delivery_modes": modes})


def test_visual_profile_is_a_validated_semantic_override():
    profiled = apply_visual_profile(DEFAULT_THEME, "strategy_editorial")
    assert profiled.color("primary") == "243447"
    assert DEFAULT_THEME.color("primary") == "1F3864"
    with pytest.raises(ThemeError, match="Unknown visual profile"):
        apply_visual_profile(DEFAULT_THEME, "made_up_profile")


def test_registered_layouts_and_variety_gate():
    engine = LayoutEngine(DEFAULT_THEME, "pre_read")
    spec = engine.get("chart_rail")
    assert spec.region("primary").right < spec.region("insight").right
    assert "native_chart" in spec.allowed_primary_kinds
    assert repeated_core_layout_runs(
        ["table_focus", "table_focus", "table_focus", "chart_rail"],
        maximum=2,
    ) == [("table_focus", 1, 3)]


def test_set_font_rejects_size_outside_semantic_scale():
    _, slide = blank_deck()
    with pytest.raises(ValueError, match="outside the semantic type scale"):
        add_textbox(slide, "No shrink-to-fit", 1, 1, 8, 1, size=9.5)


def test_page_canvas_tags_layout_and_primary_chart(tmp_path):
    prs, slide = blank_deck()
    canvas = PageCanvas(slide, "chart_rail", delivery_mode="pre_read")
    canvas.title("Revenue can reach 120 after the second wave")
    canvas.chart("column", ["A", "B"], [("Revenue", [100, 120])])
    tags = [parse_shape_tag(shape.name) for shape in slide.shapes]
    assert any(tag.get("kind") == "title" and tag.get("layout") == "chart_rail" for tag in tags)
    assert any(
        tag.get("kind") == "native_chart"
        and tag.get("role") == "primary"
        and tag.get("layout") == "chart_rail"
        for tag in tags
    )
    output = tmp_path / "canvas-chart.pptx"
    prs.save(output)
    assert run_chart_axis_id_scan(output) == []
    with zipfile.ZipFile(output) as archive:
        chart_xml = "\n".join(
            archive.read(name).decode("utf-8", errors="ignore")
            for name in archive.namelist()
            if name.startswith("ppt/charts/chart") and name.endswith(".xml")
        )
    assert 'val="-' not in chart_xml


def test_visual_token_scan_rejects_unknown_palette_color(tmp_path):
    prs, slide = blank_deck()
    add_textbox(slide, "Known size, unknown color", 1, 1, 12, 1, color="123456")
    output = tmp_path / "unknown-color.pptx"
    prs.save(output)
    findings = run_visual_token_scan(output, "pre_read")
    assert any(item.check == "palette" and "#123456" in item.message for item in findings)


def test_radial_cycle_uses_one_center_and_radius():
    _, slide = blank_deck()
    canvas = PageCanvas(slide, "full_exhibit")
    result = canvas.cycle(["Discover", "Design", "Deliver", "Improve"], inset_cm=1.0)
    center_x, center_y = result["center"]
    distances = [
        ((x - center_x) ** 2 + (y - center_y) ** 2) ** 0.5
        for x, y in result["node_centers"]
    ]
    assert all(distance == pytest.approx(result["radius"]) for distance in distances)
    assert max(distances) - min(distances) < 1e-9


def test_page_canvas_map_uses_semantic_type_scale_and_preserves_map_names(tmp_path):
    prs, slide = blank_deck()
    canvas = PageCanvas(slide, "full_exhibit", delivery_mode="pre_read")
    categories = [
        {"id": "a", "label": "Pattern A", "description": "First pattern"},
        {"id": "b", "label": "Pattern B", "description": "Second pattern"},
    ]
    jurisdictions = [
        {"id": "US", "label": "United States", "category_id": "a", "note": "Federal and state overlay", "evidence_ids": ["F1"]},
        {"id": "EU", "label": "European Union", "category_id": "b", "note": "Bloc rulebook", "evidence_ids": ["F2"], "entity_type": "regulatory_bloc", "members": ["EU members"]},
    ]
    canvas.qualitative_map(
        jurisdictions,
        categories,
        classification_dimension="Test dimension",
        as_of="2026-08-30",
        caveat="Test caveat",
    )
    names = [shape.name for shape in slide.shapes]
    assert any(parse_shape_tag(name).get("kind") == "qualitative_map" for name in names)
    assert sum(name.startswith("MAP_MARKER|") for name in names) == 2
    assert sum(name.startswith("MAP_LABEL|") for name in names) == 2
    output = tmp_path / "canvas-map.pptx"
    prs.save(output)
    assert not any(item.check == "type_scale" for item in run_visual_token_scan(output, "pre_read"))
