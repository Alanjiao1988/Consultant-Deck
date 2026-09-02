"""Load and validate semantic visual tokens for consulting decks."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_THEME_PATH = ROOT / "assets" / "theme.json"
DEFAULT_PROFILES_PATH = ROOT / "assets" / "visual_profiles.json"

HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
REQUIRED_TYPE_ROLES = {
    "deck_title",
    "cover_subtitle",
    "action_title",
    "section_title",
    "section_number",
    "kicker",
    "body",
    "callout",
    "table_body",
    "chart_label",
    "hero_metric",
    "source",
    "page_number",
}
REQUIRED_DELIVERY_MODES = {"pre_read", "live_pitch", "workshop"}
REQUIRED_COLOR_ROLES = {
    "background",
    "primary",
    "accent",
    "text",
    "secondary_text",
    "light_text",
    "line",
    "fill",
    "surface_emphasis",
    "surface_secondary",
    "series_secondary",
    "series_tertiary",
    "positive",
    "negative",
    "on_primary",
}


class ThemeError(ValueError):
    """Raised when a theme cannot satisfy the visual contract."""


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ThemeError(f"{label} must be a mapping")
    return value


@dataclass(frozen=True)
class DeckTheme:
    data: dict[str, Any]
    source: Path

    @property
    def name(self) -> str:
        return str(self.data["name"])

    @property
    def default_delivery_mode(self) -> str:
        return str(self.data["default_delivery_mode"])

    @property
    def slide_width_cm(self) -> float:
        return float(self.data["slide_size_cm"]["width"])

    @property
    def slide_height_cm(self) -> float:
        return float(self.data["slide_size_cm"]["height"])

    @property
    def latin_font(self) -> str:
        return str(self.data["fonts"]["latin"])

    @property
    def east_asian_font(self) -> str:
        return str(self.data["fonts"]["east_asian"])

    @property
    def grid(self) -> dict[str, Any]:
        return dict(self.data["grid"])

    def normalize_delivery_mode(self, delivery_mode: str | None = None) -> str:
        mode = str(delivery_mode or self.default_delivery_mode).strip().lower().replace("-", "_")
        if mode not in self.data["delivery_modes"]:
            valid = ", ".join(sorted(self.data["delivery_modes"]))
            raise ThemeError(f"Unknown delivery mode '{mode}'; expected one of: {valid}")
        return mode

    def type_size(self, role: str, delivery_mode: str | None = None) -> float:
        mode = self.normalize_delivery_mode(delivery_mode)
        scale = self.data["delivery_modes"][mode]["type_scale"]
        if role not in scale:
            raise ThemeError(f"Unknown type role '{role}' for delivery mode '{mode}'")
        return float(scale[role])

    def allowed_type_sizes(self, delivery_mode: str | None = None) -> set[float]:
        mode = self.normalize_delivery_mode(delivery_mode)
        return {float(value) for value in self.data["delivery_modes"][mode]["type_scale"].values()}

    def color(self, role: str, with_hash: bool = False) -> str:
        colors = self.data["colors"]
        if role not in colors:
            raise ThemeError(f"Unknown color role '{role}'")
        value = str(colors[role]).upper()
        return value if with_hash else value.lstrip("#")

    def palette(self, include_map: bool = True) -> set[str]:
        values = {str(value).upper().lstrip("#") for value in self.data["colors"].values()}
        if include_map:
            map_theme = self.data.get("map", {})
            for key in ("background", "land", "border"):
                if map_theme.get(key):
                    values.add(str(map_theme[key]).upper().lstrip("#"))
            values.update(str(value).upper().lstrip("#") for value in map_theme.get("category_palette", []))
        return values

    def max_core_cards(self, delivery_mode: str | None = None) -> int:
        mode = self.normalize_delivery_mode(delivery_mode)
        return int(self.data["delivery_modes"][mode]["max_core_cards"])


def validate_theme_data(data: dict[str, Any]) -> None:
    if int(data.get("schema_version", 0)) != 2:
        raise ThemeError("theme schema_version must be 2")
    if not str(data.get("name", "")).strip():
        raise ThemeError("theme name is required")

    slide_size = _require_mapping(data.get("slide_size_cm"), "slide_size_cm")
    for key in ("width", "height"):
        if float(slide_size.get(key, 0)) <= 0:
            raise ThemeError(f"slide_size_cm.{key} must be positive")

    fonts = _require_mapping(data.get("fonts"), "fonts")
    for key in ("latin", "east_asian"):
        if not str(fonts.get(key, "")).strip():
            raise ThemeError(f"fonts.{key} is required")

    colors = _require_mapping(data.get("colors"), "colors")
    missing_colors = REQUIRED_COLOR_ROLES - set(colors)
    if missing_colors:
        raise ThemeError(f"Missing semantic color roles: {', '.join(sorted(missing_colors))}")
    for role, value in colors.items():
        if not HEX_COLOR.fullmatch(str(value)):
            raise ThemeError(f"colors.{role} must be a six-digit hex color")
    unique_colors = {str(value).upper() for value in colors.values()}
    if len(unique_colors) > 12:
        raise ThemeError(
            f"Semantic palette contains {len(unique_colors)} unique colors; maximum is 12"
        )

    modes = _require_mapping(data.get("delivery_modes"), "delivery_modes")
    missing_modes = REQUIRED_DELIVERY_MODES - set(modes)
    if missing_modes:
        raise ThemeError(f"Missing delivery modes: {', '.join(sorted(missing_modes))}")
    if data.get("default_delivery_mode") not in modes:
        raise ThemeError("default_delivery_mode must name a configured delivery mode")
    for mode, config in modes.items():
        config = _require_mapping(config, f"delivery_modes.{mode}")
        scale = _require_mapping(config.get("type_scale"), f"delivery_modes.{mode}.type_scale")
        missing_roles = REQUIRED_TYPE_ROLES - set(scale)
        if missing_roles:
            raise ThemeError(f"Delivery mode '{mode}' is missing type roles: {', '.join(sorted(missing_roles))}")
        for role, value in scale.items():
            if float(value) <= 0:
                raise ThemeError(f"delivery_modes.{mode}.type_scale.{role} must be positive")
        unique_sizes = {float(value) for value in scale.values()}
        if len(unique_sizes) > 11:
            raise ThemeError(
                f"Delivery mode '{mode}' contains {len(unique_sizes)} unique type sizes; maximum is 11"
            )
        if int(config.get("max_core_cards", -1)) < 0:
            raise ThemeError(f"delivery_modes.{mode}.max_core_cards must be non-negative")

    grid = _require_mapping(data.get("grid"), "grid")
    if int(grid.get("columns", 0)) < 2:
        raise ThemeError("grid.columns must be at least 2")
    for key in (
        "gutter_cm",
        "left_margin_cm",
        "right_margin_cm",
        "top_margin_cm",
        "bottom_margin_cm",
        "baseline_cm",
        "title_y_cm",
        "title_h_cm",
        "kicker_y_cm",
        "kicker_h_cm",
        "content_top_cm",
        "content_top_no_kicker_cm",
        "footer_y_cm",
        "footer_h_cm",
        "min_component_gap_cm",
    ):
        if float(grid.get(key, -1)) < 0:
            raise ThemeError(f"grid.{key} must be non-negative")

    components = _require_mapping(data.get("components"), "components")
    for key in ("corner_radius_cm", "border_width_pt", "card_padding_cm", "min_text_padding_cm"):
        if float(components.get(key, -1)) < 0:
            raise ThemeError(f"components.{key} must be non-negative")

    visual_rules = _require_mapping(data.get("visual_rules"), "visual_rules")
    if int(visual_rules.get("max_consecutive_core_layouts", 0)) < 1:
        raise ThemeError("visual_rules.max_consecutive_core_layouts must be at least 1")
    allowed_raw = visual_rules.get("allow_raw_coordinates_only_in")
    if not isinstance(allowed_raw, list) or not all(isinstance(value, str) and value for value in allowed_raw):
        raise ThemeError("visual_rules.allow_raw_coordinates_only_in must be a non-empty string list")


def load_theme(path: str | Path | None = None) -> DeckTheme:
    source = Path(path) if path is not None else DEFAULT_THEME_PATH
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ThemeError("theme root must be a mapping")
    validate_theme_data(data)
    return DeckTheme(data=data, source=source)


def load_visual_profiles(path: str | Path | None = None) -> dict[str, dict[str, Any]]:
    source = Path(path) if path is not None else DEFAULT_PROFILES_PATH
    payload = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ThemeError("visual profiles schema_version must be 1")
    profiles = payload.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        raise ThemeError("visual profiles must contain a non-empty profiles mapping")
    for profile_id, profile in profiles.items():
        if not isinstance(profile_id, str) or not profile_id.strip() or not isinstance(profile, dict):
            raise ThemeError("visual profile IDs and values must be non-empty mappings")
        overrides = profile.get("token_overrides", {})
        if not isinstance(overrides, dict):
            raise ThemeError(f"visual profile '{profile_id}' token_overrides must be a mapping")
        unsupported = set(overrides) - {"colors", "components", "charts"}
        if unsupported:
            raise ThemeError(
                f"visual profile '{profile_id}' overrides unsupported token layers: {', '.join(sorted(unsupported))}"
            )
        layout_bias = profile.get("layout_bias", [])
        if not isinstance(layout_bias, list) or not all(isinstance(value, str) and value for value in layout_bias):
            raise ThemeError(f"visual profile '{profile_id}' layout_bias must be a string list")
    return profiles


def apply_visual_profile(
    theme: DeckTheme,
    profile_id: str,
    profiles_path: str | Path | None = None,
) -> DeckTheme:
    profiles = load_visual_profiles(profiles_path)
    normalized = str(profile_id or "").strip()
    if normalized not in profiles:
        valid = ", ".join(sorted(profiles))
        raise ThemeError(f"Unknown visual profile '{normalized}'; expected one of: {valid}")
    merged = deepcopy(theme.data)
    for layer, values in profiles[normalized].get("token_overrides", {}).items():
        if not isinstance(values, dict):
            raise ThemeError(f"visual profile '{normalized}' layer '{layer}' must be a mapping")
        merged.setdefault(layer, {}).update(values)
    merged["visual_profile"] = normalized
    validate_theme_data(merged)
    return DeckTheme(data=merged, source=theme.source)


DEFAULT_THEME = load_theme()
