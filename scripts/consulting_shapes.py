"""PowerPoint-native consulting shapes for python-pptx."""
from __future__ import annotations

import math
import re
from typing import Any

from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

from .component_meta import next_component_id, tag_new_shapes, tag_shape
from .layout_engine import Rect
from .theme import DEFAULT_THEME, DeckTheme

PRIMARY = DEFAULT_THEME.color("primary")
ACCENT = DEFAULT_THEME.color("accent")
GRAY_TEXT = DEFAULT_THEME.color("text")
GRAY_2 = DEFAULT_THEME.color("secondary_text")
GRAY_3 = DEFAULT_THEME.color("light_text")
GRAY_LINE = DEFAULT_THEME.color("line")
GRAY_FILL = DEFAULT_THEME.color("fill")
BACKGROUND = DEFAULT_THEME.color("background")
SURFACE_EMPHASIS = DEFAULT_THEME.color("surface_emphasis")
SURFACE_SECONDARY = DEFAULT_THEME.color("surface_secondary")
SERIES_SECONDARY = DEFAULT_THEME.color("series_secondary")
SERIES_TERTIARY = DEFAULT_THEME.color("series_tertiary")
ON_PRIMARY = DEFAULT_THEME.color("on_primary")
FONT_LATIN = DEFAULT_THEME.latin_font
FONT_EA = DEFAULT_THEME.east_asian_font


def set_font(
    run,
    size_pt=None,
    bold=False,
    color=None,
    italic=False,
    text_role=None,
    delivery_mode=None,
    theme: DeckTheme = DEFAULT_THEME,
):
    if text_role is not None:
        size_pt = theme.type_size(text_role, delivery_mode)
    if size_pt is None:
        size_pt = theme.type_size("body", delivery_mode)
    color = color or theme.color("text")
    allowed_sizes = theme.allowed_type_sizes(delivery_mode)
    if not any(abs(float(size_pt) - allowed) < 0.01 for allowed in allowed_sizes):
        allowed = ", ".join(f"{value:g}" for value in sorted(allowed_sizes))
        raise ValueError(
            f"Font size {float(size_pt):g}pt is outside the semantic type scale; "
            f"use text_role or one of: {allowed}"
        )
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    run.font.name = theme.latin_font
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"), {})
        rPr.append(ea)
    ea.set("typeface", theme.east_asian_font)


def add_textbox(
    slide,
    text,
    x,
    y,
    w,
    h,
    size=None,
    bold=False,
    color=None,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    italic=False,
    text_role=None,
    delivery_mode=None,
    component_kind="text",
    component_role="support",
    component_id=None,
    layout_id=None,
    theme: DeckTheme = DEFAULT_THEME,
):
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(text)
    set_font(
        run,
        size,
        bold,
        color,
        italic,
        text_role=text_role,
        delivery_mode=delivery_mode,
        theme=theme,
    )
    if component_kind:
        component_id = component_id or next_component_id(slide, component_kind)
        tag_shape(tb, component_kind, component_role, component_id, layout_id)
    return tb


def add_textbox_in(slide, text, region: Rect, **kwargs):
    """Add text inside a registered layout region instead of using page-level coordinates."""
    return add_textbox(slide, text, region.x, region.y, region.w, region.h, **kwargs)


def measure_text_height(text: str, width_cm: float, font_size_pt: float, line_height: float = 1.22) -> float:
    """Conservatively estimate wrapped text height in centimetres.

    This preflight deliberately overestimates mixed Chinese/English text. It
    prevents obviously undersized boxes during generation, but render QA remains
    mandatory because PowerPoint and LibreOffice use different shaping engines.
    """
    if width_cm <= 0 or font_size_pt <= 0:
        raise ValueError("width_cm and font_size_pt must be positive")
    weighted_units = 0.0
    for char in str(text):
        if char == "\n":
            weighted_units += width_cm * 72 / 2.54 / font_size_pt
        elif char.isspace():
            weighted_units += 0.30
        elif re.match(r"[\u3400-\u9fff]", char):
            weighted_units += 1.0
        elif char.isalnum():
            weighted_units += 0.56
        else:
            weighted_units += 0.45
    width_pt = width_cm * 72 / 2.54
    line_capacity = max(1.0, width_pt / font_size_pt)
    lines = max(1, math.ceil(weighted_units / line_capacity))
    return lines * font_size_pt * line_height * 2.54 / 72


def card(
    slide,
    title,
    body,
    region: Rect,
    *,
    delivery_mode="pre_read",
    component_role="support",
    layout_id=None,
    theme: DeckTheme = DEFAULT_THEME,
):
    """Create a bounded, single-shape card for genuinely discrete content.

    Cards are not a default page layout. Keeping title and body in one text
    frame prevents the empty-shape-plus-floating-text failure mode.
    """
    start = len(slide.shapes)
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Cm(region.x),
        Cm(region.y),
        Cm(region.w),
        Cm(region.h),
    )
    _solid(shape, theme.color("fill"))
    _line(shape, theme.color("line"), float(theme.data["components"]["border_width_pt"]))
    padding = float(theme.data["components"]["card_padding_cm"])
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Cm(padding)
    tf.margin_top = tf.margin_bottom = Cm(padding)
    title_p = tf.paragraphs[0]
    title_run = title_p.add_run()
    title_run.text = str(title)
    set_font(title_run, bold=True, color=theme.color("primary"), text_role="callout", delivery_mode=delivery_mode, theme=theme)
    body_p = tf.add_paragraph()
    body_p.space_before = Pt(4)
    body_run = body_p.add_run()
    body_run.text = str(body)
    set_font(body_run, color=theme.color("text"), text_role="body", delivery_mode=delivery_mode, theme=theme)
    usable_w = max(0.1, region.w - 2 * padding)
    needed = measure_text_height(title, usable_w, theme.type_size("callout", delivery_mode))
    needed += measure_text_height(body, usable_w, theme.type_size("body", delivery_mode))
    if needed + 2 * padding > region.h * 1.08:
        raise ValueError("Card text does not fit the registered region; shorten copy or change layout")
    tag_new_shapes(slide, start, "card", component_role, layout_id=layout_id)
    return shape


def _solid(shape, hex_color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(hex_color)


def _line(shape, hex_color=None, width_pt=0.75):
    if hex_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = RGBColor.from_string(hex_color)
        shape.line.width = Pt(width_pt)


def _format_number(value: Any, fmt: str | None = None) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if not isinstance(value, (int, float)):
        return str(value)
    if fmt:
        try:
            return format(value, fmt)
        except (ValueError, TypeError):
            pass
    if isinstance(value, float) and not value.is_integer():
        return f"{value:,.1f}"
    return f"{value:,.0f}"


def harvey_ball(slide, x, y, fill_pct, diameter=0.55):
    d = Cm(diameter)
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x), Cm(y), d, d)
    _solid(ring, BACKGROUND)
    _line(ring, PRIMARY, 1.0)
    if fill_pct >= 100:
        _solid(ring, PRIMARY)
    return ring


def radial_cycle(
    slide,
    labels,
    x,
    y,
    w,
    h,
    *,
    center_label=None,
    start_angle_degrees=-90,
    node_w=3.2,
    node_h=1.0,
    component_role="primary",
    layout_id=None,
    delivery_mode="pre_read",
    theme: DeckTheme = DEFAULT_THEME,
):
    """Render an evenly spaced cycle from one center/radius definition."""
    labels = [str(label) for label in labels]
    if not 3 <= len(labels) <= 8:
        raise ValueError("radial_cycle requires three to eight labels")
    if node_w <= 0 or node_h <= 0 or w <= node_w or h <= node_h:
        raise ValueError("radial_cycle region must be larger than its nodes")
    start_index = len(slide.shapes)
    center_x = x + w / 2
    center_y = y + h / 2
    radius = min((w - node_w) / 2, (h - node_h) / 2)
    centers: list[tuple[float, float]] = []
    for index in range(len(labels)):
        angle = math.radians(start_angle_degrees + index * 360 / len(labels))
        centers.append((center_x + radius * math.cos(angle), center_y + radius * math.sin(angle)))

    for index, (from_x, from_y) in enumerate(centers):
        to_x, to_y = centers[(index + 1) % len(centers)]
        connector = slide.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            Cm(from_x),
            Cm(from_y),
            Cm(to_x),
            Cm(to_y),
        )
        connector.line.color.rgb = RGBColor.from_string(theme.color("line"))
        connector.line.width = Pt(1)

    for label, (node_x, node_y) in zip(labels, centers):
        node = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Cm(node_x - node_w / 2),
            Cm(node_y - node_h / 2),
            Cm(node_w),
            Cm(node_h),
        )
        _solid(node, theme.color("background"))
        _line(node, theme.color("primary"), float(theme.data["components"]["border_width_pt"]))
        node.text_frame.clear()
        node.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        paragraph = node.text_frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        run = paragraph.add_run()
        run.text = label
        set_font(
            run,
            text_role="chart_label",
            delivery_mode=delivery_mode,
            bold=True,
            color=theme.color("primary"),
            theme=theme,
        )

    if center_label:
        diameter = min(2.2, node_w * 0.75, node_h * 2.2)
        center = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Cm(center_x - diameter / 2),
            Cm(center_y - diameter / 2),
            Cm(diameter),
            Cm(diameter),
        )
        _solid(center, theme.color("primary"))
        _line(center, None)
        center.text_frame.clear()
        center.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        paragraph = center.text_frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        run = paragraph.add_run()
        run.text = str(center_label)
        set_font(
            run,
            text_role="chart_label",
            delivery_mode=delivery_mode,
            bold=True,
            color=theme.color("on_primary"),
            theme=theme,
        )

    component = tag_new_shapes(slide, start_index, "radial_cycle", component_role, layout_id=layout_id)
    return {
        "center": (center_x, center_y),
        "radius": radius,
        "node_centers": centers,
        "component_id": component.component_id,
    }


def matrix_2x2(
    slide, x, y, size_cm, x_label, y_label, points=None, quadrant_labels=None,
    component_role="primary", layout_id=None,
):
    start_index = len(slide.shapes)
    half = size_cm / 2
    for qx, qy, fill in [(0, half, BACKGROUND), (half, half, BACKGROUND), (0, 0, BACKGROUND), (half, 0, GRAY_FILL)]:
        r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x + qx), Cm(y + qy), Cm(half), Cm(half))
        _solid(r, fill)
        _line(r, GRAY_LINE)
    add_textbox(slide, x_label, x, y + size_cm + 0.15, size_cm, 0.5, text_role="body", bold=True, color=GRAY_2, align=PP_ALIGN.CENTER)
    add_textbox(slide, y_label, x - 0.6, y - 0.7, size_cm, 0.5, text_role="body", bold=True, color=GRAY_2)
    if quadrant_labels:
        for label, (qx, qy) in zip(quadrant_labels, [(0, half), (half, half), (0, 0), (half, 0)]):
            add_textbox(slide, label, x + qx + 0.15, y + qy + 0.1, half - 0.3, 0.5, text_role="chart_label", color=GRAY_3, italic=True)
    if points:
        for name, px, py in points:
            d = 0.45
            cx = x + px * size_cm - d / 2
            cy = y + (1 - py) * size_cm - d / 2
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(cx), Cm(cy), Cm(d), Cm(d))
            _solid(dot, PRIMARY)
            _line(dot, None)
            add_textbox(slide, name, cx + d + 0.08, cy - 0.05, 3.5, 0.5, text_role="chart_label")
    tag_new_shapes(slide, start_index, "matrix_2x2", component_role, layout_id=layout_id)


def matrix_2x2_with_insights(slide, x, y, size_cm, x_label, y_label, points=None,
                             quadrant_labels=None, quadrant_implications=None, insight_title="Implications"):
    matrix_2x2(slide, x, y, size_cm, x_label, y_label, points, quadrant_labels)
    if quadrant_implications:
        ix = x + size_cm + 0.8
        add_textbox(slide, insight_title, ix, y, 10, 0.6, text_role="kicker", bold=True, color=PRIMARY)
        cy = y + 0.8
        for label, implication in quadrant_implications:
            add_textbox(slide, label, ix, cy, 2.8, 0.45, text_role="chart_label", bold=True, color=PRIMARY)
            add_textbox(slide, implication, ix + 3.0, cy, 10.5, 0.8, text_role="body")
            cy += 1.0


def waterfall(slide, items, x, y, w, h, unit="", component_role="primary", layout_id=None,
              delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    start_index = len(slide.shapes)
    starts = [v for _, v, k in items if k == "start"]
    ends = [v for _, v, k in items if k == "end"]
    deltas = [v for _, v, k in items if k == "delta"]
    if starts and ends and abs(starts[0] + sum(deltas) - ends[0]) > 1e-6:
        raise ValueError("waterfall does not reconcile")
    vals = []
    run = 0
    for _, v, k in items:
        if k in ("start", "end"):
            run = v
            vals.append(v)
        else:
            vals += [run, run + v]
            run += v
    vmin, vmax = min(vals + [0]), max(vals + [0])
    span = vmax - vmin or 1
    bar_w = w / (len(items) * 1.5)
    gap = bar_w * 0.5
    zero_y = y + h - 0.5 - (0 - vmin) * ((h - 1.2) / span)
    scale = (h - 1.2) / span
    run = 0
    for i, (label, value, kind) in enumerate(items):
        bx = x + i * (bar_w + gap)
        if kind in ("start", "end"):
            top = zero_y - value * scale
            height = abs(value) * scale
            run = value
            fill = theme.color("secondary_text")
        else:
            y0 = zero_y - run * scale
            run += value
            y1 = zero_y - run * scale
            top = min(y0, y1)
            height = abs(value) * scale
            fill = theme.color("positive") if value >= 0 else theme.color("negative")
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(bx), Cm(top), Cm(bar_w), Cm(height))
        _solid(bar, fill)
        _line(bar, None)
        add_textbox(slide, f"{value:+g}{unit}" if kind == "delta" else f"{value:g}{unit}", bx - 0.2, top - 0.55, bar_w + 0.4, 0.5, text_role="chart_label", delivery_mode=delivery_mode, bold=True, align=PP_ALIGN.CENTER, theme=theme)
        add_textbox(slide, label, bx - 0.3, y + h - 0.4, bar_w + 0.6, 0.8, text_role="source", delivery_mode=delivery_mode, align=PP_ALIGN.CENTER, theme=theme)
    tag_new_shapes(slide, start_index, "waterfall", component_role, layout_id=layout_id)


def _normalize_chart_axis_ids(chart):
    """Convert signed chart axis IDs to their unsigned OOXML representation.

    Some python-pptx releases emit negative values even though parsers based on
    Open XML SDK expect UInt32. The modulo conversion preserves cross-axis
    references while making the package portable across stricter readers.
    """
    for tag in ("c:axId", "c:crossAx"):
        for node in chart._chartSpace.xpath(f".//{tag}"):
            raw = node.get("val")
            if raw is None:
                continue
            value = int(raw)
            if value < 0:
                node.set("val", str(value % (2 ** 32)))


def native_chart(slide, chart_type, categories, series, x, y, w, h, show_legend=None, show_values=True,
                 show_axis=True, show_gridlines=False, value_format=None, highlight_series=0,
                 secondary_series=None, secondary_value_format=None,
                 component_role="primary", layout_id=None,
                 delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    """Create editable native charts.

    Supported chart types: column/bar, bar_h, stacked_bar, line, area_stacked and
    combo. Combo uses two aligned native charts so the result remains editable.
    """
    if chart_type == "combo":
        if not secondary_series:
            raise ValueError("combo requires secondary_series")
        return combo_chart(
            slide, categories, series, secondary_series, x, y, w, h,
            primary_value_format=value_format,
            secondary_value_format=secondary_value_format,
            show_legend=True if show_legend is None else show_legend,
            component_role=component_role,
            layout_id=layout_id,
            delivery_mode=delivery_mode,
            theme=theme,
        )

    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

    mapping = {
        "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "bar_h": XL_CHART_TYPE.BAR_CLUSTERED,
        "stacked_bar": XL_CHART_TYPE.COLUMN_STACKED,
        "line": XL_CHART_TYPE.LINE,
        "area_stacked": XL_CHART_TYPE.AREA_STACKED,
    }
    if chart_type not in mapping:
        raise ValueError(f"unsupported chart_type: {chart_type}")
    if not categories or not series:
        raise ValueError("categories and series are required")
    for name, values in series:
        if len(values) != len(categories):
            raise ValueError(f"series length mismatch: {name}")

    data = CategoryChartData()
    data.categories = categories
    for name, values in series:
        data.add_series(name, values)

    start_index = len(slide.shapes)
    frame = slide.shapes.add_chart(mapping[chart_type], Cm(x), Cm(y), Cm(w), Cm(h), data)
    chart = frame.chart
    chart.font.size = Pt(theme.type_size("chart_label", delivery_mode))
    chart.font.name = theme.latin_font
    palette = [
        theme.color("primary"),
        theme.color("series_secondary"),
        theme.color("light_text"),
        theme.color("series_tertiary"),
    ]

    for i, s in enumerate(chart.series):
        color = theme.color("primary") if i == highlight_series else palette[i % len(palette)]
        if chart_type == "line":
            s.format.line.color.rgb = RGBColor.from_string(color)
            s.format.line.width = Pt(2)
        else:
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = RGBColor.from_string(color)
            s.format.line.fill.background()
        if show_values:
            s.data_labels.show_value = True
            s.data_labels.font.size = Pt(theme.type_size("chart_label", delivery_mode))
            s.data_labels.font.name = theme.latin_font
            if value_format:
                s.data_labels.number_format = value_format

    chart.has_legend = (len(series) > 1) if show_legend is None else bool(show_legend)
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(theme.type_size("chart_label", delivery_mode))
    try:
        chart.category_axis.visible = bool(show_axis)
        chart.value_axis.visible = bool(show_axis)
        chart.value_axis.has_major_gridlines = bool(show_gridlines)
        if value_format:
            chart.value_axis.tick_labels.number_format = value_format
    except Exception:
        pass
    _normalize_chart_axis_ids(chart)
    tag_new_shapes(slide, start_index, "native_chart", component_role, layout_id=layout_id)
    return frame


def combo_chart(slide, categories, column_series, line_series, x, y, w, h,
                primary_value_format=None, secondary_value_format=None, show_legend=True,
                component_role="primary", layout_id=None,
                delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    """Create an editable column + line combination using aligned native charts.

    python-pptx does not expose a stable public API for mixed-plot charts. This
    helper overlays a transparent line chart on a column chart. It avoids
    brittle XML surgery while keeping both plots editable in PowerPoint.
    """
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.oxml.xmlchemy import OxmlElement

    if not categories or not column_series or not line_series:
        raise ValueError("categories, column_series and line_series are required")
    for name, values in list(column_series) + list(line_series):
        if len(values) != len(categories):
            raise ValueError(f"series length mismatch: {name}")

    start_index = len(slide.shapes)
    col_data = CategoryChartData()
    col_data.categories = categories
    for name, values in column_series:
        col_data.add_series(name, values)
    col_frame = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Cm(x), Cm(y), Cm(w), Cm(h), col_data
    )
    col_chart = col_frame.chart
    col_chart.font.size = Pt(theme.type_size("chart_label", delivery_mode))
    col_chart.font.name = theme.latin_font
    for i, series_obj in enumerate(col_chart.series):
        series_obj.format.fill.solid()
        series_obj.format.fill.fore_color.rgb = RGBColor.from_string(
            theme.color("primary") if i == 0 else theme.color("series_secondary")
        )
        series_obj.format.line.fill.background()
        series_obj.data_labels.show_value = True
        series_obj.data_labels.font.size = Pt(theme.type_size("chart_label", delivery_mode))
        if primary_value_format:
            series_obj.data_labels.number_format = primary_value_format
    col_chart.has_legend = bool(show_legend)
    if col_chart.has_legend:
        col_chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        col_chart.legend.include_in_layout = False
        col_chart.legend.font.size = Pt(theme.type_size("chart_label", delivery_mode))
    col_chart.value_axis.has_major_gridlines = True
    if primary_value_format:
        col_chart.value_axis.tick_labels.number_format = primary_value_format

    line_data = CategoryChartData()
    line_data.categories = categories
    for name, values in line_series:
        line_data.add_series(name, values)
    line_frame = slide.shapes.add_chart(
        XL_CHART_TYPE.LINE_MARKERS, Cm(x), Cm(y), Cm(w), Cm(h), line_data
    )
    line_chart = line_frame.chart
    line_chart.font.size = Pt(theme.type_size("chart_label", delivery_mode))
    line_chart.font.name = theme.latin_font
    for i, series_obj in enumerate(line_chart.series):
        color = theme.color("accent") if i == 0 else theme.color("secondary_text")
        series_obj.format.line.color.rgb = RGBColor.from_string(color)
        series_obj.format.line.width = Pt(2)
        series_obj.data_labels.show_value = True
        series_obj.data_labels.font.size = Pt(theme.type_size("chart_label", delivery_mode))
        if secondary_value_format:
            series_obj.data_labels.number_format = secondary_value_format
    line_chart.has_legend = False
    line_chart.category_axis.visible = False
    line_chart.value_axis.visible = False
    line_chart.value_axis.has_major_gridlines = False

    for parent in (line_chart._chartSpace, line_chart._chartSpace.chart.plotArea):
        sp_pr = parent.find(qn("c:spPr"))
        if sp_pr is None:
            sp_pr = OxmlElement("c:spPr")
            parent.append(sp_pr)
        for child in list(sp_pr):
            if child.tag in {qn("a:solidFill"), qn("a:gradFill"), qn("a:pattFill"), qn("a:noFill")}:
                sp_pr.remove(child)
        sp_pr.insert(0, OxmlElement("a:noFill"))

    _normalize_chart_axis_ids(col_chart)
    _normalize_chart_axis_ids(line_chart)
    tag_new_shapes(slide, start_index, "native_chart", component_role, layout_id=layout_id)
    return col_frame, line_frame


def cagr_annotation(slide, start_value, end_value, periods, x1, y1, x2, y2,
                    label_prefix="CAGR", size=None):
    """Draw a CAGR arrow and label. Returns the calculated CAGR."""
    if start_value <= 0 or end_value <= 0 or periods <= 0:
        raise ValueError("start_value, end_value and periods must be positive")
    cagr = (end_value / start_value) ** (1 / periods) - 1
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Cm(x1), Cm(y1), Cm(x2), Cm(y2)
    )
    connector.line.color.rgb = RGBColor.from_string(PRIMARY)
    connector.line.width = Pt(1.5)
    mid_x = (x1 + x2) / 2 - 1.2
    mid_y = (y1 + y2) / 2 - 0.45
    add_textbox(
        slide,
        f"{label_prefix} {cagr:.1%}",
        mid_x,
        mid_y,
        2.8,
        0.45,
        size=size,
        text_role=None if size is not None else "chart_label",
        bold=True,
        color=PRIMARY,
        align=PP_ALIGN.CENTER,
    )
    return cagr


def dense_table(slide, headers, rows, x, y, w, h, column_widths=None,
                number_formats=None, numeric_columns=None, highlight_rows=None,
                highlight_columns=None, total_rows=None, delta_columns=None,
                font_size=None, component_role="primary", layout_id=None,
                delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    """Render a dense, editable consulting data table.

    `number_formats` maps column index to a Python format specifier, for example
    `{1: ",.1f", 2: ".1%"}`. `delta_columns` colour positive values in primary
    blue and negative values in accent red.
    """
    start_index = len(slide.shapes)
    if not headers:
        raise ValueError("headers are required")
    if any(len(row) != len(headers) for row in rows):
        raise ValueError("every row must match header length")

    font_size = theme.type_size("table_body", delivery_mode) if font_size is None else font_size
    row_count = len(rows) + 1
    col_count = len(headers)
    frame = slide.shapes.add_table(row_count, col_count, Cm(x), Cm(y), Cm(w), Cm(h))
    table = frame.table

    if column_widths:
        if len(column_widths) != col_count:
            raise ValueError("column_widths length must match headers")
        total = sum(column_widths)
        if total <= 0:
            raise ValueError("column_widths must sum to a positive value")
        for idx, fraction in enumerate(column_widths):
            table.columns[idx].width = Cm(w * fraction / total)

    numeric_columns = set(numeric_columns or [])
    highlight_rows = set(highlight_rows or [])
    highlight_columns = set(highlight_columns or [])
    total_rows = set(total_rows or [])
    delta_columns = set(delta_columns or [])
    number_formats = number_formats or {}

    for col_idx, header in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(theme.color("primary"))
        cell.margin_left = cell.margin_right = Cm(0.08)
        cell.margin_top = cell.margin_bottom = Cm(0.03)
        tf = cell.text_frame
        tf.clear()
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT if col_idx in numeric_columns else PP_ALIGN.LEFT
        run = p.add_run()
        run.text = str(header)
        set_font(
            run,
            font_size,
            True,
            theme.color("on_primary"),
            delivery_mode=delivery_mode,
            theme=theme,
        )

    for row_idx, row in enumerate(rows, start=1):
        source_idx = row_idx - 1
        is_total = source_idx in total_rows
        for col_idx, value in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            fill = theme.color("background")
            if source_idx in highlight_rows or col_idx in highlight_columns:
                fill = theme.color("surface_emphasis")
            elif row_idx % 2 == 0:
                fill = theme.color("fill")
            if is_total:
                fill = theme.color("surface_secondary")
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(fill)
            cell.margin_left = cell.margin_right = Cm(0.08)
            cell.margin_top = cell.margin_bottom = Cm(0.02)
            tf = cell.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if col_idx in numeric_columns else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = _format_number(value, number_formats.get(col_idx))
            color = theme.color("text")
            if col_idx in delta_columns and isinstance(value, (int, float)):
                color = theme.color("positive") if value >= 0 else theme.color("negative")
                if value > 0 and not run.text.startswith("+"):
                    run.text = "+" + run.text
            set_font(
                run,
                font_size,
                is_total or source_idx in highlight_rows,
                color,
                delivery_mode=delivery_mode,
                theme=theme,
            )

    tag_new_shapes(slide, start_index, "dense_table", component_role, layout_id=layout_id)
    return frame


def benchmark_bar(slide, entities, values, highlight=None, x=1.4, y=3.0, w=14.0, h=9.0,
                  benchmark_value=None, benchmark_label="Industry average",
                  value_format=",.1f", unit="", component_role="primary", layout_id=None,
                  delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    """Draw a horizontal benchmark bar chart using native shapes."""
    start_index = len(slide.shapes)
    if not entities or len(entities) != len(values):
        raise ValueError("entities and values must be non-empty and equal length")
    if not all(isinstance(value, (int, float)) for value in values):
        raise ValueError("values must be numeric")

    max_value = max(max(values), benchmark_value if benchmark_value is not None else max(values), 0)
    min_value = min(min(values), 0)
    span = max_value - min_value or 1
    label_w = min(5.0, w * 0.30)
    plot_x = x + label_w
    plot_w = w - label_w - 1.7
    row_h = h / max(len(values), 1)
    zero_x = plot_x + (-min_value / span) * plot_w

    if benchmark_value is not None:
        bx = plot_x + ((benchmark_value - min_value) / span) * plot_w
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Cm(bx), Cm(y), Cm(bx), Cm(y + h))
        line.line.color.rgb = RGBColor.from_string(theme.color("accent"))
        line.line.width = Pt(1)
        line.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        add_textbox(slide, f"{benchmark_label}: {_format_number(benchmark_value, value_format)}{unit}",
                    max(x, bx - 2.6), y - 0.55, 5.2, 0.45, text_role="source", delivery_mode=delivery_mode,
                    bold=True, color=theme.color("accent"), align=PP_ALIGN.CENTER, theme=theme)

    highlight_index = highlight if isinstance(highlight, int) else None
    if isinstance(highlight, str) and highlight in entities:
        highlight_index = entities.index(highlight)

    for idx, (entity, value) in enumerate(zip(entities, values)):
        top = y + idx * row_h + row_h * 0.18
        bar_h = row_h * 0.54
        add_textbox(slide, entity, x, top - 0.02, label_w - 0.2, bar_h,
                    text_role="chart_label", bold=idx == highlight_index,
                    delivery_mode=delivery_mode,
                    color=theme.color("primary") if idx == highlight_index else theme.color("text"),
                    align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, theme=theme)
        value_x = plot_x + ((min(value, 0) - min_value) / span) * plot_w
        value_w = abs(value) / span * plot_w
        if value_w < 0.08:
            value_w = 0.08
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Cm(value_x), Cm(top), Cm(value_w), Cm(bar_h)
        )
        _solid(bar, theme.color("primary") if idx == highlight_index else theme.color("light_text"))
        _line(bar, None)
        label_x = value_x + value_w + 0.12 if value >= 0 else value_x - 1.5
        add_textbox(slide, f"{_format_number(value, value_format)}{unit}",
                    label_x, top - 0.02, 1.5, bar_h, text_role="chart_label", bold=True,
                    delivery_mode=delivery_mode,
                    color=theme.color("primary") if idx == highlight_index else theme.color("secondary_text"),
                    align=PP_ALIGN.LEFT if value >= 0 else PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, theme=theme)

    component = tag_new_shapes(slide, start_index, "benchmark_bar", component_role, layout_id=layout_id)
    return {"zero_x": zero_x, "benchmark_value": benchmark_value, "component_id": component.component_id}


def driver_tree(slide, root, branches=None, x=1.4, y=3.0, w=20.0, h=9.0,
                node_w=4.0, node_h=1.15, component_role="primary", layout_id=None,
                delivery_mode="pre_read", theme: DeckTheme = DEFAULT_THEME):
    """Render a quantified driver tree.

    Node schema: `{"label": str, "value": number|str, "prefix": str,
    "unit": str, "children": [node, ...]}`. `branches` is accepted for
    convenience and attached to `root` when root has no `children`.
    """
    start_index = len(slide.shapes)
    if not isinstance(root, dict):
        raise ValueError("root must be a mapping")
    root = dict(root)
    if branches is not None and not root.get("children"):
        root["children"] = branches

    nodes = []
    leaves = []

    def walk(node, depth, parent=None):
        item = {"node": node, "depth": depth, "parent": parent, "children": []}
        nodes.append(item)
        children = node.get("children") or []
        for child in children:
            child_item = walk(child, depth + 1, item)
            item["children"].append(child_item)
        if not children:
            leaves.append(item)
        return item

    root_item = walk(root, 0)
    max_depth = max(item["depth"] for item in nodes)
    if max_depth == 0:
        max_depth = 1
    leaf_gap = h / max(len(leaves), 1)
    for idx, leaf in enumerate(leaves):
        leaf["y"] = y + idx * leaf_gap + (leaf_gap - node_h) / 2

    def set_internal_y(item):
        if "y" in item:
            return item["y"]
        child_ys = [set_internal_y(child) for child in item["children"]]
        item["y"] = sum(child_ys) / len(child_ys)
        return item["y"]

    set_internal_y(root_item)
    depth_gap = (w - node_w) / max_depth

    for item in nodes:
        item["x"] = x + item["depth"] * depth_gap

    for item in nodes:
        if item["parent"] is None:
            continue
        parent = item["parent"]
        connector = slide.shapes.add_connector(
            MSO_CONNECTOR.ELBOW,
            Cm(parent["x"] + node_w), Cm(parent["y"] + node_h / 2),
            Cm(item["x"]), Cm(item["y"] + node_h / 2),
        )
        connector.line.color.rgb = RGBColor.from_string(theme.color("light_text"))
        connector.line.width = Pt(1)

    for item in nodes:
        node = item["node"]
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Cm(item["x"]), Cm(item["y"]), Cm(node_w), Cm(node_h)
        )
        is_root = item["depth"] == 0
        _solid(shape, theme.color("primary") if is_root else (theme.color("surface_emphasis") if item["children"] else theme.color("background")))
        _line(shape, theme.color("primary") if not is_root else None, 0.8)
        tf = shape.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        label_run = p.add_run()
        label_run.text = str(node.get("label", ""))
        set_font(
            label_run,
            text_role="chart_label",
            delivery_mode=delivery_mode,
            bold=True,
            color=theme.color("on_primary") if is_root else theme.color("text"),
            theme=theme,
        )
        value = node.get("value")
        if value is not None:
            p2 = tf.add_paragraph()
            p2.alignment = PP_ALIGN.CENTER
            value_run = p2.add_run()
            value_text = _format_number(value, node.get("format"))
            prefix = str(node.get("prefix", ""))
            unit = str(node.get("unit", ""))
            value_run.text = f"{prefix}{value_text}{unit}"
            set_font(
                value_run,
                text_role="chart_label",
                delivery_mode=delivery_mode,
                bold=True,
                color=theme.color("on_primary") if is_root else theme.color("primary"),
                theme=theme,
            )
    tag_new_shapes(slide, start_index, "driver_tree", component_role, layout_id=layout_id)
    return root_item


def chart_with_data_table(slide, chart_builder, table_headers, table_rows,
                          x, y, w, h, table_share=0.34, table_kwargs=None):
    """Compose a chart above a dense table using a common page region."""
    if not 0.20 <= table_share <= 0.60:
        raise ValueError("table_share must be between 0.20 and 0.60")
    gap = 0.35
    table_h = h * table_share
    chart_h = h - table_h - gap
    chart_result = chart_builder(slide, x, y, w, chart_h)
    table_result = dense_table(
        slide, table_headers, table_rows, x, y + chart_h + gap, w, table_h,
        **(table_kwargs or {})
    )
    return chart_result, table_result


def option_evaluation_table(
    slide, options, criteria, scores, x, y, w, h,
    component_role="primary", layout_id=None,
):
    start_index = len(slide.shapes)
    nr, nc = len(options), len(criteria)
    label_w = w * 0.28
    col_w = (w - label_w) / nc
    row_h = (h - 0.8) / nr
    add_textbox(slide, "Option", x, y, label_w, 0.7, text_role="table_body", bold=True, color=GRAY_2)
    for j, c in enumerate(criteria):
        add_textbox(slide, c, x + label_w + j * col_w, y, col_w, 0.7, text_role="table_body", bold=True, color=GRAY_2, align=PP_ALIGN.CENTER)
    max_by_col = [max(row[j] for row in scores) for j in range(nc)]
    for i, opt in enumerate(options):
        ry = y + 0.8 + i * row_h
        add_textbox(slide, opt, x, ry + 0.05, label_w - 0.1, row_h, text_role="table_body", bold=True)
        for j, value in enumerate(scores[i]):
            cell = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x + label_w + j * col_w), Cm(ry), Cm(col_w - 0.05), Cm(row_h - 0.05))
            best = value == max_by_col[j]
            _solid(cell, SURFACE_EMPHASIS if best else BACKGROUND)
            _line(cell, GRAY_LINE, 0.5)
            tf = cell.text_frame
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(value)
            set_font(r, text_role="table_body", bold=best, color=PRIMARY if best else GRAY_TEXT)
    tag_new_shapes(slide, start_index, "option_table", component_role, layout_id=layout_id)


def risk_matrix(slide, risks, x, y, w, h, component_role="primary", layout_id=None):
    start_index = len(slide.shapes)
    cell_w, cell_h = w / 5, h / 5
    for i in range(5):
        for j in range(5):
            sev = i + j
            fill = BACKGROUND if sev < 4 else (GRAY_FILL if sev < 6 else SURFACE_EMPHASIS)
            cell = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x + i * cell_w), Cm(y + (4 - j) * cell_h), Cm(cell_w), Cm(cell_h))
            _solid(cell, fill)
            _line(cell, GRAY_LINE, 0.5)
    add_textbox(slide, "Likelihood", x, y + h + 0.15, w, 0.45, text_role="chart_label", bold=True, color=GRAY_2, align=PP_ALIGN.CENTER)
    add_textbox(slide, "Impact", x - 0.7, y - 0.45, h, 0.45, text_role="chart_label", bold=True, color=GRAY_2)
    for name, likelihood, impact, _ in risks:
        d = 0.55
        px = x + (max(1, min(5, likelihood)) - 0.5) * cell_w - d / 2
        py = y + (5 - max(1, min(5, impact)) + 0.5) * cell_h - d / 2
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(px), Cm(py), Cm(d), Cm(d))
        _solid(dot, ACCENT if likelihood + impact >= 8 else PRIMARY)
        _line(dot, None)
        add_textbox(slide, name, px + d + 0.08, py - 0.02, 3.2, 0.45, text_role="source")
    tag_new_shapes(slide, start_index, "risk_matrix", component_role, layout_id=layout_id)


def raci_matrix(slide, activities, roles, assignments, x, y, w, h, component_role="primary", layout_id=None):
    start_index = len(slide.shapes)
    label_w = w * 0.34
    col_w = (w - label_w) / len(roles)
    row_h = (h - 0.8) / len(activities)
    add_textbox(slide, "Activity", x, y, label_w, 0.7, text_role="table_body", bold=True, color=GRAY_2)
    for j, role in enumerate(roles):
        add_textbox(slide, role, x + label_w + j * col_w, y, col_w, 0.7, text_role="table_body", bold=True, color=GRAY_2, align=PP_ALIGN.CENTER)
    for i, act in enumerate(activities):
        ry = y + 0.8 + i * row_h
        add_textbox(slide, act, x, ry + 0.05, label_w - 0.1, row_h, text_role="table_body")
        for j, role in enumerate(roles):
            val = assignments.get((act, role), "")
            cell = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x + label_w + j * col_w), Cm(ry), Cm(col_w - 0.05), Cm(row_h - 0.05))
            _solid(cell, BACKGROUND)
            _line(cell, GRAY_LINE, 0.5)
            if val:
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                r = p.add_run()
                r.text = val
                set_font(r, text_role="body", bold=True, color=PRIMARY if val in ("A", "R") else GRAY_2)
    tag_new_shapes(slide, start_index, "raci_matrix", component_role, layout_id=layout_id)
