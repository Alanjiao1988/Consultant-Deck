"""Visual consistency QA for PowerPoint-native consulting decks."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from .design_tokens import TOKENS, font_spec, grid_columns
    from .qa_pptx import EMU_PER_CM, has_font_xml, shape_text
except ImportError:  # Support `python scripts/qa_visual.py`.
    from scripts.design_tokens import TOKENS, font_spec, grid_columns
    from scripts.qa_pptx import EMU_PER_CM, has_font_xml, shape_text


@dataclass
class Finding:
    severity: str
    slide: int | None
    check: str
    message: str


def _cm(value):
    return value / EMU_PER_CM


def _hex(rgb):
    try:
        return str(rgb).upper()
    except (TypeError, ValueError):
        return None


def _palette():
    values = {"FFFFFF", "000000"}
    for group in ("colors", "chart_colors"):
        for value in TOKENS.get(group, {}).values():
            if isinstance(value, list):
                values.update(str(item).lstrip("#").upper() for item in value)
            elif isinstance(value, str):
                values.add(value.lstrip("#").upper())
    return values


def _shape_colors(shape):
    colors = []
    try:
        if shape.fill.type is not None:
            value = _hex(shape.fill.fore_color.rgb)
            if value:
                colors.append(("fill", value))
    except (AttributeError, TypeError, ValueError):
        pass
    if getattr(shape, "has_text_frame", False):
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                try:
                    value = _hex(run.font.color.rgb)
                    if value:
                        colors.append(("font", value))
                except (AttributeError, TypeError, ValueError):
                    pass
    return colors


def _font_and_size_findings(path, prs):
    findings = []
    min_size = font_spec("footnote")["size"]
    max_size = font_spec("action_title")["size"]
    for slide_index, slide in enumerate(prs.slides, 1):
        for shape_index, shape in enumerate(slide.shapes, 1):
            if not getattr(shape, "has_text_frame", False) or not hasattr(shape, "text_frame"):
                continue
            for run in (run for p in shape.text_frame.paragraphs for run in p.runs):
                size = run.font.size.pt if run.font.size else None
                if size is not None and size < min_size:
                    findings.append(Finding("error", slide_index, "font_size", f"Shape {shape_index} uses {size:g}pt below {min_size:g}pt"))
                if slide_index > 1 and size is not None and size > max_size:
                    findings.append(Finding("warning", slide_index, "font_size", f"Shape {shape_index} uses {size:g}pt above action-title size"))
    for font in (TOKENS["fonts"]["latin"], TOKENS["fonts"]["east_asian"]):
        if not has_font_xml(path, font):
            findings.append(Finding("error", None, "font", f"Missing {font} in slide XML"))
    return findings


def run_qa(path: Path):
    """Return visual QA findings for ``path`` without altering existing QA gates."""
    prs = Presentation(path)
    findings = _font_and_size_findings(path, prs)
    palette = _palette()
    grid_starts = [grid_columns(start=index, span=1)[0] for index in range(TOKENS["grid"]["columns"])]
    footer_y = float(TOKENS["geometry_cm"]["footer_y"])
    for slide_index, slide in enumerate(prs.slides, 1):
        content_area = 0.0
        lefts = []
        occupied_rects = []
        has_title = False
        for shape_index, shape in enumerate(slide.shapes, 1):
            x, y, w, h = map(_cm, (shape.left, shape.top, shape.width, shape.height))
            text = shape_text(shape)
            if text and y <= 2.8 and hasattr(shape, "text_frame"):
                for p in shape.text_frame.paragraphs:
                    for run in p.runs:
                        if run.font.size and run.font.size.pt >= 16:
                            has_title = True
            for kind, value in _shape_colors(shape):
                if value not in palette:
                    findings.append(Finding("warning", slide_index, "color", f"Shape {shape_index} {kind} color #{value} is outside theme palette"))
            if x < -0.01 or y < -0.01 or x + w > TOKENS["slide_size_cm"]["width"] + 0.01 or y + h > TOKENS["slide_size_cm"]["height"] + 0.01:
                findings.append(Finding("error", slide_index, "bounds", f"Shape {shape_index} exceeds slide canvas"))
            # Footer objects are intentionally exempt; content must not enter this reserved area.
            if y < footer_y - 0.2 and y + h > footer_y:
                findings.append(Finding("error", slide_index, "footer", f"Shape {shape_index} intrudes into footer area"))
            if 2.5 <= y < footer_y and w > 0.2 and h > 0.2:
                if not any(
                    abs(x - ox) <= 0.02 and abs(y - oy) <= 0.02
                    and abs(w - ow) <= 0.02 and abs(h - oh) <= 0.02
                    for ox, oy, ow, oh in occupied_rects
                ):
                    content_area += w * h
                    occupied_rects.append((x, y, w, h))
                # Narrow labels and values may align to data marks rather than a grid.
                is_container = not text and shape.shape_type != MSO_SHAPE_TYPE.LINE
                if w >= 10 and is_container:
                    lefts.append((shape_index, x, y))
                if w >= 10 and is_container and not any(abs(x - start) <= 0.25 for start in grid_starts):
                    findings.append(Finding("warning", slide_index, "grid", f"Shape {shape_index} left edge {x:.2f}cm is off-grid"))
        # Covers/dividers need not carry an action title.
        if slide_index > 1 and not has_title:
            findings.append(Finding("error", slide_index, "action_title", "Missing top action title at 16pt or larger"))
        for i, (left_index, left, top) in enumerate(lefts):
            for right_index, right, right_top in lefts[i + 1:]:
                delta = abs(left - right)
                if abs(top - right_top) <= 0.2 and 0.02 <= delta <= 0.2:
                    findings.append(Finding("error", slide_index, "alignment", f"Shapes {left_index} and {right_index} have visually jittered left edges"))
        if slide_index > 1:
            available = TOKENS["grid"]["content_width_cm"] * max(footer_y - 2.5, 0.1)
            ratio = content_area / available
            if ratio < 0.25:
                findings.append(Finding("warning", slide_index, "whitespace", f"Content fill ratio {ratio:.0%} is below 25%"))
            elif ratio > 0.92:
                findings.append(Finding("warning", slide_index, "whitespace", f"Content fill ratio {ratio:.0%} exceeds 92%"))
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on-warning", action="store_true")
    args = parser.parse_args(argv)
    findings = run_qa(args.pptx)
    if args.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item.severity.upper()} slide {item.slide}: {item.check}: {item.message}")
    return 1 if any(
        item.severity == "error" or (args.fail_on_warning and item.severity == "warning")
        for item in findings
    ) else 0


if __name__ == "__main__":
    raise SystemExit(main())
