"""Validated shared presentation tokens; invalid configuration fails explicitly."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
from typing import Any

DEFAULT_THEME = Path(__file__).resolve().parents[1] / "assets" / "theme.json"
FONT_LIMITS = {
    "action_title": (18, 20),
    "body": (10.5, 12),
    "body_small": (10.5, 12),
    "conclusion": (10.5, 12),
    "capsule": (9, 10),
    "table": (8.5, 9.5),
    "chart_label": (9, 10),
    "source": (8, 8),
    "page_number": (9, 9),
}
REQUIRED_NUMBERS = {
    "slide_size_cm": ("width", "height"),
    "geometry_cm": ("left_margin", "right_margin", "top_margin", "bottom_margin", "title_y", "content_top", "footer_y"),
    "spacing_cm": ("column", "block", "section", "text_padding", "node_padding", "node_gap", "title_kicker", "footer_gap", "tracker_gap"),
    "layout_cm": ("title_height", "title_height_two_line", "kicker_y", "kicker_height", "content_top_no_kicker", "footer_height", "page_number_width", "tracker_width"),
    "font_sizes_pt": tuple(FONT_LIMITS),
}


def _positive_number(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"Theme token {name} must be a positive finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"Theme token {name} must be finite") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"Theme token {name} must be a positive finite number")
    return number


def load_theme(path: str | Path | None = None) -> dict[str, Any]:
    theme_path = Path(path) if path is not None else DEFAULT_THEME
    payload = json.loads(theme_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Theme must be a JSON mapping")
    for section, fields in REQUIRED_NUMBERS.items():
        values = payload.get(section)
        if not isinstance(values, dict):
            raise ValueError(f"Theme needs a {section} mapping")
        for field in fields:
            values[field] = _positive_number(values.get(field), f"{section}.{field}")
    fonts = payload.get("fonts")
    if not isinstance(fonts, dict) or fonts.get("latin") != "Arial" or fonts.get("east_asian") != "Microsoft YaHei":
        raise ValueError("Theme fonts must be Arial and Microsoft YaHei")
    colors = payload.get("colors")
    if not isinstance(colors, dict):
        raise ValueError("Theme needs a colors mapping")
    for role in ("primary", "accent", "text", "secondary_text", "light_text", "line", "fill", "background"):
        value = colors.get(role)
        if not isinstance(value, str) or not re.fullmatch(r"#?[0-9A-Fa-f]{6}", value):
            raise ValueError(f"Theme color {role} must be a six-digit RGB value")
    for role, (minimum, maximum) in FONT_LIMITS.items():
        size = payload["font_sizes_pt"][role]
        if not minimum <= size <= maximum:
            raise ValueError(f"Theme font role {role} must stay within {minimum}-{maximum} pt")
    width, height = payload["slide_size_cm"]["width"], payload["slide_size_cm"]["height"]
    geometry_values, layout_values = payload["geometry_cm"], payload["layout_cm"]
    if geometry_values["left_margin"] + geometry_values["right_margin"] >= width:
        raise ValueError("Theme horizontal margins leave no content area")
    if not geometry_values["title_y"] < geometry_values["content_top"] < geometry_values["footer_y"] < height:
        raise ValueError("Theme title, content and footer bands must be ordered inside the slide")
    if geometry_values["footer_y"] + layout_values["footer_height"] > height:
        raise ValueError("Theme footer extends outside the slide")
    if layout_values["title_height_two_line"] < layout_values["title_height"]:
        raise ValueError("Two-line title band must not be shorter than the single-line band")
    if layout_values["kicker_y"] < geometry_values["title_y"] + layout_values["title_height"]:
        raise ValueError("Theme single-line title and kicker bands overlap")
    if layout_values["kicker_y"] + layout_values["kicker_height"] > geometry_values["content_top"]:
        raise ValueError("Theme single-line kicker intrudes into the content band")
    return payload


_THEME = load_theme()


def color(role: str) -> str:
    return _THEME["colors"][role].lstrip("#").upper()


def font_size(role: str) -> float:
    return _THEME["font_sizes_pt"][role]


def geometry(name: str) -> float:
    return _THEME["geometry_cm"][name]


def spacing(name: str) -> float:
    return _THEME["spacing_cm"][name]


def layout(name: str) -> float:
    return _THEME["layout_cm"][name]


SLIDE_W = _THEME["slide_size_cm"]["width"]
SLIDE_H = _THEME["slide_size_cm"]["height"]
FONT_LATIN = _THEME["fonts"]["latin"]
FONT_EAST_ASIAN = _THEME["fonts"]["east_asian"]
PRIMARY = color("primary")
ACCENT = color("accent")
GRAY_TEXT = color("text")
GRAY_2 = color("secondary_text")
GRAY_3 = color("light_text")
GRAY_LINE = color("line")
GRAY_FILL = color("fill")
WHITE = color("background")
