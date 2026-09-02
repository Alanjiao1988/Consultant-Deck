"""Reusable consulting deck layouts."""
import re
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from .consulting_shapes import PRIMARY, GRAY_TEXT, GRAY_2, GRAY_3, GRAY_LINE, GRAY_FILL, set_font, add_textbox, _solid, _line

SLIDE_W = 33.87
SLIDE_H = 19.05
MARGIN_L = 1.2
MARGIN_R = 1.2
CONTENT_W = SLIDE_W - MARGIN_L - MARGIN_R
TITLE_Y = 1.0
TITLE_H = 1.45
KICKER_Y = 2.35
CONTENT_TOP = 3.2
CONTENT_TOP_NO_KICKER = 2.6
FOOTER_Y = 18.15


def add_action_title(slide, title, kicker=None, size=19):
    title_box = add_textbox(slide, title, MARGIN_L, TITLE_Y, CONTENT_W - 0.5, TITLE_H, size=size, bold=True, color=PRIMARY)
    kicker_box = None
    if kicker:
        kicker_box = add_textbox(slide, kicker, MARGIN_L, KICKER_Y, CONTENT_W - 0.5, 0.6, size=11, color=GRAY_2)
    return title_box, kicker_box


def content_top(has_kicker=False):
    return CONTENT_TOP if has_kicker else CONTENT_TOP_NO_KICKER


def add_footer(slide, page_num=None, source=None, lang=None):
    if source:
        if lang is None:
            lang = "zh" if re.search(r"[\u3400-\u9fff]", str(source)) else "en"
        prefix = "来源：" if lang == "zh" else "Source: "
        add_textbox(slide, f"{prefix}{source}", MARGIN_L, FOOTER_Y, 24, 0.5, size=8, color=GRAY_3)
    if page_num is not None:
        add_textbox(slide, str(page_num), SLIDE_W - 2.2, FOOTER_Y, 1.0, 0.5, size=9, align=PP_ALIGN.RIGHT, color=GRAY_3)


def cover_page(slide, title, subtitle=None, client=None, date_str=None):
    add_textbox(slide, title, MARGIN_L, 6.5, CONTENT_W, 2.5, size=30, bold=True, color=PRIMARY)
    if subtitle:
        add_textbox(slide, subtitle, MARGIN_L, 9.2, CONTENT_W, 1.0, size=14, color=GRAY_2)
    line = slide.shapes.add_connector(1, Cm(MARGIN_L), Cm(15.8), Cm(MARGIN_L + 8), Cm(15.8))
    line.line.color.rgb = RGBColor.from_string(PRIMARY)
    line.line.width = Pt(1.5)
    meta = " | ".join(x for x in [client, date_str] if x)
    if meta:
        add_textbox(slide, meta, MARGIN_L, 16.1, CONTENT_W, 0.6, size=11, color=GRAY_2)


def section_divider(slide, section_num, section_title, sections=None, current_idx=None):
    add_textbox(slide, f"{section_num:02d}", MARGIN_L, 6.0, 6, 3, size=54, bold=True, color=PRIMARY)
    add_textbox(slide, section_title, MARGIN_L, 9.6, CONTENT_W - 4, 2, size=22, bold=True, color=GRAY_TEXT)
    if sections:
        y = 13.0
        for i, item in enumerate(sections):
            cur = current_idx is not None and i == current_idx
            add_textbox(slide, f"{i + 1:02d}  {item}", MARGIN_L, y, 14, 0.7, size=11, bold=cur, color=PRIMARY if cur else GRAY_3)
            y += 0.75


def exec_summary_block(slide, blocks, x=None, y=None, w=None):
    x = MARGIN_L if x is None else x
    y = CONTENT_TOP_NO_KICKER if y is None else y
    w = CONTENT_W if w is None else w
    label_w = 3.2
    for label, conclusion, points in blocks:
        pill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(label_w), Cm(0.7))
        _solid(pill, GRAY_FILL)
        _line(pill, None)
        ptf = pill.text_frame
        ptf.margin_left = ptf.margin_right = ptf.margin_top = ptf.margin_bottom = 0
        p = ptf.paragraphs[0]
        r = p.add_run(); r.text = label
        set_font(r, 10, True, PRIMARY)
        add_textbox(slide, conclusion, x + label_w + 0.4, y, w - label_w - 0.4, 0.8, size=12, bold=True)
        y += 0.85
        for point in points:
            add_textbox(slide, f"– {point}", x + label_w + 0.4, y, w - label_w - 0.4, 0.6, size=10.5, color=GRAY_2)
            y += 0.62
        y += 0.5
    return y


def two_column_split(left_w_ratio=0.6, gap=0.8, x=None, y=None, w=None, h=None):
    """Calculate bounding boxes for a standard two-column split layout.

    Returns ((left_x, y, left_w, h), (right_x, y, right_w, h)).
    """
    total_x = MARGIN_L if x is None else x
    total_y = CONTENT_TOP if y is None else y
    total_w = CONTENT_W if w is None else w
    total_h = (FOOTER_Y - total_y - 0.4) if h is None else h

    left_w = (total_w - gap) * left_w_ratio
    right_w = total_w - gap - left_w
    right_x = total_x + left_w + gap

    return (
        (total_x, total_y, left_w, total_h),
        (right_x, total_y, right_w, total_h),
    )


def three_column_cards(slide, cards, x=None, y=None, w=None, h=None):
    """Render 3 structured consulting cards side by side with consistent hierarchy.

    cards: list of dicts with keys: 'title', 'subtitle' (opt), 'points' (list),
           'highlight' (bool, opt), 'tag' (opt).
    """
    return multi_column_cards(slide, cards, column_count=3, x=x, y=y, w=w, h=h)


def four_column_cards(slide, cards, x=None, y=None, w=None, h=None):
    """Render 4 structured consulting cards side by side."""
    return multi_column_cards(slide, cards, column_count=4, x=x, y=y, w=w, h=h)


def multi_column_cards(slide, cards, column_count=3, x=None, y=None, w=None, h=None):
    """Render a generic grid of structured consulting cards."""
    total_x = MARGIN_L if x is None else x
    total_y = CONTENT_TOP if y is None else y
    total_w = CONTENT_W if w is None else w
    total_h = (FOOTER_Y - total_y - 0.4) if h is None else h

    gap = 0.5 if column_count <= 3 else 0.38
    card_w = (total_w - gap * (column_count - 1)) / column_count

    for i, card_data in enumerate(cards[:column_count]):
        cx = total_x + i * (card_w + gap)
        is_highlight = card_data.get("highlight", False)

        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(cx), Cm(total_y), Cm(card_w), Cm(total_h))
        card.adjustments[0] = 0.05
        _solid(card, "D6DEEC" if is_highlight else GRAY_FILL)
        _line(card, PRIMARY if is_highlight else GRAY_LINE, 1.0 if is_highlight else 0.6)

        strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(cx + 0.05), Cm(total_y + 0.02), Cm(card_w - 0.1), Cm(0.12))
        _solid(strip, PRIMARY if is_highlight else "6C86B3")
        _line(strip, None)

        cur_y = total_y + 0.35
        tag = card_data.get("tag")
        if tag:
            tag_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(cx + 0.3), Cm(cur_y), Cm(max(1.8, len(tag) * 0.22 + 0.4)), Cm(0.48))
            tag_box.adjustments[0] = 0.5
            _solid(tag_box, PRIMARY if is_highlight else "FFFFFF")
            _line(tag_box, PRIMARY if not is_highlight else None, 0.5)
            t_tf = tag_box.text_frame
            t_tf.margin_left = t_tf.margin_right = t_tf.margin_top = t_tf.margin_bottom = 0
            tp = t_tf.paragraphs[0]
            tp.alignment = PP_ALIGN.CENTER
            tr = tp.add_run(); tr.text = str(tag)
            set_font(tr, 8.0, True, "FFFFFF" if is_highlight else PRIMARY)
            cur_y += 0.62

        title = card_data.get("title", "")
        add_textbox(slide, title, cx + 0.3, cur_y, card_w - 0.6, 0.55, size=11, bold=True, color=PRIMARY if is_highlight else GRAY_TEXT)
        cur_y += 0.65

        subtitle = card_data.get("subtitle")
        if subtitle:
            add_textbox(slide, subtitle, cx + 0.3, cur_y, card_w - 0.6, 0.45, size=9.0, bold=False, color=GRAY_2)
            cur_y += 0.55

        points = card_data.get("points", [])
        for pt in points:
            add_textbox(slide, f"• {pt}", cx + 0.3, cur_y, card_w - 0.6, 0.5, size=8.8, color=GRAY_2)
            cur_y += 0.52


def before_after_split(slide, before_items, after_items, x=None, y=None, w=None, h=None,
                       before_title="Current State (As-Is)", after_title="Target State (To-Be)",
                       transition_label="Key Shift"):
    """Render a Before vs After transformation comparison exhibit."""
    total_x = MARGIN_L if x is None else x
    total_y = CONTENT_TOP if y is None else y
    total_w = CONTENT_W if w is None else w
    total_h = (FOOTER_Y - total_y - 0.4) if h is None else h

    arrow_w = 2.2
    side_w = (total_w - arrow_w - 0.8) / 2
    left_x = total_x
    right_x = left_x + side_w + arrow_w + 0.8
    arrow_x = left_x + side_w + 0.4

    left_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(left_x), Cm(total_y), Cm(side_w), Cm(total_h))
    left_card.adjustments[0] = 0.05
    _solid(left_card, GRAY_FILL)
    _line(left_card, GRAY_LINE, 0.6)

    add_textbox(slide, before_title, left_x + 0.4, total_y + 0.35, side_w - 0.8, 0.6, size=11, bold=True, color=GRAY_2)
    cy = total_y + 1.1
    for item in before_items:
        add_textbox(slide, f"– {item}", left_x + 0.4, cy, side_w - 0.8, 0.55, size=9.2, color=GRAY_TEXT)
        cy += 0.62

    mid_y = total_y + total_h / 2 - 0.7
    add_textbox(slide, "➔", arrow_x, mid_y, arrow_w, 0.85, size=18, bold=True, color=PRIMARY, align=PP_ALIGN.CENTER)
    if transition_label:
        add_textbox(slide, transition_label, arrow_x, mid_y + 0.90, arrow_w, 0.55, size=8.5, bold=True, color=PRIMARY, align=PP_ALIGN.CENTER)

    right_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(right_x), Cm(total_y), Cm(side_w), Cm(total_h))
    right_card.adjustments[0] = 0.05
    _solid(right_card, "D6DEEC")
    _line(right_card, PRIMARY, 1.0)

    add_textbox(slide, after_title, right_x + 0.4, total_y + 0.35, side_w - 0.8, 0.6, size=11, bold=True, color=PRIMARY)
    cy = total_y + 1.1
    for item in after_items:
        add_textbox(slide, f"✔ {item}", right_x + 0.4, cy, side_w - 0.8, 0.55, size=9.2, bold=True, color=PRIMARY)
        cy += 0.62


def key_takeaway_banner(slide, text, title="So-What / Key Implication", x=None, y=15.6, w=None, h=2.0):
    """Render a full-width callout container anchored at the bottom of the page."""
    total_x = MARGIN_L if x is None else x
    total_w = CONTENT_W if w is None else w
    from .consulting_shapes import callout_box
    return callout_box(slide, text, total_x, y, total_w, h, title=title, accent_color=PRIMARY, bg_color="F4F6F9")


def section_tracker(slide, sections, current_idx, x=None, y=0.45, w=None):
    """Render a subtle horizontal breadcrumb tracker at the top of the slide."""
    total_x = MARGIN_L if x is None else x
    total_w = CONTENT_W if w is None else w
    n = len(sections)
    if n == 0:
        return
    step_w = total_w / n
    for i, sec in enumerate(sections):
        is_cur = i == current_idx
        sx = total_x + i * step_w
        num_str = f"{i + 1:02d}"
        label = f"{num_str} {sec}"
        add_textbox(
            slide,
            label,
            sx,
            y,
            step_w - 0.2,
            0.45,
            size=8.5,
            bold=is_cur,
            color=PRIMARY if is_cur else GRAY_3,
        )
