"""Tag PowerPoint shapes with machine-readable visual component metadata."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any, Iterable

from .layout_engine import Rect

TAG_PREFIX = "CD|"
SAFE_VALUE = re.compile(r"[^A-Za-z0-9_.-]+")


def _safe(value: str) -> str:
    return SAFE_VALUE.sub("-", str(value).strip()).strip("-") or "unknown"


@dataclass(frozen=True)
class ComponentRef:
    component_id: str
    kind: str
    role: str
    bounds: Rect
    shape_names: tuple[str, ...]
    layout_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["bounds"] = asdict(self.bounds)
        return payload


def build_shape_tag(kind: str, role: str, component_id: str, layout_id: str | None = None) -> str:
    fields = {
        "kind": _safe(kind),
        "role": _safe(role),
        "id": _safe(component_id),
    }
    if layout_id:
        fields["layout"] = _safe(layout_id)
    return TAG_PREFIX + "|".join(f"{key}={value}" for key, value in fields.items())


def parse_shape_tag(name: str | None) -> dict[str, str]:
    value = str(name or "")
    if not value.startswith(TAG_PREFIX):
        return {}
    result: dict[str, str] = {}
    for item in value[len(TAG_PREFIX):].split("|"):
        if "=" not in item:
            continue
        key, raw = item.split("=", 1)
        result[key] = raw
    return result


def next_component_id(slide: Any, kind: str) -> str:
    prefix = _safe(kind)
    seen = 0
    for shape in slide.shapes:
        tag = parse_shape_tag(getattr(shape, "name", ""))
        if tag.get("kind") == prefix:
            seen += 1
    return f"{prefix}-{seen + 1:02d}"


def tag_shape(shape: Any, kind: str, role: str, component_id: str, layout_id: str | None = None) -> None:
    shape.name = build_shape_tag(kind, role, component_id, layout_id)


def shape_bounds(shape: Any) -> Rect:
    emu_per_cm = 360000
    return Rect(
        float(shape.left) / emu_per_cm,
        float(shape.top) / emu_per_cm,
        float(shape.width) / emu_per_cm,
        float(shape.height) / emu_per_cm,
    )


def union_bounds(shapes: Iterable[Any]) -> Rect:
    boxes = [shape_bounds(shape) for shape in shapes]
    if not boxes:
        return Rect(0.0, 0.0, 0.0, 0.0)
    left = min(box.x for box in boxes)
    top = min(box.y for box in boxes)
    right = max(box.right for box in boxes)
    bottom = max(box.bottom for box in boxes)
    return Rect(left, top, right - left, bottom - top)


def tag_new_shapes(
    slide: Any,
    start_index: int,
    kind: str,
    role: str = "primary",
    component_id: str | None = None,
    layout_id: str | None = None,
) -> ComponentRef:
    shapes = list(slide.shapes)[start_index:]
    component_id = component_id or next_component_id(slide, kind)
    for shape in shapes:
        tag_shape(shape, kind, role, component_id, layout_id)
    return ComponentRef(
        component_id=component_id,
        kind=kind,
        role=role,
        bounds=union_bounds(shapes),
        shape_names=tuple(str(shape.name) for shape in shapes),
        layout_id=layout_id,
    )
