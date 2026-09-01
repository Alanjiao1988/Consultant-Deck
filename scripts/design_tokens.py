"""Theme-backed visual tokens shared by deck rendering helpers."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_DEFAULTS = {
    "slide_size_cm": {"width": 33.87, "height": 19.05},
    "fonts": {"latin": "Arial", "east_asian": "Microsoft YaHei"},
    "colors": {"primary": "#1F3864", "accent": "#C00000", "text": "#333333",
               "secondary_text": "#595959", "light_text": "#A6A6A6",
               "line": "#D9D9D9", "fill": "#F2F2F2"},
    "typography": {
        "action_title": {"size": 19, "bold": True, "color": "#1F3864", "line_spacing": 1.0},
        "kicker": {"size": 11, "bold": False, "color": "#595959", "line_spacing": 1.0},
        "body": {"size": 11, "bold": False, "color": "#333333", "line_spacing": 1.1},
        "table_dense": {"size": 9, "bold": False, "color": "#333333", "line_spacing": 1.0},
        "chart_label": {"size": 9, "bold": False, "color": "#595959", "line_spacing": 1.0},
        "footnote": {"size": 8.5, "bold": False, "color": "#A6A6A6", "line_spacing": 1.0},
    },
    "spacing_cm": {"xs": 0.2, "s": 0.4, "m": 0.8, "l": 1.2, "xl": 2.0},
    "grid": {"columns": 12, "gutter_cm": 0.4, "content_width_cm": 31.47},
    "chart_colors": {"series": ["#1F3864", "#6C86B3", "#A6A6A6", "#A9B9D6", "#D6DEEC"],
                     "positive": "#1F3864", "negative": "#C00000", "neutral": "#595959",
                     "highlight": "#1F3864", "benchmark": "#A6A6A6"},
    "geometry_cm": {"left_margin": 1.2, "right_margin": 1.2},
}


def _merge(base, override):
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def _load():
    tokens = deepcopy(_DEFAULTS)
    try:
        data = json.loads((ROOT / "assets" / "theme.json").read_text(encoding="utf-8"))
        if isinstance(data, dict):
            _merge(tokens, data)
    except (OSError, json.JSONDecodeError):
        pass
    return tokens


TOKENS = _load()


def color(name):
    """Return a theme color as an uppercase hex string without '#'. """
    value = TOKENS.get("colors", {}).get(name, TOKENS.get("chart_colors", {}).get(name, name))
    return str(value).lstrip("#").upper()


def font_spec(role="body"):
    """Return a copy of a typography role with normalized hex color."""
    spec = dict(TOKENS["typography"].get(role, TOKENS["typography"]["body"]))
    spec["color"] = str(spec["color"]).lstrip("#").upper()
    return spec


def grid_columns(n_cols=12, start=0, span=1):
    """Return the (x, width) in cm for a span in the tokenized content grid."""
    grid = TOKENS["grid"]
    total = int(grid.get("columns", 12))
    if n_cols != total:
        total = int(n_cols)
    if not 0 <= start < total or not 1 <= span <= total - start:
        raise ValueError("grid start/span is outside the available columns")
    content_w = float(grid["content_width_cm"])
    gutter = float(grid["gutter_cm"])
    column_w = (content_w - gutter * (total - 1)) / total
    x = float(TOKENS["geometry_cm"]["left_margin"]) + start * (column_w + gutter)
    return x, span * column_w + (span - 1) * gutter
