"""Reusable consulting deck layouts."""
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from .consulting_shapes import PRIMARY, GRAY_TEXT, GRAY_2, GRAY_3, GRAY_FILL, set_font, add_textbox, _solid, _line
from .design_tokens import TOKENS, color, font_spec, grid_columns

SLIDE_W = 33.87
SLIDE_H = 19.05
MARGIN_L = 1.2
MARGIN_R = 1.2
CONTENT_W = SLIDE_W - MARGIN_L - MARGIN_R
TITLE_Y = 1.0
TITLE_H = 1.3
KICKER_Y = 2.35
CONTENT_TOP = 3.2
CONTENT_TOP_NO_KICKER = 2.6
FOOTER_Y = 18.15


def grid_x(col_index, span=1):
    return grid_columns(start=col_index, span=span)[0]


def grid_w(span):
    return grid_columns(start=0, span=span)[1]


def two_column(slide, has_kicker=False, left_span=8):
    """Return tokenized (x, y, w, h) rectangles for exhibit and insight rail."""
    if not 1 <= left_span < TOKENS["grid"]["columns"]:
        raise ValueError("left_span must leave at least one insight column")
    y = content_top(has_kicker)
    h = FOOTER_Y - y - TOKENS["spacing_cm"]["m"]
    return ((grid_x(0), y, grid_w(left_span), h),
            (grid_x(left_span), y, grid_w(12 - left_span), h))


def add_action_title(slide, title, kicker=None, size=None, rule=True):
    spec = font_spec("action_title")
    size = spec["size"] if size is None else size
    title_box = add_textbox(slide, title, MARGIN_L, TITLE_Y, CONTENT_W - 6.0, TITLE_H, size=size, bold=True, color=PRIMARY)
    kicker_box = None
    if kicker:
        kicker_box = add_textbox(slide, kicker, MARGIN_L, KICKER_Y, CONTENT_W - 6.0, 0.6, size=font_spec("kicker")["size"], color=GRAY_2)
    if rule:
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Cm(MARGIN_L), Cm(TITLE_Y + TITLE_H + TOKENS["spacing_cm"]["xs"]), Cm(MARGIN_L + CONTENT_W), Cm(TITLE_Y + TITLE_H + TOKENS["spacing_cm"]["xs"]))
        line.line.color.rgb = RGBColor.from_string(color("primary"))
        line.line.width = Pt(0.75)
    return title_box, kicker_box


def insight_rail(slide, insights, rect, title=None):
    """Render two to four numbered, concise insight annotations."""
    if not 2 <= len(insights) <= 4:
        raise ValueError("insight_rail requires two to four insights")
    x, y, w, h = rect
    gap = TOKENS["spacing_cm"]["s"]
    title = title or "关键洞察"
    add_textbox(slide, title, x, y, w, 0.55, size=font_spec("kicker")["size"], bold=True, color=PRIMARY)
    item_h = min((h - 0.7 - gap * (len(insights) - 1)) / len(insights), 2.1)
    for index, insight in enumerate(insights, start=1):
        takeaway, _, detail = str(insight).partition("|")
        iy = y + 0.7 + (index - 1) * (item_h + gap)
        marker = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x), Cm(iy), Cm(0.8), Cm(0.8))
        _solid(marker, PRIMARY); _line(marker, None)
        p = marker.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        run = p.add_run(); run.text = str(index); set_font(run, 8.5, True, "FFFFFF")
        add_textbox(slide, takeaway.strip(), x + 0.95, iy, w - 0.95, 0.52, size=10, bold=True, color=GRAY_TEXT)
        if detail.strip():
            add_textbox(slide, detail.strip(), x + 0.95, iy + 0.58, w - 0.95, item_h - 0.58, size=9, color=GRAY_2)


def takeaway_bar(slide, text):
    """Render the decision implication above the footer."""
    y = FOOTER_Y - 0.72
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(MARGIN_L), Cm(y), Cm(CONTENT_W), Cm(0.52))
    _solid(bar, GRAY_FILL); _line(bar, PRIMARY, 0.75)
    add_textbox(slide, text, MARGIN_L + TOKENS["spacing_cm"]["s"], y + 0.06, CONTENT_W - 2 * TOKENS["spacing_cm"]["s"], 0.38, size=font_spec("footnote")["size"], bold=True, color=PRIMARY)
    return bar


def content_top(has_kicker=False):
    return CONTENT_TOP if has_kicker else CONTENT_TOP_NO_KICKER


def add_footer(slide, page_num=None, source=None, lang="zh"):
    if source:
        prefix = "来源：" if lang == "zh" else "Source: "
        add_textbox(slide, f"{prefix}{source}", MARGIN_L, FOOTER_Y, 24, 0.5, size=font_spec("footnote")["size"], color=GRAY_3)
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
        p = pill.text_frame.paragraphs[0]
        r = p.add_run(); r.text = label
        set_font(r, 10, True, PRIMARY)
        add_textbox(slide, conclusion, x + label_w + 0.4, y, w - label_w - 0.4, 0.8, size=12, bold=True)
        y += 0.85
        for point in points:
            add_textbox(slide, f"– {point}", x + label_w + 0.4, y, w - label_w - 0.4, 0.6, size=10.5, color=GRAY_2)
            y += 0.62
        y += 0.5
    return y
