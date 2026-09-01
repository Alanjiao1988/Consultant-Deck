from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Cm

from scripts.consulting_layouts import SLIDE_H, SLIDE_W, add_action_title, grid_w, grid_x
from scripts.consulting_shapes import add_textbox
from scripts.qa_visual import run_qa


def _deck():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Cm(SLIDE_W), Cm(SLIDE_H)
    return prs


def test_visual_qa_detects_font_grid_and_canvas_violations(tmp_path):
    prs = _deck()
    prs.slides.add_slide(prs.slide_layouts[6])
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_textbox(slide, "small", 1.8, 3, 12, 1, size=8)
    slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(1.8), Cm(5), Cm(12), Cm(1))
    add_textbox(slide, "outside", 33.5, 4, 2, 1)
    out = tmp_path / "invalid.pptx"
    prs.save(out)
    checks = {finding.check for finding in run_qa(out)}
    assert {"font_size", "grid", "bounds", "action_title"} <= checks


def test_visual_qa_accepts_tokenized_slide(tmp_path):
    prs = _deck()
    prs.slides.add_slide(prs.slide_layouts[6])  # cover is exempt from action-title check
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_action_title(slide, "A 30% reduction can fund the next operating model wave")
    add_textbox(slide, "Registered evidence and implications.", grid_x(0), 3.2, grid_w(12), 4, size=11)
    out = tmp_path / "valid.pptx"
    prs.save(out)
    assert run_qa(out) == []
