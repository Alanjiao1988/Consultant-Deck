"""Restricted page-authoring facade backed by the visual layout contract."""
from __future__ import annotations

from typing import Any

from .component_meta import next_component_id, tag_shape
from .architecture_helpers import layered_architecture
from .consulting_layouts import add_action_title, add_footer
from .consulting_shapes import (
    add_textbox_in,
    benchmark_bar,
    dense_table,
    driver_tree,
    native_chart,
    radial_cycle,
    waterfall,
)
from .layout_engine import LayoutEngine, LayoutSpec, Rect
from .jurisdiction_map import categorical_jurisdiction_map
from .theme import DEFAULT_THEME, DeckTheme, apply_visual_profile


class PageCanvas:
    """Expose regions and approved components without exposing raw coordinates.

    Page modules receive this object instead of a bare python-pptx ``slide``.
    Layout/component internals may still use coordinates; page modules may not.
    """

    def __init__(
        self,
        slide: Any,
        layout_id: str,
        *,
        delivery_mode: str = "pre_read",
        has_kicker: bool = False,
        theme: DeckTheme = DEFAULT_THEME,
        visual_profile: str | None = None,
    ):
        self._slide = slide
        self.theme = apply_visual_profile(theme, visual_profile) if visual_profile else theme
        theme = self.theme
        self.delivery_mode = theme.normalize_delivery_mode(delivery_mode)
        self.layout: LayoutSpec = LayoutEngine(theme, self.delivery_mode).get(
            layout_id,
            has_kicker=has_kicker,
        )

    @property
    def layout_id(self) -> str:
        return self.layout.layout_id

    def region(self, name: str) -> Rect:
        return self.layout.region(name)

    def title(self, text: str, kicker: str | None = None):
        return add_action_title(
            self._slide,
            text,
            kicker,
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
        )

    def text(
        self,
        text: str,
        *,
        region: str = "insight",
        text_role: str = "body",
        bold: bool = False,
        color_role: str = "text",
        component_kind: str = "text",
        component_role: str = "support",
        inset_cm: float = 0.0,
    ):
        target = self.region(region).inset(inset_cm)
        return add_textbox_in(
            self._slide,
            text,
            target,
            text_role=text_role,
            delivery_mode=self.delivery_mode,
            bold=bold,
            color=self.theme.color(color_role),
            component_kind=component_kind,
            component_role=component_role,
            layout_id=self.layout_id,
            theme=self.theme,
        )

    def chart(self, chart_type, categories, series, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return native_chart(
            self._slide,
            chart_type,
            categories,
            series,
            target.x,
            target.y,
            target.w,
            target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def table(self, headers, rows, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return dense_table(
            self._slide,
            headers,
            rows,
            target.x,
            target.y,
            target.w,
            target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def benchmark(self, entities, values, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return benchmark_bar(
            self._slide,
            entities,
            values,
            x=target.x,
            y=target.y,
            w=target.w,
            h=target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def drivers(self, root, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return driver_tree(
            self._slide,
            root,
            x=target.x,
            y=target.y,
            w=target.w,
            h=target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def qualitative_map(self, jurisdictions, categories, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        start = len(self._slide.shapes)
        manifest = categorical_jurisdiction_map(
            self._slide,
            jurisdictions,
            categories,
            target.x,
            target.y,
            target.w,
            target.h,
            theme_data=self.theme.data,
            delivery_mode=self.delivery_mode,
            **kwargs,
        )
        new_shapes = list(self._slide.shapes)[start:]
        if new_shapes:
            tag_shape(
                new_shapes[0],
                "qualitative_map",
                "primary" if region == "primary" else "support",
                next_component_id(self._slide, "qualitative_map"),
                self.layout_id,
            )
        return manifest

    def cycle(self, labels, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return radial_cycle(
            self._slide,
            labels,
            target.x,
            target.y,
            target.w,
            target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def architecture(self, layers, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return layered_architecture(
            self._slide,
            layers,
            target.x,
            target.y,
            target.w,
            target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def waterfall(self, items, *, region="primary", inset_cm=0.0, **kwargs):
        target = self.region(region).inset(inset_cm)
        return waterfall(
            self._slide,
            items,
            target.x,
            target.y,
            target.w,
            target.h,
            component_role="primary" if region == "primary" else "support",
            layout_id=self.layout_id,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
            **kwargs,
        )

    def footer(self, *, page_num=None, source=None, lang="zh"):
        return add_footer(
            self._slide,
            page_num,
            source,
            lang,
            delivery_mode=self.delivery_mode,
            theme=self.theme,
        )
