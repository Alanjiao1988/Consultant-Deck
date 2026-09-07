"""Shared text-budget heuristics, not a substitute for PowerPoint rendering."""
from __future__ import annotations

import math
import re


def weighted_text_width(text: str, font_size_pt: float) -> float:
    units = 0.0
    for char in text:
        if char.isspace():
            units += 0.30
        elif re.match(r"[\u3400-\u9fff]", char):
            units += 1.0
        elif char.isalnum():
            units += 0.56
        else:
            units += 0.45
    return units * font_size_pt


def text_line_count(text: str, usable_width_cm: float, font_size_pt: float) -> int:
    for name, value in (("usable_width_cm", usable_width_cm), ("font_size_pt", font_size_pt)):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")
    width_pt = usable_width_cm * 72 / 2.54
    return sum(max(1, math.ceil(weighted_text_width(line, font_size_pt) / width_pt)) for line in text.split("\n"))


def text_height_cm(text: str, usable_width_cm: float, font_size_pt: float,
                   line_spacing: float = 1.22) -> float:
    if not isinstance(line_spacing, (int, float)) or isinstance(line_spacing, bool) or not math.isfinite(line_spacing) or line_spacing <= 0:
        raise ValueError("line_spacing must be positive and finite")
    return text_line_count(text, usable_width_cm, font_size_pt) * font_size_pt * line_spacing * 2.54 / 72
