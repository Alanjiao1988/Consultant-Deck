"""Constraint-based page regions for consulting deck generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .theme import DEFAULT_THEME, DeckTheme


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def inset(self, horizontal: float = 0.0, vertical: float | None = None) -> "Rect":
        vertical = horizontal if vertical is None else vertical
        return Rect(
            self.x + horizontal,
            self.y + vertical,
            max(0.0, self.w - 2 * horizontal),
            max(0.0, self.h - 2 * vertical),
        )

    def contains(self, other: "Rect", tolerance: float = 0.0) -> bool:
        return (
            other.x >= self.x - tolerance
            and other.y >= self.y - tolerance
            and other.right <= self.right + tolerance
            and other.bottom <= self.bottom + tolerance
        )


@dataclass(frozen=True)
class LayoutSpec:
    layout_id: str
    regions: dict[str, Rect]
    allowed_primary_kinds: tuple[str, ...]
    description: str

    def region(self, name: str) -> Rect:
        if name not in self.regions:
            raise KeyError(f"Layout '{self.layout_id}' has no region '{name}'")
        return self.regions[name]


class Grid:
    def __init__(self, theme: DeckTheme = DEFAULT_THEME):
        cfg = theme.grid
        self.theme = theme
        self.columns = int(cfg["columns"])
        self.gutter = float(cfg["gutter_cm"])
        self.left = float(cfg["left_margin_cm"])
        self.right = float(cfg["right_margin_cm"])
        self.content_width = theme.slide_width_cm - self.left - self.right
        self.column_width = (self.content_width - self.gutter * (self.columns - 1)) / self.columns

    def span(self, start: int, count: int, y: float, h: float) -> Rect:
        if start < 0 or count < 1 or start + count > self.columns:
            raise ValueError(f"Invalid grid span start={start}, count={count}, columns={self.columns}")
        x = self.left + start * (self.column_width + self.gutter)
        w = count * self.column_width + (count - 1) * self.gutter
        return Rect(x, y, w, h)


class LayoutEngine:
    def __init__(self, theme: DeckTheme = DEFAULT_THEME, delivery_mode: str | None = None):
        self.theme = theme
        self.delivery_mode = theme.normalize_delivery_mode(delivery_mode)
        self.grid = Grid(theme)

    def _base_regions(self, has_kicker: bool = False) -> tuple[dict[str, Rect], float, float]:
        cfg = self.theme.grid
        content_top = float(cfg["content_top_cm"] if has_kicker else cfg["content_top_no_kicker_cm"])
        content_bottom = float(cfg["footer_y_cm"]) - float(cfg["min_component_gap_cm"])
        regions = {
            "title": self.grid.span(0, self.grid.columns, float(cfg["title_y_cm"]), float(cfg["title_h_cm"])),
            "kicker": self.grid.span(0, self.grid.columns, float(cfg["kicker_y_cm"]), float(cfg["kicker_h_cm"])),
            "footer": self.grid.span(0, self.grid.columns, float(cfg["footer_y_cm"]), float(cfg["footer_h_cm"])),
        }
        return regions, content_top, content_bottom

    def get(self, layout_id: str, has_kicker: bool = False) -> LayoutSpec:
        regions, top, bottom = self._base_regions(has_kicker)
        height = bottom - top

        if layout_id in {"full_exhibit", "table_focus", "roadmap", "architecture", "appendix_table"}:
            regions["primary"] = self.grid.span(0, 12, top, height)
        elif layout_id in {"chart_rail", "matrix_insights", "hero_metric"}:
            regions["primary"] = self.grid.span(0, 8, top, height)
            regions["insight"] = self.grid.span(8, 4, top, height)
        elif layout_id == "comparison_split":
            regions["primary"] = self.grid.span(0, 6, top, height)
            regions["secondary"] = self.grid.span(6, 6, top, height)
        elif layout_id == "decision_close":
            regions["primary"] = self.grid.span(0, 9, top, height)
            regions["decision"] = self.grid.span(9, 3, top, height)
        elif layout_id == "cover":
            regions["primary"] = Rect(self.grid.left, 5.8, self.grid.content_width, 6.5)
        else:
            valid = ", ".join(self.available_layouts())
            raise KeyError(f"Unknown layout_id '{layout_id}'; expected one of: {valid}")

        allowed = {
            "full_exhibit": ("native_chart", "dense_table", "benchmark_bar", "driver_tree", "waterfall", "radial_cycle", "qualitative_map"),
            "table_focus": ("dense_table", "option_table", "scenario_table", "raci_matrix"),
            "roadmap": ("dense_table", "roadmap"),
            "architecture": ("architecture", "driver_tree", "radial_cycle"),
            "appendix_table": ("dense_table", "source_table"),
            "chart_rail": ("native_chart", "benchmark_bar", "waterfall"),
            "matrix_insights": ("matrix_2x2", "risk_matrix", "option_table"),
            "hero_metric": ("native_chart", "benchmark_bar", "hero_metric"),
            "comparison_split": ("native_chart", "dense_table", "benchmark_bar", "comparison"),
            "decision_close": ("dense_table", "decision_summary", "native_chart"),
            "cover": ("cover",),
        }[layout_id]
        descriptions = {
            "full_exhibit": "One dominant analytical exhibit across the content canvas.",
            "table_focus": "A decision table is the page's dominant proof.",
            "roadmap": "A quantified delivery sequence occupies the full content canvas.",
            "architecture": "A layered or relational architecture is the primary analytical object.",
            "appendix_table": "Detailed auditable backup table.",
            "chart_rail": "Primary chart with a compact implication rail.",
            "matrix_insights": "Matrix or risk exhibit with a right-side interpretation rail.",
            "hero_metric": "One dominant metric and supporting evidence with an insight rail.",
            "comparison_split": "Two balanced evidence regions for an explicit comparison.",
            "decision_close": "Synthesis plus a bounded decision or next-action region.",
            "cover": "Minimal title page.",
        }
        return LayoutSpec(layout_id, regions, allowed, descriptions[layout_id])

    @staticmethod
    def available_layouts() -> tuple[str, ...]:
        return (
            "cover",
            "full_exhibit",
            "chart_rail",
            "table_focus",
            "comparison_split",
            "matrix_insights",
            "roadmap",
            "architecture",
            "hero_metric",
            "decision_close",
            "appendix_table",
        )


def repeated_core_layout_runs(layout_ids: Iterable[str], maximum: int) -> list[tuple[str, int, int]]:
    """Return layout runs longer than the configured maximum.

    Each result is ``(layout_id, start_position, length)`` using one-based
    positions in the supplied core-page sequence.
    """
    results: list[tuple[str, int, int]] = []
    current: str | None = None
    start = 0
    length = 0
    for position, layout_id in enumerate(layout_ids, start=1):
        if layout_id == current:
            length += 1
        else:
            if current is not None and length > maximum:
                results.append((current, start, length))
            current = layout_id
            start = position
            length = 1
    if current is not None and length > maximum:
        results.append((current, start, length))
    return results
