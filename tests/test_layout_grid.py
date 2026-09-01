from pptx import Presentation
from pptx.util import Cm

from scripts.consulting_layouts import SLIDE_H, SLIDE_W, grid_w, grid_x, insight_rail, two_column


def _slide():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Cm(SLIDE_W), Cm(SLIDE_H)
    return prs.slides.add_slide(prs.slide_layouts[6])


def test_two_column_uses_full_grid_width():
    left, right = two_column(_slide(), left_span=8)
    assert left[0] == grid_x(0)
    assert left[2] == grid_w(8)
    assert right[0] == grid_x(8)
    assert right[2] == grid_w(4)


def test_insight_rail_requires_two_to_four_annotations():
    try:
        insight_rail(_slide(), ["one"], (1, 3, 5, 5))
    except ValueError:
        return
    raise AssertionError("Expected insight count validation")
