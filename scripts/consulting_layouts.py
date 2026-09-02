"""Reusable consulting deck layouts."""
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from .consulting_shapes import (
    PRIMARY,
    GRAY_TEXT,
    GRAY_2,
    GRAY_3,
    GRAY_FILL,
    set_font,
    add_textbox,
    add_textbox_in,
    _solid,
    _line,
)
from .layout_engine import LayoutEngine, Rect
from .theme import DEFAULT_THEME, DeckTheme

SLIDE_W = DEFAULT_THEME.slide_width_cm
SLIDE_H = DEFAULT_THEME.slide_height_cm
MARGIN_L = float(DEFAULT_THEME.grid["left_margin_cm"])
MARGIN_R = float(DEFAULT_THEME.grid["right_margin_cm"])
CONTENT_W = SLIDE_W - MARGIN_L - MARGIN_R
TITLE_Y = float(DEFAULT_THEME.grid["title_y_cm"])
TITLE_H = float(DEFAULT_THEME.grid["title_h_cm"])
KICKER_Y = float(DEFAULT_THEME.grid["kicker_y_cm"])
CONTENT_TOP = float(DEFAULT_THEME.grid["content_top_cm"])
CONTENT_TOP_NO_KICKER = float(DEFAULT_THEME.grid["content_top_no_kicker_cm"])
FOOTER_Y = float(DEFAULT_THEME.grid["footer_y_cm"])


def layout_regions(layout_id="full_exhibit", has_kicker=False, delivery_mode="pre_read", theme=DEFAULT_THEME):
    """Return a registered layout contract for page modules and assemblers."""
    return LayoutEngine(theme, delivery_mode).get(layout_id, has_kicker=has_kicker)


def add_action_title(
    slide,
    title,
    kicker=None,
    size=None,
    *,
    layout_id="full_exhibit",
    delivery_mode="pre_read",
    title_region: Rect | None = None,
    theme: DeckTheme = DEFAULT_THEME,
):
    spec = layout_regions(layout_id, has_kicker=bool(kicker), delivery_mode=delivery_mode, theme=theme)
    title_region = title_region or spec.region("title")
    title_box = add_textbox_in(
        slide,
        title,
        title_region,
        size=size,
        text_role=None if size is not None else "action_title",
        delivery_mode=delivery_mode,
        bold=True,
        color=theme.color("primary"),
        component_kind="title",
        component_role="action",
        component_id="action-title",
        layout_id=layout_id,
        theme=theme,
    )
    kicker_box = None
    if kicker:
        kicker_box = add_textbox_in(
            slide,
            kicker,
            spec.region("kicker"),
            text_role="kicker",
            delivery_mode=delivery_mode,
            color=theme.color("secondary_text"),
            component_kind="kicker",
            component_role="support",
            component_id="kicker",
            layout_id=layout_id,
            theme=theme,
        )
    return title_box, kicker_box


def content_top(has_kicker=False):
    return CONTENT_TOP if has_kicker else CONTENT_TOP_NO_KICKER


def add_footer(slide, page_num=None, source=None, lang="zh", delivery_mode="pre_read", theme=DEFAULT_THEME):
    margin_l = float(theme.grid["left_margin_cm"])
    footer_y = float(theme.grid["footer_y_cm"])
    if source:
        prefix = "来源：" if lang == "zh" else "Source: "
        add_textbox(
            slide,
            f"{prefix}{source}",
            margin_l,
            footer_y,
            24,
            float(theme.grid["footer_h_cm"]),
            text_role="source",
            delivery_mode=delivery_mode,
            color=theme.color("light_text"),
            component_kind="footer",
            component_role="source",
            component_id="source-line",
            theme=theme,
        )
    if page_num is not None:
        add_textbox(
            slide,
            str(page_num),
            theme.slide_width_cm - float(theme.grid["right_margin_cm"]) - 1.0,
            footer_y,
            1.0,
            float(theme.grid["footer_h_cm"]),
            text_role="page_number",
            delivery_mode=delivery_mode,
            align=PP_ALIGN.RIGHT,
            color=theme.color("light_text"),
            component_kind="footer",
            component_role="page_number",
            component_id="page-number",
            theme=theme,
        )


def cover_page(slide, title, subtitle=None, client=None, date_str=None, delivery_mode="pre_read", theme=DEFAULT_THEME):
    margin_l = float(theme.grid["left_margin_cm"])
    content_w = theme.slide_width_cm - margin_l - float(theme.grid["right_margin_cm"])
    add_textbox(
        slide, title, margin_l, 6.5, content_w, 2.5,
        text_role="deck_title", delivery_mode=delivery_mode, bold=True, color=theme.color("primary"),
        component_kind="cover", component_role="primary", component_id="cover-title", layout_id="cover", theme=theme,
    )
    if subtitle:
        add_textbox(
            slide, subtitle, margin_l, 9.2, content_w, 1.0,
            text_role="cover_subtitle", delivery_mode=delivery_mode, color=theme.color("secondary_text"),
            component_kind="cover", component_role="support", component_id="cover-subtitle", layout_id="cover", theme=theme,
        )
    line = slide.shapes.add_connector(1, Cm(margin_l), Cm(15.8), Cm(margin_l + 8), Cm(15.8))
    line.line.color.rgb = RGBColor.from_string(theme.color("primary"))
    line.line.width = Pt(1.5)
    meta = " | ".join(x for x in [client, date_str] if x)
    if meta:
        add_textbox(
            slide, meta, margin_l, 16.1, content_w, 0.6,
            text_role="kicker", delivery_mode=delivery_mode, color=theme.color("secondary_text"),
            component_kind="cover", component_role="metadata", component_id="cover-meta", layout_id="cover", theme=theme,
        )


def section_divider(slide, section_num, section_title, sections=None, current_idx=None, delivery_mode="pre_read", theme=DEFAULT_THEME):
    margin_l = float(theme.grid["left_margin_cm"])
    content_w = theme.slide_width_cm - margin_l - float(theme.grid["right_margin_cm"])
    add_textbox(
        slide, f"{section_num:02d}", margin_l, 6.0, 6, 3,
        text_role="section_number", delivery_mode=delivery_mode, bold=True, color=theme.color("primary"),
        component_kind="section_divider", component_role="number", component_id="section-number", theme=theme,
    )
    add_textbox(
        slide, section_title, margin_l, 9.6, content_w - 4, 2,
        text_role="section_title", delivery_mode=delivery_mode, bold=True, color=theme.color("text"),
        component_kind="section_divider", component_role="title", component_id="section-title", theme=theme,
    )
    if sections:
        y = 13.0
        for i, item in enumerate(sections):
            cur = current_idx is not None and i == current_idx
            add_textbox(
                slide, f"{i + 1:02d}  {item}", margin_l, y, 14, 0.7,
                text_role="kicker", delivery_mode=delivery_mode, bold=cur,
                color=theme.color("primary") if cur else theme.color("light_text"), theme=theme,
            )
            y += 0.75


def exec_summary_block(slide, blocks, x=None, y=None, w=None, delivery_mode="pre_read", theme=DEFAULT_THEME):
    margin_l = float(theme.grid["left_margin_cm"])
    x = margin_l if x is None else x
    y = float(theme.grid["content_top_no_kicker_cm"]) if y is None else y
    w = theme.slide_width_cm - margin_l - float(theme.grid["right_margin_cm"]) if w is None else w
    label_w = 3.2
    for label, conclusion, points in blocks:
        pill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(label_w), Cm(0.7))
        _solid(pill, theme.color("fill"))
        _line(pill, None)
        p = pill.text_frame.paragraphs[0]
        r = p.add_run(); r.text = label
        set_font(r, bold=True, color=theme.color("primary"), text_role="body", delivery_mode=delivery_mode, theme=theme)
        add_textbox(
            slide, conclusion, x + label_w + 0.4, y, w - label_w - 0.4, 0.8,
            text_role="callout", delivery_mode=delivery_mode, bold=True, theme=theme,
        )
        y += 0.85
        for point in points:
            add_textbox(
                slide, f"– {point}", x + label_w + 0.4, y, w - label_w - 0.4, 0.6,
                text_role="body", delivery_mode=delivery_mode, color=theme.color("secondary_text"), theme=theme,
            )
            y += 0.62
        y += 0.5
    return y
