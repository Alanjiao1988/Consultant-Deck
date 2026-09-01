from scripts import consulting_shapes as shapes
from scripts.design_tokens import TOKENS, color, font_spec, grid_columns


def test_tokens_expose_theme_backed_compatibility_aliases():
    assert color("primary") == shapes.PRIMARY
    assert font_spec("action_title")["size"] == 19
    assert TOKENS["grid"]["columns"] == 12


def test_grid_columns_returns_spans_inside_content_area():
    x, width = grid_columns(start=8, span=4)
    assert x > TOKENS["geometry_cm"]["left_margin"]
    assert round(x + width, 2) == round(TOKENS["geometry_cm"]["left_margin"] + TOKENS["grid"]["content_width_cm"], 2)
