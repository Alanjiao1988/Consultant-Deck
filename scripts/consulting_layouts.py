"""Reusable consulting deck layouts with rigorous geometric hierarchy and overflow safety."""
from __future__ import annotations

import math
import re
from typing import Any, Sequence

from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Cm, Pt

from .consulting_shapes import (
    _line,
    _solid,
    add_textbox,
    set_font,
)
from .design_tokens import (
    ACCENT,
    GRAY_2,
    GRAY_3,
    GRAY_FILL,
    GRAY_TEXT,
    PRIMARY,
    SLIDE_H,
    SLIDE_W,
    color,
    font_size,
    geometry,
    layout,
    spacing,
)
from .text_metrics import text_height_cm, text_line_count

MARGIN_L = geometry("left_margin")
MARGIN_R = geometry("right_margin")
CONTENT_W = SLIDE_W - MARGIN_L - MARGIN_R
TITLE_Y = geometry("title_y")
TITLE_H = layout("title_height")
TITLE_H_TWO_LINE = layout("title_height_two_line")
KICKER_Y = layout("kicker_y")
KICKER_H = layout("kicker_height")
CONTENT_TOP = geometry("content_top")
CONTENT_TOP_NO_KICKER = layout("content_top_no_kicker")
FOOTER_Y = geometry("footer_y")
FOOTER_H = layout("footer_height")


def _finite_number(value: Any, name: str, *, minimum: float = 0.0) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number < minimum:
        raise ValueError(f"{name} must be finite and at least {minimum}")
    return number


def _title_width(width: float | None, has_tracker: bool) -> float:
    maximum = CONTENT_W - layout("tracker_width") - spacing("tracker_gap") if has_tracker else CONTENT_W
    resolved = maximum if width is None else _finite_number(width, "Title width")
    if resolved <= 0 or resolved > maximum:
        raise ValueError(f"Title width must be positive and at most {maximum:.2f} cm")
    return resolved


def _layout_textbox(slide, text, x, y, w, h, *, size, bold=False, color=GRAY_TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = add_textbox(slide, text, x, y, w, h, size=size, bold=bold, color=color, align=align, anchor=anchor)
    frame = box.text_frame
    frame.text = text
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for paragraph in frame.paragraphs:
        paragraph.alignment = align
        paragraph.line_spacing = 1.22
        paragraph.space_before = paragraph.space_after = Pt(0)
        for run in paragraph.runs:
            set_font(run, size, bold, color)
    return box


def add_action_title(
    slide: Any,
    title: str,
    kicker: str | None = None,
    size: float = font_size("action_title"),
    tracker: str | None = None,
    reserve_tracker_space: bool = False,
    width: float | None = None,
) -> tuple[Any, Any | None]:
    """Add a structured action title and optional kicker/tracker.

    Enforces 18-20pt font limits, budgets 1-2 lines without silent truncation,
    and positions kickers without colliding into multi-line titles.
    """
    if not title or not str(title).strip():
        raise ValueError("Action title must not be empty")

    title_text = str(title).strip()
    size_num = _finite_number(size, "Action title font size")
    if not (18.0 <= size_num <= 20.0):
        raise ValueError(f"Action title font size must stay within 18-20 pt (got {size_num} pt)")

    tracker_w = layout("tracker_width")

    tracker_text = str(tracker).strip() if tracker is not None else ""
    kicker_text = str(kicker).strip() if kicker is not None else ""
    usable_w = _title_width(width, bool(tracker_text) or reserve_tracker_space)

    lines = text_line_count(title_text, usable_w, size_num)
    if lines > 2:
        raise ValueError(
            f"Action title exceeds two lines ({lines} lines estimated for text: {title_text!r}); "
            "shorten title or split slide"
        )

    title_h = TITLE_H_TWO_LINE if lines == 2 else TITLE_H
    if text_height_cm(title_text, usable_w, size_num) > title_h:
        raise ValueError("Action title does not fit the configured title band")
    if tracker_text and text_line_count(tracker_text, tracker_w, font_size("capsule")) > 1:
        raise ValueError("Tracker exceeds its single-line band; shorten the navigation label")
    if kicker_text and (text_line_count(kicker_text, usable_w, font_size("body")) > 1
                        or text_height_cm(kicker_text, usable_w, font_size("body")) > KICKER_H):
        raise ValueError("Kicker exceeds its single-line band; move detail to the slide body")

    if tracker_text:
        tracker_x = SLIDE_W - MARGIN_R - tracker_w
        _layout_textbox(
            slide,
            tracker_text,
            tracker_x,
            TITLE_Y,
            tracker_w,
            FOOTER_H,
            size=font_size("capsule"),
            bold=True,
            color=GRAY_2,
            align=PP_ALIGN.RIGHT,
        )

    title_box = _layout_textbox(
        slide,
        title_text,
        MARGIN_L,
        TITLE_Y,
        usable_w,
        title_h,
        size=size_num,
        bold=True,
        color=PRIMARY,
    )

    kicker_box = None
    if kicker_text:
        if lines == 2:
            kicker_y = TITLE_Y + title_h + spacing("title_kicker")
        else:
            kicker_y = KICKER_Y
        kicker_box = _layout_textbox(
            slide,
            kicker_text,
            MARGIN_L,
            kicker_y,
            usable_w,
            KICKER_H,
            size=font_size("body"),
            color=GRAY_2,
        )

    return title_box, kicker_box


def content_top(
    has_kicker: bool = False,
    two_line: bool = False,
    title: str | None = None,
    size: float = font_size("action_title"),
    usable_width: float | None = None,
    tracker: str | None = None,
    reserve_tracker_space: bool = False,
) -> float:
    """Compute safe content starting Y coordinate.

    Ensures the content band is strictly disjoint from title and kicker bands.
    """
    if not two_line and title is not None:
        width = _title_width(usable_width, bool(tracker) or reserve_tracker_space)
        lines = text_line_count(str(title).strip(), width, _finite_number(size, "Action title font size"))
        if lines > 2:
            raise ValueError("Action title exceeds two lines")
        two_line = lines > 1

    title_bottom = TITLE_Y + (TITLE_H_TWO_LINE if two_line else TITLE_H)
    if two_line:
        if has_kicker:
            return max(CONTENT_TOP, title_bottom + spacing("title_kicker") + KICKER_H + spacing("section"))
        return max(CONTENT_TOP_NO_KICKER, title_bottom + spacing("block"))

    if has_kicker:
        return max(CONTENT_TOP, KICKER_Y + KICKER_H + spacing("section"))
    return max(CONTENT_TOP_NO_KICKER, title_bottom + spacing("section"))


def add_footer(
    slide: Any,
    page_num: int | str | None = None,
    source: str | None = None,
    lang: str = "zh",
) -> None:
    """Add standardized footer band using full width, idempotent prefix, and high-contrast text."""
    page_w = layout("page_number_width")
    page_x = SLIDE_W - MARGIN_R - page_w
    source_w = (page_x - MARGIN_L - spacing("footer_gap")) if page_num is not None else CONTENT_W

    source_text = None
    if source:
        source_clean = str(source).strip()
        if not source_clean:
            source_text = None
        elif re.match(r"^(来源[:：]|Source:\s*)", source_clean, flags=re.IGNORECASE):
            source_text = source_clean
        else:
            prefix = "来源：" if lang == "zh" else "Source: "
            source_text = f"{prefix}{source_clean}"

        lines = text_line_count(source_text, source_w, font_size("source")) if source_text else 0
        if lines > 1:
            raise ValueError(
                f"Footer source line overflows single-line capacity ({lines} lines estimated); "
                "shorten citation or move detailed methodology to notes/appendix"
            )

    if page_num is not None and text_line_count(str(page_num), page_w, font_size("page_number")) > 1:
        raise ValueError("Page number exceeds its single-line footer slot")

    if source_text:
        _layout_textbox(
            slide,
            source_text,
            MARGIN_L,
            FOOTER_Y,
            source_w,
            FOOTER_H,
            size=font_size("source"),
            color=GRAY_2,
        )

    if page_num is not None:
        _layout_textbox(
            slide,
            str(page_num),
            page_x,
            FOOTER_Y,
            page_w,
            FOOTER_H,
            size=font_size("page_number"),
            align=PP_ALIGN.RIGHT,
            color=GRAY_2,
        )


def cover_page(
    slide: Any,
    title: str,
    subtitle: str | None = None,
    client: str | None = None,
    date_str: str | None = None,
) -> None:
    """Render consulting cover page."""
    add_textbox(slide, title, MARGIN_L, 6.5, CONTENT_W, 2.5, size=30, bold=True, color=PRIMARY)
    if subtitle:
        add_textbox(slide, subtitle, MARGIN_L, 9.2, CONTENT_W, 1.0, size=14, color=GRAY_2)
    line = slide.shapes.add_connector(1, Cm(MARGIN_L), Cm(15.8), Cm(MARGIN_L + 8), Cm(15.8))
    line.line.color.rgb = RGBColor.from_string(PRIMARY)
    line.line.width = Pt(1.5)
    meta = " | ".join(x for x in [client, date_str] if x)
    if meta:
        add_textbox(slide, meta, MARGIN_L, 16.1, CONTENT_W, 0.6, size=11, color=GRAY_2)


def section_divider(
    slide: Any,
    section_num: int,
    section_title: str,
    sections: Sequence[str] | None = None,
    current_idx: int | None = None,
) -> None:
    """Render section divider page."""
    add_textbox(slide, f"{section_num:02d}", MARGIN_L, 6.0, 6, 3, size=54, bold=True, color=PRIMARY)
    add_textbox(slide, section_title, MARGIN_L, 9.6, CONTENT_W - 4, 2, size=22, bold=True, color=GRAY_TEXT)
    if sections:
        y = 13.0
        for i, item in enumerate(sections):
            cur = current_idx is not None and i == current_idx
            add_textbox(
                slide,
                f"{i + 1:02d}  {item}",
                MARGIN_L,
                y,
                14,
                0.7,
                size=11,
                bold=cur,
                color=PRIMARY if cur else GRAY_2,
            )
            y += 0.75


def exec_summary_block(
    slide: Any,
    blocks: Sequence[tuple[str, str, Sequence[str]]],
    x: float | None = None,
    y: float | None = None,
    w: float | None = None,
) -> float:
    """Render executive summary blocks with pre-budgeting and overflow rejection."""
    start_x = MARGIN_L if x is None else _finite_number(x, "Executive summary x")
    start_y = CONTENT_TOP_NO_KICKER if y is None else _finite_number(y, "Executive summary y")
    total_w = CONTENT_W if w is None else _finite_number(w, "Executive summary width")
    label_w = 3.2
    gap_label_text = spacing("block")
    text_x = start_x + label_w + gap_label_text
    text_w = total_w - label_w - gap_label_text

    if text_w <= 0:
        raise ValueError("Executive summary block width leaves no space for text")
    if start_x + total_w > SLIDE_W:
        raise ValueError("Executive summary exceeds the slide width")

    block_specs = []
    total_h = 0.0
    gap_block = spacing("block")

    for label, conclusion, points in blocks:
        label_text = str(label).strip() if label is not None else ""
        conclusion_text = str(conclusion).strip() if conclusion is not None else ""
        if not label_text or not conclusion_text:
            raise ValueError("Executive summary labels and conclusions must not be empty")
        if text_line_count(label_text, label_w - 2 * spacing("text_padding"), font_size("capsule")) > 1:
            raise ValueError("Executive summary label exceeds its single-line capsule")
        conc_h = max(0.80, text_height_cm(conclusion_text, text_w, font_size("conclusion")))
        pts_specs = []
        pts_total_h = 0.0
        for pt in points:
            pt_text = f"– {pt}"
            pt_h = max(0.60, text_height_cm(pt_text, text_w, font_size("body_small")))
            pts_specs.append((pt_text, pt_h))
            pts_total_h += pt_h + 0.02
        block_h = conc_h + 0.05 + pts_total_h
        block_specs.append((label_text, conclusion_text, conc_h, pts_specs, block_h))
        total_h += block_h + gap_block

    max_allowed_y = FOOTER_Y - spacing("footer_gap")
    if start_y + total_h > max_allowed_y:
        raise ValueError(
            f"Executive summary content exceeds available vertical budget "
            f"({start_y + total_h:.2f} cm > {max_allowed_y:.2f} cm); reduce blocks or bullet points"
        )

    current_y = start_y
    for label, conclusion, conc_h, pts_specs, _ in block_specs:
        pill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(start_x), Cm(current_y), Cm(label_w), Cm(0.7))
        _solid(pill, GRAY_FILL)
        _line(pill, None)
        pill.text_frame.auto_size = MSO_AUTO_SIZE.NONE
        pill.text_frame.margin_left = pill.text_frame.margin_right = Cm(spacing("text_padding"))
        pill.text_frame.margin_top = pill.text_frame.margin_bottom = 0
        pill.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = pill.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 1.22
        p.space_before = p.space_after = Pt(0)
        r = p.add_run()
        r.text = str(label)
        set_font(r, font_size("capsule"), True, PRIMARY)

        _layout_textbox(
            slide,
            str(conclusion),
            text_x,
            current_y,
            text_w,
            conc_h,
            size=font_size("conclusion"),
            bold=True,
            color=GRAY_TEXT,
        )

        pt_y = current_y + conc_h + 0.05
        for pt_text, pt_h in pts_specs:
            _layout_textbox(
                slide,
                pt_text,
                text_x,
                pt_y,
                text_w,
                pt_h,
                size=font_size("body_small"),
                color=GRAY_2,
            )
            pt_y += pt_h + 0.02

        current_y = pt_y + gap_block

    return current_y


def two_column_layout(
    content_top_y: float | None = None,
    gap: float | None = None,
    ratio: float = 0.5,
    bottom_y: float | None = None,
    left_margin: float | None = None,
    slide_width: float | None = None,
) -> tuple[tuple[float, float, float, float], tuple[float, float, float, float]]:
    """Compute exact, closed two-column slot coordinates: (col1, col2)."""
    top_y = CONTENT_TOP_NO_KICKER if content_top_y is None else _finite_number(content_top_y, "Content top")
    col_gap = spacing("column") if gap is None else _finite_number(gap, "Column gap")
    bot_y = (FOOTER_Y - spacing("footer_gap")) if bottom_y is None else _finite_number(bottom_y, "Content bottom")
    m_left = MARGIN_L if left_margin is None else _finite_number(left_margin, "Left margin")
    s_width = SLIDE_W if slide_width is None else _finite_number(slide_width, "Slide width")
    m_right = MARGIN_R

    if not (0.0 < _finite_number(ratio, "Column ratio") < 1.0):
        raise ValueError(f"Column ratio must be between 0 and 1 (got {ratio})")
    if bot_y <= top_y:
        raise ValueError(f"Bottom boundary ({bot_y} cm) must be below top boundary ({top_y} cm)")
    if bot_y > FOOTER_Y - spacing("footer_gap"):
        raise ValueError("Content bottom intrudes into the footer band")

    total_w = s_width - m_left - m_right
    usable_w = total_w - col_gap
    if usable_w <= 0:
        raise ValueError("Margins and gap leave no usable column width")

    w1 = usable_w * ratio
    x1 = m_left
    x2 = m_left + w1 + col_gap
    w2 = s_width - m_right - x2
    h = bot_y - top_y

    return ((x1, top_y, w1, h), (x2, top_y, w2, h))


def insight_rail_layout(
    content_top_y: float | None = None,
    rail_w: float = 8.5,
    gap: float | None = None,
    bottom_y: float | None = None,
    left_margin: float | None = None,
    slide_width: float | None = None,
) -> tuple[tuple[float, float, float, float], tuple[float, float, float, float]]:
    """Compute exact, closed main-exhibit and right insight-rail slots: (main, rail)."""
    top_y = CONTENT_TOP_NO_KICKER if content_top_y is None else _finite_number(content_top_y, "Content top")
    col_gap = spacing("column") if gap is None else _finite_number(gap, "Column gap")
    bot_y = (FOOTER_Y - spacing("footer_gap")) if bottom_y is None else _finite_number(bottom_y, "Content bottom")
    m_left = MARGIN_L if left_margin is None else _finite_number(left_margin, "Left margin")
    s_width = SLIDE_W if slide_width is None else _finite_number(slide_width, "Slide width")
    m_right = MARGIN_R
    rail_width = _finite_number(rail_w, "Rail width")
    if rail_width <= 0:
        raise ValueError("Rail width must be positive")

    if bot_y <= top_y:
        raise ValueError(f"Bottom boundary ({bot_y} cm) must be below top boundary ({top_y} cm)")
    if bot_y > FOOTER_Y - spacing("footer_gap"):
        raise ValueError("Content bottom intrudes into the footer band")

    total_w = s_width - m_left - m_right
    main_w = total_w - rail_width - col_gap
    if main_w <= 0:
        raise ValueError(f"Rail width {rail_w} cm and gap {col_gap} cm leave no space for main exhibit")

    main_x = m_left
    rail_x = s_width - m_right - rail_width
    h = bot_y - top_y

    return ((main_x, top_y, main_w, h), (rail_x, top_y, rail_width, h))
