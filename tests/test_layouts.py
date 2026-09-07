"""Tests for consulting deck layouts, visual hierarchy, and geometric boundary safety."""
from __future__ import annotations

from pathlib import Path
import sys
import pytest
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.consulting_layouts import (
    CONTENT_TOP,
    CONTENT_TOP_NO_KICKER,
    CONTENT_W,
    FOOTER_H,
    FOOTER_Y,
    KICKER_H,
    KICKER_Y,
    MARGIN_L,
    MARGIN_R,
    SLIDE_H,
    SLIDE_W,
    TITLE_H,
    TITLE_H_TWO_LINE,
    TITLE_Y,
    add_action_title,
    add_footer,
    content_top,
    cover_page,
    exec_summary_block,
    insight_rail_layout,
    section_divider,
    two_column_layout,
)
from scripts.design_tokens import (
    GRAY_2,
    PRIMARY,
    color,
    font_size,
    geometry,
    layout,
    spacing,
)
from scripts.qa_pptx import run_qa, run_text_overlap_scan, run_text_overflow_scan


def blank_deck():
    prs = Presentation()
    prs.slide_width = Cm(SLIDE_W)
    prs.slide_height = Cm(SLIDE_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    return prs, slide


# ---------------------------------------------------------------------------
# Action Title & Kicker Tests
# ---------------------------------------------------------------------------

def test_action_title_single_line_backward_compatible():
    prs, slide = blank_deck()
    title_box, kicker_box = add_action_title(slide, "18 个月内将核心系统 TCO 降低约 30%")
    assert title_box is not None
    assert kicker_box is None
    assert len(slide.shapes) == 1

    # Verify single-line title height is 1.3 cm
    assert title_box.height == Cm(TITLE_H)
    assert title_box.top == Cm(TITLE_Y)
    assert title_box.left == Cm(MARGIN_L)
    assert title_box.width == Cm(CONTENT_W)

    # Paragraph font properties
    p = title_box.text_frame.paragraphs[0]
    run = p.runs[0]
    assert run.font.bold is True
    assert str(run.font.color.rgb) == PRIMARY


def test_action_title_with_kicker_single_line_disjoint():
    prs, slide = blank_deck()
    title_box, kicker_box = add_action_title(
        slide,
        "分三波迁移可降低 TCO",
        kicker="迁移实施路径与阶段目标",
    )
    assert title_box is not None
    assert kicker_box is not None
    assert len(slide.shapes) == 2

    # Title is in [1.0, 2.3] cm
    assert title_box.top == Cm(TITLE_Y)
    assert title_box.height == Cm(TITLE_H)

    # Kicker starts at KICKER_Y (2.35 cm), completely below title bottom (2.3 cm)
    assert kicker_box.top >= Cm(TITLE_Y + TITLE_H)
    assert kicker_box.top == Cm(KICKER_Y)
    assert kicker_box.height >= Cm(0.50)

    kicker_bottom = (kicker_box.top + kicker_box.height) / 360000
    assert content_top(has_kicker=True) >= kicker_bottom + spacing("section")


def test_action_title_two_line_budget_and_disjoint_kicker():
    prs, slide = blank_deck()
    # 63-character title requiring 2 lines in 19pt font
    long_title = "分三波推进现代化迁移重构可在 18 个月内将核心系统 TCO 降低约 30%，并在第三年释放 1800 万美元的经常性运营成本"
    title_box, kicker_box = add_action_title(
        slide,
        long_title,
        kicker="阶段性效益与业务影响",
    )
    assert title_box is not None
    assert kicker_box is not None

    # Title receives two-line budget (1.85 cm)
    assert title_box.height == Cm(TITLE_H_TWO_LINE)
    title_bottom_cm = (title_box.top + title_box.height) / 360000
    assert abs(title_bottom_cm - (TITLE_Y + TITLE_H_TWO_LINE)) < 0.001

    # Kicker is displaced below two-line title with title_kicker spacing
    kicker_top_cm = kicker_box.top / 360000
    expected_kicker_y = TITLE_Y + TITLE_H_TWO_LINE + spacing("title_kicker")
    assert abs(kicker_top_cm - expected_kicker_y) < 0.001
    assert kicker_top_cm > title_bottom_cm

    # Verify content_top(has_kicker=True, two_line=True) is strictly disjoint
    safe_top = content_top(has_kicker=True, two_line=True)
    kicker_bottom_cm = (kicker_box.top + kicker_box.height) / 360000
    assert safe_top > kicker_bottom_cm

    # No text overflow findings
    overflow_findings = run_text_overflow_scan(slide, 1)
    assert overflow_findings == []


def test_action_title_with_tracker():
    prs, slide = blank_deck()
    title_box, _ = add_action_title(
        slide,
        "优先重构核心支付与账户微服务架构",
        tracker="架构现代化",
    )
    assert len(slide.shapes) == 2
    tracker_box = slide.shapes[0]
    title_box_actual = slide.shapes[1]

    # Tracker is placed on top right
    tracker_w = layout("tracker_width")
    tracker_gap = spacing("tracker_gap")
    expected_title_w = CONTENT_W - tracker_w - tracker_gap
    assert abs((title_box_actual.width / 360000) - expected_title_w) < 0.01


def test_action_title_exceeds_two_lines_fails_before_mutation():
    prs, slide = blank_deck()
    before_count = len(slide.shapes)

    # Title with ~160 chars clearly exceeding 2 lines
    oversized_title = (
        "这是一段极其漫长且完全超出咨询规范两个逻辑行上限的超长标题："
        "项目组通过对十二家同业银行进行全量深入访谈与三十项技术指标对比评估，"
        "最终得出必须立即在未来三个月内全面启动数字化架构重构以避免合规与可用性风险的重大结论。"
    )

    with pytest.raises(ValueError, match="exceeds two lines"):
        add_action_title(slide, oversized_title)

    # Mutation safety: no shape added to slide
    assert len(slide.shapes) == before_count


def test_action_title_empty_fails_before_mutation():
    prs, slide = blank_deck()
    with pytest.raises(ValueError, match="must not be empty"):
        add_action_title(slide, "   ")


def test_action_title_font_size_policy():
    prs, slide = blank_deck()
    with pytest.raises(ValueError, match="18-20 pt"):
        add_action_title(slide, "有效测试标题", size=16)

    with pytest.raises(ValueError, match="18-20 pt"):
        add_action_title(slide, "有效测试标题", size=22)


def test_content_top_combinations():
    # 1-line no kicker
    assert content_top(has_kicker=False, two_line=False) == 2.6
    # 1-line with kicker
    assert content_top(has_kicker=True, two_line=False) == 3.2
    # 2-line no kicker
    assert content_top(has_kicker=False, two_line=True) == 3.25
    # 2-line with kicker
    assert content_top(has_kicker=True, two_line=True) == pytest.approx(3.90)

    # Dynamic detection from title string
    short_title = "简明结论标题"
    assert content_top(has_kicker=False, title=short_title) == 2.6
    assert content_top(has_kicker=True, title=short_title) == 3.2

    long_title = "分三波推进现代化迁移重构可在 18 个月内将核心系统 TCO 降低约 30%，并在第三年释放 1800 万美元的经常性运营成本"
    assert content_top(has_kicker=False, title=long_title) == 3.25
    assert content_top(has_kicker=True, title=long_title) == pytest.approx(3.90)


# ---------------------------------------------------------------------------
# Footer Band Tests
# ---------------------------------------------------------------------------

def test_footer_uses_expanded_width_and_secondary_text():
    prs, slide = blank_deck()
    add_footer(slide, page_num=2, source="Illustrative portfolio baseline; Operations model")

    # 2 shapes: source and page_num
    assert len(slide.shapes) == 2
    source_box = slide.shapes[0]
    page_box = slide.shapes[1]

    # Source width should use available space up to page number gap (~30.12 cm)
    source_w_cm = source_box.width / 360000
    assert source_w_cm > 29.0
    assert abs(source_w_cm - 30.12) < 0.05

    # Check font sizes: source=8pt, page=9pt
    source_run = source_box.text_frame.paragraphs[0].runs[0]
    page_run = page_box.text_frame.paragraphs[0].runs[0]
    assert source_run.font.size.pt == 8.0
    assert page_run.font.size.pt == 9.0

    # High-contrast secondary_text (GRAY_2: 595959)
    assert str(source_run.font.color.rgb) == GRAY_2
    assert str(page_run.font.color.rgb) == GRAY_2


def test_footer_prefix_idempotence():
    prs, slide = blank_deck()

    # Case 1: Chinese prefix already present
    add_footer(slide, source="来源：IDC 中国金融云市场跟踪报告")
    assert slide.shapes[0].text_frame.text == "来源：IDC 中国金融云市场跟踪报告"

    # Case 2: English prefix already present
    prs2, slide2 = blank_deck()
    add_footer(slide2, source="Source: Gartner Cloud Migration Guide", lang="en")
    assert slide2.shapes[0].text_frame.text == "Source: Gartner Cloud Migration Guide"

    # Case 3: No prefix passed in zh
    prs3, slide3 = blank_deck()
    add_footer(slide3, source="麦肯锡金融行业数字化转型报告", lang="zh")
    assert slide3.shapes[0].text_frame.text == "来源：麦肯锡金融行业数字化转型报告"

    # Case 4: No prefix passed in en
    prs4, slide4 = blank_deck()
    add_footer(slide4, source="Industry survey results", lang="en")
    assert slide4.shapes[0].text_frame.text == "Source: Industry survey results"


def test_footer_overflow_fails_before_mutation():
    prs, slide = blank_deck()
    before_count = len(slide.shapes)

    # Extremely long source that wraps to 2+ lines
    oversized_source = (
        "中国信通院《云计算白皮书（2025年版）》；清华大学五道口金融学院《金融科技发展报告》；"
        "波士顿咨询集团《全球公司银行业务报告2025》；国家金融监督管理总局公开统计数据与十四家样本商业银行现场访谈"
        "测算底表与对标数据库记录明细汇总。"
    )

    with pytest.raises(ValueError, match="Footer source line overflows"):
        add_footer(slide, page_num=1, source=oversized_source)

    # Mutation safety: no shape added to slide
    assert len(slide.shapes) == before_count


# ---------------------------------------------------------------------------
# Executive Summary Block Tests
# ---------------------------------------------------------------------------

def test_exec_summary_dynamic_spacing_prevents_overlap():
    prs, slide = blank_deck()
    blocks = [
        ("情景分析", "核心系统单体架构老化且技术债务堆积，直接制约跨业务部门新产品敏捷上线与合规监管要求。", [
            "单体系统核心代码量超 800 万行，系统平均可用率面临挑战",
            "年度基础设施与运维预算增速达 15%，超出行业中位数",
        ]),
        ("战略决策", "建议分三波推进现代化解耦与微服务迁移，优先剥离渠道交互中台与客户数据底座。", [
            "第一波（1-6月）：渠道中台与客户主数据解耦",
            "第二波（7-12月）：存贷与账户交易核心微服务化",
        ]),
    ]

    final_y = exec_summary_block(slide, blocks)
    assert final_y <= FOOTER_Y - spacing("footer_gap")

    # Run QA overlap and overflow scans
    overlap_findings = run_text_overlap_scan(slide, 1)
    overflow_findings = run_text_overflow_scan(slide, 1)
    assert overlap_findings == []
    assert overflow_findings == []


def test_exec_summary_overflow_fails_before_mutation():
    prs, slide = blank_deck()
    before_count = len(slide.shapes)

    # 6 large blocks with extensive text that will exceed vertical budget
    heavy_blocks = [
        (f"板块 {i}", "这是一段较为详细的业务情景与决策依据说明，用于全面阐述业务影响和组织落地挑战。", [
            "细分关键指标测算点一：基线与目标差距评估",
            "细分关键指标测算点二：资源投入与回收期模拟分析",
            "细分关键指标测算点三：合规与应急回滚双轨保障预案",
        ])
        for i in range(1, 7)
    ]

    with pytest.raises(ValueError, match="exceeds available vertical budget"):
        exec_summary_block(slide, heavy_blocks)

    # Mutation safety: zero shapes added
    assert len(slide.shapes) == before_count


# ---------------------------------------------------------------------------
# Geometric Slot Helpers Tests (two_column_layout & insight_rail_layout)
# ---------------------------------------------------------------------------

def test_two_column_layout_arithmetic_closure():
    (x1, y1, w1, h1), (x2, y2, w2, h2) = two_column_layout(content_top_y=2.6, gap=0.6, ratio=0.5)

    # Left column starts at MARGIN_L
    assert abs(x1 - MARGIN_L) < 1e-4

    # Both columns have same top and height
    assert y1 == 2.6
    assert y2 == 2.6
    assert h1 == h2

    # Arithmetic closure: x1 + w1 + gap == x2
    assert abs((x1 + w1 + 0.6) - x2) < 1e-4

    # Total span covers right margin boundary exactly
    assert abs((x2 + w2) - (SLIDE_W - MARGIN_R)) < 1e-4

    # Column widths are equal for 0.5 ratio
    assert abs(w1 - w2) < 1e-4


def test_two_column_layout_asymmetric_ratio():
    (x1, y1, w1, h1), (x2, y2, w2, h2) = two_column_layout(content_top_y=3.2, gap=0.8, ratio=0.6)
    assert abs((x2 + w2) - (SLIDE_W - MARGIN_R)) < 1e-4
    assert w1 > w2
    assert abs(w1 / (w1 + w2) - 0.6) < 1e-3


def test_two_column_layout_validates_inputs():
    with pytest.raises(ValueError, match="ratio"):
        two_column_layout(ratio=0.0)
    with pytest.raises(ValueError, match="ratio"):
        two_column_layout(ratio=1.0)
    with pytest.raises(ValueError, match="below top boundary"):
        two_column_layout(content_top_y=18.0, bottom_y=17.0)


def test_insight_rail_layout_arithmetic_closure():
    (mx, my, mw, mh), (rx, ry, rw, rh) = insight_rail_layout(content_top_y=2.6, rail_w=8.5, gap=0.6)

    # Main exhibit starts at left margin
    assert abs(mx - MARGIN_L) < 1e-4

    # Both slots share top and height
    assert my == 2.6
    assert ry == 2.6
    assert mh == rh

    # Rail width matches input
    assert abs(rw - 8.5) < 1e-4

    # Main + gap + rail spans content width exactly
    assert abs((mx + mw + 0.6) - rx) < 1e-4
    assert abs((rx + rw) - (SLIDE_W - MARGIN_R)) < 1e-4


def test_insight_rail_layout_validates_inputs():
    with pytest.raises(ValueError, match="leave no space"):
        insight_rail_layout(content_top_y=2.6, rail_w=35.0)
    with pytest.raises(ValueError, match="below top boundary"):
        insight_rail_layout(content_top_y=18.0, bottom_y=15.0)


# ---------------------------------------------------------------------------
# Cover Page and Section Divider Tests
# ---------------------------------------------------------------------------

def test_cover_page_and_section_divider_render():
    prs, slide1 = blank_deck()
    cover_page(slide1, "银行数字化转型战略方案", "核心系统重构与投资回报测算", "示范银行", "2026-09-07")
    assert len(slide1.shapes) >= 4

    slide2 = prs.slides.add_slide(prs.slide_layouts[6])
    section_divider(slide2, 1, "现状评估与痛点量化", ["现状诊断", "实施路径", "财务测算"], current_idx=0)
    assert len(slide2.shapes) >= 5


@pytest.mark.parametrize("kwargs", [
    {"tracker": "Long navigation label " * 12},
    {"kicker": "Long explanatory subtitle " * 40},
    {"tracker": "Stage", "width": CONTENT_W},
    {"width": CONTENT_W + 1},
    {"width": float("nan")},
])
def test_all_header_inputs_are_checked_before_mutation(kwargs):
    _, slide = blank_deck()
    with pytest.raises(ValueError):
        add_action_title(slide, "A supported conclusion remains concise", **kwargs)
    assert len(slide.shapes) == 0


def test_content_top_uses_the_same_tracker_width_as_title():
    _, slide = blank_deck()
    title = "经营" * 21
    title_box, _ = add_action_title(slide, title, tracker="Analysis")
    assert title_box.height == Cm(TITLE_H_TWO_LINE)
    assert content_top(title=title, tracker="Analysis") >= (title_box.top + title_box.height) / 360000 + spacing("section")


def test_header_and_footer_do_not_depend_on_implicit_text_padding():
    _, slide = blank_deck()
    add_action_title(slide, "A supported conclusion remains concise", kicker="A short explanation")
    add_footer(slide, 2, "Source: Synthetic fixture", lang="en")
    for shape in slide.shapes:
        frame = shape.text_frame
        assert frame.margin_left == frame.margin_right == frame.margin_top == frame.margin_bottom == 0


def test_long_page_number_is_rejected_before_adding_the_source():
    _, slide = blank_deck()
    with pytest.raises(ValueError, match="Page number"):
        add_footer(slide, "Appendix reference too long", "Synthetic source")
    assert len(slide.shapes) == 0


@pytest.mark.parametrize("helper", [two_column_layout, insight_rail_layout])
@pytest.mark.parametrize("kwargs", [
    {"gap": -0.1}, {"gap": float("nan")}, {"content_top_y": float("inf")},
    {"bottom_y": FOOTER_Y}, {"left_margin": -1}, {"slide_width": float("nan")},
])
def test_slot_helpers_reject_invalid_or_overlapping_regions(helper, kwargs):
    with pytest.raises(ValueError):
        helper(**kwargs)


@pytest.mark.parametrize("rail_w", [0, -2, float("nan"), float("inf")])
def test_rail_width_must_be_positive_and_finite(rail_w):
    with pytest.raises(ValueError):
        insight_rail_layout(rail_w=rail_w)


def test_container_vertical_anchors_and_alignments():
    prs, slide = blank_deck()
    title_box, kicker_box = add_action_title(slide, "Conclusion title for alignment test", kicker="Kicker subtitle")
    add_footer(slide, 1, "Source: Verification fixture", lang="en")
    exec_summary_block(slide, [("Context", "First conclusion line for baseline verification.", ["Supporting point 1"])])

    # Header and footer text frames use TOP anchor with zero margins
    assert title_box.text_frame.vertical_anchor == MSO_ANCHOR.TOP
    assert kicker_box.text_frame.vertical_anchor == MSO_ANCHOR.TOP

    # Exec summary pill uses explicit MIDDLE vertical anchor and CENTER paragraph alignment
    # slide.shapes contains: [title, kicker, source, page_no, pill, conclusion, point]
    pill = slide.shapes[4]
    conclusion_box = slide.shapes[5]
    assert pill.text_frame.vertical_anchor == MSO_ANCHOR.MIDDLE
    assert pill.text_frame.paragraphs[0].alignment == PP_ALIGN.CENTER
    assert conclusion_box.text_frame.vertical_anchor == MSO_ANCHOR.TOP
    assert conclusion_box.text_frame.margin_top == 0



def test_summary_rejects_an_overloaded_label_before_drawing():
    _, slide = blank_deck()
    with pytest.raises(ValueError, match="capsule"):
        exec_summary_block(slide, [("An excessively long capsule label", "Short conclusion", [])])
    assert len(slide.shapes) == 0


@pytest.mark.parametrize("kwargs", [{"x": -1}, {"w": 99}, {"y": float("nan")}])
def test_summary_region_is_checked_before_drawing(kwargs):
    _, slide = blank_deck()
    with pytest.raises(ValueError):
        exec_summary_block(slide, [("Context", "Short conclusion", [])], **kwargs)
    assert len(slide.shapes) == 0
