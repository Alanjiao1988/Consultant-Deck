from pathlib import Path
from io import BytesIO
from copy import deepcopy
import json
import sys
import zipfile

from lxml import etree
import pytest
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.util import Cm

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.consulting_layouts import SLIDE_H, SLIDE_W, add_action_title, add_footer, cover_page
from scripts.consulting_shapes import (
    benchmark_bar,
    cagr_annotation,
    chart_with_data_table,
    dense_table,
    driver_tree,
    native_chart,
    add_textbox,
)
from scripts.qa_pptx import run_qa


def blank_deck():
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    return prs, slide


def test_dense_table_supports_highlights_and_numeric_alignment():
    _, slide = blank_deck()
    frame = dense_table(
        slide,
        ["Metric", "FY24", "FY25", "Delta"],
        [["Revenue", 100, 120, 0.20], ["Cost", 70, 75, 0.071]],
        1, 2, 20, 5,
        numeric_columns=[1, 2, 3],
        number_formats={1: ",.0f", 2: ",.0f", 3: ".1%"},
        delta_columns=[3],
        highlight_rows=[0],
    )
    assert frame.has_table
    assert frame.table.cell(1, 0).text == "Revenue"
    assert frame.table.cell(1, 3).text == "+20.0%"


def test_dense_table_can_center_text_in_tall_metric_rows():
    from pptx.enum.text import MSO_ANCHOR

    _, slide = blank_deck()
    frame = dense_table(
        slide, ["Metric", "Value"], [["Payback", "18 months"], ["Saving", "22%"]],
        1, 3, 20, 6, vertical_anchor=MSO_ANCHOR.MIDDLE,
    )
    assert all(cell.vertical_anchor == MSO_ANCHOR.MIDDLE for row in frame.table.rows for cell in row.cells)
    assert frame.table.cell(1, 1).text == "18 months"


def test_dense_table_invalid_anchor_fails_before_mutation():
    _, slide = blank_deck()
    with pytest.raises(ValueError, match="vertical_anchor"):
        dense_table(slide, ["Metric"], [["Value"]], 1, 3, 20, 6, vertical_anchor="center")
    assert len(slide.shapes) == 0


def test_driver_tree_renders_currency_prefix():
    _, slide = blank_deck()
    driver_tree(
        slide,
        {
            "label": "TCO",
            "value": 24,
            "prefix": "$",
            "unit": "m",
            "children": [
                {"label": "Platform", "value": 8, "prefix": "$", "unit": "m"},
                {"label": "Delivery", "value": 7, "prefix": "$", "unit": "m"},
            ],
        },
        x=1, y=2, w=20, h=7,
    )
    texts = [shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False)]
    assert any("$24m" in text for text in texts)
    assert any("$8m" in text for text in texts)


@pytest.mark.parametrize("overload", ["leaves", "depth", "label", "node_width"])
def test_driver_tree_capacity_failure_leaves_no_partial_shapes(overload):
    _, slide = blank_deck()
    add_textbox(slide, "Keep existing evidence", 1, 1, 10, 1)
    root = {"label": "Synthetic root", "value": 12}
    kwargs = {}
    if overload == "leaves":
        root["children"] = [{"label": f"Leaf {i}", "value": 1} for i in range(12)]
    elif overload == "depth":
        cursor = root
        for i in range(5):
            child = {"label": f"Depth {i}", "value": 1}
            cursor["children"] = [child]
            cursor = child
    elif overload == "label":
        root["children"] = [{"label": "完整保留的说明证据 " * 20, "value": 1}]
    else:
        kwargs["node_w"] = 0.1
    original = deepcopy(root)
    before = slide._element.xml
    with pytest.raises(ValueError, match="driver_tree"):
        driver_tree(slide, root, **kwargs)
    assert slide._element.xml == before
    assert root == original


@pytest.mark.parametrize("leaf_count,height", [(1, 1.15), (4, 7), (7, 9), (12, 14)])
def test_driver_tree_normal_capacity_keeps_all_data_and_caller_region(leaf_count, height):
    _, slide = blank_deck()
    children = [{"label": f"Leaf {i}", "value": i, "prefix": "$", "unit": "m"}
                for i in range(leaf_count)]
    root = {"label": "Synthetic total", "value": 24, "prefix": "$", "unit": "m"}
    original = deepcopy(root)
    result = driver_tree(slide, root, branches=children, x=2, y=3, w=20, h=height)
    assert root == original
    assert result["node"]["label"] == root["label"]
    assert set(result) == {"node", "depth", "parent", "children", "x", "y"}
    assert len(result["children"]) == leaf_count
    nodes = [shape for shape in slide.shapes if shape.shape_type == 1]
    assert len(nodes) == leaf_count + 1
    assert {shape.text for shape in nodes} == {
        "Synthetic total\n$24m", *(f"Leaf {i}\n${i}m" for i in range(leaf_count))
    }
    for node in nodes:
        assert node.left >= Cm(2) - 1
        assert node.top >= Cm(3) - 1
        assert node.left + node.width <= Cm(22) + 1
        assert node.top + node.height <= Cm(3 + height) + 1
        assert node.text_frame.auto_size == MSO_AUTO_SIZE.NONE
        for paragraph in node.text_frame.paragraphs:
            for run in paragraph.runs:
                assert run.font.size.pt == 9
                assert run._r.xpath("./a:rPr/a:latin/@typeface") == ["Arial"]
                assert run._r.xpath("./a:rPr/a:ea/@typeface") == ["Microsoft YaHei"]
    for index, a in enumerate(nodes):
        for b in nodes[index + 1:]:
            overlap_w = min(a.left + a.width, b.left + b.width) - max(a.left, b.left)
            overlap_h = min(a.top + a.height, b.top + b.height) - max(a.top, b.top)
            assert overlap_w <= 1 or overlap_h <= 1


def test_driver_tree_wrapped_node_content_fits_when_caller_supplies_space():
    _, slide = blank_deck()
    root = {"label": "完整保留的业务驱动因素与约束条件", "value": 1234, "prefix": "$", "unit": "m"}
    driver_tree(slide, root, x=2, y=3, w=12, h=5, node_w=6, node_h=2)
    node = next(shape for shape in slide.shapes if shape.shape_type == 1)
    assert node.text == root["label"] + "\n$1,234m"
    assert node.height == Cm(2)


def test_native_chart_supports_horizontal_area_and_combo(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    native_chart(slide, "bar_h", ["A", "B"], [("Value", [10, 20])], 1, 2, 12, 6)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    native_chart(slide, "area_stacked", ["A", "B"], [("One", [10, 12]), ("Two", [4, 6])], 1, 2, 12, 6)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    frames = native_chart(
        slide,
        "combo",
        ["FY23", "FY24"],
        [("Revenue", [100, 120])],
        1, 2, 12, 6,
        secondary_series=[("Growth", [10, 20])],
        secondary_value_format='0"%"',
    )
    assert len(frames) == 2
    out = tmp_path / "charts.pptx"
    prs.save(out)
    assert out.stat().st_size > 0


@pytest.mark.parametrize("chart_type", ["bar", "column", "bar_h", "stacked_bar", "line", "area_stacked", "combo"])
def test_native_chart_all_xml_parts_have_explicit_bilingual_text_roles(chart_type):
    prs, slide = blank_deck()
    categories = ["FY24甲", "FY25乙"]
    primary = [("收入 Revenue", [10.5, 20]), ("成本 Cost", [4, 8])]
    secondary = [("比率 Rate", [0.1, 0.2])]
    result = native_chart(
        slide, chart_type, categories, primary, 2, 3, 20, 9,
        show_legend=True, value_format="#,##0.0",
        secondary_series=secondary if chart_type == "combo" else None,
        secondary_value_format="0.0%",
    )
    frames = result if isinstance(result, tuple) else (result,)
    assert len(frames) == (2 if chart_type == "combo" else 1)
    for index, frame in enumerate(frames):
        assert frame.has_chart
        assert (frame.left, frame.top, frame.width, frame.height) == (Cm(2), Cm(3), Cm(20), Cm(9))
        expected = primary if index == 0 else secondary
        assert [(series.name, list(series.values)) for series in frame.chart.series] == expected
        assert [category.label for category in frame.chart.plots[0].categories] == categories
        for series in frame.chart.series:
            assert series.data_labels.number_format == ("#,##0.0" if index == 0 else "0.0%")

    stream = BytesIO()
    prs.save(stream)
    namespaces = {
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
        "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    }
    with zipfile.ZipFile(stream) as package:
        parts = [name for name in package.namelist() if name.startswith("ppt/charts/chart") and name.endswith(".xml")]
        assert len(parts) == len(frames)
        for name in parts:
            root = etree.fromstring(package.read(name))
            # Root default, both axes, series labels and any legend must have
            # explicit local defaults, not rely on the Office theme's 18 pt.
            for owner in (".", ".//c:catAx", ".//c:valAx", ".//c:ser/c:dLbls", ".//c:legend"):
                for node in root.xpath(owner, namespaces=namespaces):
                    assert node.xpath("./c:txPr/a:p/a:pPr/a:defRPr", namespaces=namespaces), (name, owner)
            properties = root.xpath(".//a:defRPr | .//a:rPr | .//a:endParaRPr", namespaces=namespaces)
            assert properties
            for properties_node in properties:
                assert 900 <= int(properties_node.get("sz", "0")) <= 1000, name
                assert properties_node.xpath("./a:latin/@typeface", namespaces=namespaces) == ["Arial"], name
                assert properties_node.xpath("./a:ea/@typeface", namespaces=namespaces) == ["Microsoft YaHei"], name


@pytest.mark.parametrize("chart_type", ["column", "bar_h", "line", "area_stacked", "combo"])
@pytest.mark.parametrize("visible", [False, True])
def test_native_chart_preserves_display_switches(chart_type, visible):
    _, slide = blank_deck()
    result = native_chart(
        slide, chart_type, ["A", "B"], [("Value", [10, 20])], 1, 3, 12, 6,
        show_legend=visible, show_values=visible, show_axis=visible, show_gridlines=visible,
        secondary_series=[("Rate", [0.1, 0.2])] if chart_type == "combo" else None,
    )
    frames = result if isinstance(result, tuple) else (result,)
    primary = frames[0].chart
    assert primary.has_legend is visible
    assert primary.category_axis.visible is visible
    assert primary.value_axis.visible is visible
    assert primary.value_axis.has_major_gridlines is visible
    for frame in frames:
        assert all(series.data_labels.show_value is visible for series in frame.chart.series)
    if chart_type == "combo":
        secondary = frames[1].chart
        assert not secondary.has_legend
        assert not secondary.category_axis.visible
        assert not secondary.value_axis.visible
        assert not secondary.value_axis.has_major_gridlines


def test_combo_aligns_inner_plots_and_disables_automatic_titles():
    _, slide = blank_deck()
    frames = native_chart(
        slide, "combo", ["FY22", "FY23", "FY24", "FY25"], [("Volume", [48, 62, 81, 105])],
        1, 3, 20, 10, secondary_series=[("Rate", [8, 12, 18, 27])],
    )
    layouts = []
    for frame in frames:
        chart = frame.chart
        assert not chart.has_title
        assert chart._chartSpace.xpath("./c:chart/c:autoTitleDeleted/@val") == ["1"]
        manual = chart._chartSpace.xpath("./c:chart/c:plotArea/c:layout/c:manualLayout")[0]
        layouts.append({child.tag.rsplit("}", 1)[-1]: child.get("val") for child in manual})
        assert chart.value_axis._element.xpath("./c:crossBetween/@val") == ["between"]
        assert chart.plots[0].vary_by_categories is False
    assert layouts[0] == layouts[1]
    assert layouts[0]["layoutTarget"] == "inner"
    assert str(frames[1].chart.series[0].marker.format.fill.fore_color.rgb) == "C00000"


def test_combo_rejects_insufficient_label_space_before_mutation():
    _, slide = blank_deck()
    with pytest.raises(ValueError, match="insufficient height"):
        native_chart(
            slide, "combo", ["Period A", "Period B"], [("Volume", [10, 20])],
            1, 3, 10, 0.5, secondary_series=[("Rate", [1, 2])],
        )
    assert len(slide.shapes) == 0


def test_combo_legend_has_a_reserved_native_band_below_category_labels():
    from scripts.design_tokens import font_size, spacing
    from scripts.text_metrics import text_height_cm

    _, slide = blank_deck()
    categories = ["FY2022", "FY2023", "FY2024", "FY2025"]
    frames = native_chart(
        slide, "combo", categories, [("Workflow volume", [48, 62, 81, 105])],
        1, 3, 20, 10, secondary_series=[("Rate", [8, 12, 18, 27])],
    )
    layouts = []
    for frame in frames:
        manual = frame.chart._chartSpace.xpath("./c:chart/c:plotArea/c:layout/c:manualLayout")[0]
        layout = {node.tag.rsplit("}", 1)[-1]: node.get("val") for node in manual}
        # Edge anchors honour a physical budget; factor x/y add an offset to
        # Office's independently calculated automatic position.
        assert layout["xMode"] == layout["yMode"] == "edge"
        layouts.append(layout)
    assert layouts[0] == layouts[1]
    primary = frames[0].chart
    manual = primary._chartSpace.xpath("./c:chart/c:legend/c:layout/c:manualLayout")
    assert len(manual) == 1
    legend = {node.tag.rsplit("}", 1)[-1]: node.get("val") for node in manual[0]}
    assert legend["xMode"] == legend["yMode"] == "edge"
    plot = layouts[0]
    category_h = max(text_height_cm(category, 20 * float(plot["w"]) / len(categories), font_size("chart_label"))
                     for category in categories)
    assert (float(plot["y"]) + float(plot["h"])) * 10 + category_h + spacing("node_gap") <= float(legend["y"]) * 10
    assert float(legend["y"]) + float(legend["h"]) <= 1
    assert float(legend["x"]) == float(plot["x"])
    assert float(legend["w"]) == float(plot["w"])
    assert not frames[1].chart.has_legend
    assert not frames[1].chart.value_axis.visible


def test_combo_line_labels_have_native_contrast_backing_without_changing_values():
    _, slide = blank_deck()
    frames = native_chart(
        slide, "combo", ["FY22", "FY23"], [("Volume", [48, 62])], 1, 3, 20, 10,
        secondary_series=[("Rate", [8, 12])], secondary_value_format='0"%"',
    )
    assert len(slide.shapes) == 2  # No picture or detached label replacements.
    line = frames[1].chart.series[0]
    labels = line.data_labels._element
    assert labels.xpath("./c:spPr/a:solidFill/a:srgbClr/@val") == ["FFFFFF"]
    assert labels.xpath("./c:spPr/a:ln/a:noFill")
    assert labels.xpath("./c:txPr//a:defRPr/a:solidFill/a:srgbClr/@val") == ["333333"]
    assert list(line.values) == [8, 12]
    assert line.data_labels.number_format == '0"%"'
    assert line.data_labels.show_value


def test_chart_font_qa_detects_a_missing_local_east_asian_font():
    from scripts.qa_pptx import run_chart_font_qa

    _, slide = blank_deck()
    frame = native_chart(slide, "column", ["A", "B"], [("Value", [10, 20])], 1, 3, 12, 6)
    assert run_chart_font_qa(slide, 1) == []
    east_asian = frame.chart._chartSpace.xpath(".//a:ea")[0]
    east_asian.getparent().remove(east_asian)
    assert any(finding.check == "chart_font_xml" for finding in run_chart_font_qa(slide, 1))


def test_benchmark_and_cagr_helpers():
    _, slide = blank_deck()
    benchmark_bar(
        slide,
        ["Company", "Peer A", "Peer B"],
        [31, 42, 37],
        highlight="Company",
        benchmark_value=35,
        unit="%",
    )
    cagr = cagr_annotation(slide, 48, 105, 3, 2, 2, 10, 2)
    assert round(cagr * 100, 1) == 29.8
    texts = [shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False)]
    assert any("35" in text for text in texts)
    assert any("29.8%" in text for text in texts)


def test_benchmark_labels_use_chart_role_and_the_actual_bar_centerline():
    _, slide = blank_deck()
    entities, values = ["Company", "Peer A", "Peer B"], [31, 42, 37]
    benchmark_bar(slide, entities, values, x=2, y=3, w=20, h=9,
                  benchmark_value=35, value_format=",.0f", unit="%")
    bars = [shape for shape in slide.shapes if shape.shape_type == 1]
    texts = {shape.text: shape for shape in slide.shapes if shape.has_text_frame and shape.text}
    for bar, entity, value in zip(bars, entities, values):
        for label in (texts[entity], texts[f"{value}%"]):
            assert label.top + label.height / 2 == pytest.approx(bar.top + bar.height / 2, abs=1)
            assert label.text_frame.vertical_anchor == MSO_ANCHOR.MIDDLE
            assert label.text_frame.auto_size == MSO_AUTO_SIZE.NONE
    for label in texts.values():
        for paragraph in label.text_frame.paragraphs:
            for run in paragraph.runs:
                assert run.font.size.pt == 9
                assert run._r.xpath("./a:rPr/a:latin/@typeface") == ["Arial"]
                assert run._r.xpath("./a:rPr/a:ea/@typeface") == ["Microsoft YaHei"]


@pytest.mark.parametrize("x1,x2", [(2, 10), (10, 2)])
def test_cagr_label_is_centered_on_the_arrow_without_a_fixed_offset(x1, x2):
    _, slide = blank_deck()
    result = cagr_annotation(slide, 48, 105, 3, x1, 2.5, x2, 2.5)
    label = next(shape for shape in slide.shapes if shape.has_text_frame and shape.text.startswith("CAGR"))
    assert label.left + label.width / 2 == pytest.approx(Cm((x1 + x2) / 2), abs=1)
    assert round(result * 100, 1) == 29.8
    assert label.text == "CAGR 29.8%"


def test_chart_with_data_table_composes_both_elements():
    _, slide = blank_deck()

    def build_chart(target_slide, x, y, w, h):
        return native_chart(target_slide, "column", ["A", "B"], [("Value", [10, 20])], x, y, w, h)

    chart, table = chart_with_data_table(
        slide,
        build_chart,
        ["Metric", "A", "B"],
        [["Value", 10, 20]],
        1, 2, 20, 10,
        table_kwargs={"numeric_columns": [1, 2]},
    )
    assert chart.has_chart
    assert table.has_table


def _write_facts(path, facts):
    path.write_text(json.dumps({"facts": facts}, indent=2), encoding="utf-8")
    return path


def test_data_density_warns_below_registered_number_floor(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover_page(cover, "Density test", "Demo", "Client", "2026-07-10")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "Two metrics are not enough for a research-heavy page")
    add_textbox(slide, "Savings reach 20% and payback is 18 months.", 1.2, 3.2, 20, 1)
    add_footer(slide, 2, "Test source")
    out = tmp_path / "density.pptx"
    prs.save(out)
    facts = _write_facts(
        tmp_path / "evidence.json",
        [
            {"id": "F001", "claim": "Savings", "value": 20, "unit": "%", "source_type": "assumption", "used_on_pages": [2]},
            {"id": "F002", "claim": "Payback", "value": 18, "unit": "months", "source_type": "assumption", "used_on_pages": [2]},
        ],
    )
    findings = run_qa(out, facts)
    assert any(f.check == "data_density" and f.slide == 2 for f in findings)


def test_qualitative_claim_without_number_warns(tmp_path):
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    cover = prs.slides.add_slide(prs.slide_layouts[6])
    cover_page(cover, "Claim test", "Demo", "Client", "2026-07-10")
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "Operating redesign should improve economics")
    add_textbox(slide, "成本将显著降低。", 1.2, 3.2, 20, 1)
    add_footer(slide, 2, "Test source")
    out = tmp_path / "claim.pptx"
    prs.save(out)
    findings = run_qa(out)
    assert any(f.check == "qualitative_claim" and f.slide == 2 for f in findings)
