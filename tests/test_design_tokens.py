from pathlib import Path
import json
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.design_tokens import (
    FONT_EAST_ASIAN, FONT_LATIN, PRIMARY, SLIDE_H, SLIDE_W,
    color, font_size, geometry, layout, load_theme, spacing,
)
from scripts.text_metrics import text_height_cm, text_line_count, weighted_text_width


def test_default_tokens_preserve_the_existing_theme():
    assert (SLIDE_W, SLIDE_H) == (33.87, 19.05)
    assert (FONT_LATIN, FONT_EAST_ASIAN) == ("Arial", "Microsoft YaHei")
    assert PRIMARY == "1F3864"
    assert color("background") == "FFFFFF"
    assert font_size("chart_label") == 9
    assert geometry("footer_y") + layout("footer_height") <= SLIDE_H
    assert spacing("column") > 0


@pytest.mark.parametrize("section,key,value", [
    ("colors", "primary", "red"),
    ("colors", "primary", None),
    ("fonts", "latin", "Calibri"),
    ("fonts", "east_asian", "Arial"),
    ("font_sizes_pt", "chart_label", 8.5),
    ("font_sizes_pt", "source", 7),
    ("font_sizes_pt", "body", 8),
    ("spacing_cm", "column", 0),
    ("spacing_cm", "node_gap", float("nan")),
    ("geometry_cm", "content_top", True),
    ("geometry_cm", "left_margin", 99),
    ("geometry_cm", "footer_y", 19),
    ("layout_cm", "title_height_two_line", 0.5),
])
def test_invalid_tokens_fail_explicitly(tmp_path, section, key, value):
    theme = load_theme()
    theme[section][key] = value
    path = tmp_path / "theme.json"
    path.write_text(json.dumps(theme), encoding="utf-8")
    with pytest.raises(ValueError):
        load_theme(path)


def test_missing_and_corrupt_theme_do_not_fall_back(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_theme(tmp_path / "missing.json")
    path = tmp_path / "theme.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_theme(path)
    theme = load_theme()
    del theme["font_sizes_pt"]
    path.write_text(json.dumps(theme), encoding="utf-8")
    with pytest.raises(ValueError, match="font_sizes_pt"):
        load_theme(path)


def test_shared_metrics_keep_qa_width_semantics():
    assert weighted_text_width("A 中!", 10) == pytest.approx((0.56 + 0.30 + 1 + 0.45) * 10)
    assert text_line_count("first\nsecond", 30, 19) == 2
    assert text_height_cm("first\nsecond", 30, 20) <= layout("title_height_two_line")


@pytest.mark.parametrize("width,size", [(0, 19), (float("inf"), 19), (10, 0), (10, float("nan")), (None, 19), (10, "small")])
def test_invalid_text_budget_fails(width, size):
    with pytest.raises(ValueError):
        text_line_count("Synthetic", width, size)
