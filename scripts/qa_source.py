"""Static enforcement for visual-contract page modules."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.theme import DEFAULT_THEME, DeckTheme, load_theme

HEX_LITERAL = re.compile(r"^#?[0-9A-Fa-f]{6}$")
PPTX_DIRECT_NAMES = {"Cm", "Pt", "RGBColor", "Presentation"}
COORDINATE_ARGUMENTS = {
    "add_textbox": (2, 3, 4, 5),
    "native_chart": (4, 5, 6, 7),
    "dense_table": (3, 4, 5, 6),
    "benchmark_bar": (),
    "driver_tree": (),
    "waterfall": (2, 3, 4, 5),
}


@dataclass
class Finding:
    severity: str
    path: str
    line: int | None
    check: str
    message: str


def _call_name(node: ast.Call) -> str:
    target = node.func
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return ""


def _attribute_chain(node: ast.AST) -> str:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
    return ".".join(reversed(parts))


def _is_numeric_literal(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    return (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.USub, ast.UAdd))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
    )


def _is_page_module(path: Path) -> bool:
    return path.parent.name == "pages" and path.name.startswith("page_") and path.suffix == ".py"


def lint_file(path: Path, root: Path, theme: DeckTheme = DEFAULT_THEME) -> list[Finding]:
    relative = path.resolve().relative_to(root.resolve()).as_posix()
    allowed = set(theme.data["visual_rules"].get("allow_raw_coordinates_only_in", []))
    try:
        repository_relative = path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        repository_relative = relative
    if relative in allowed or repository_relative in allowed:
        return []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        return [Finding("error", relative, exc.lineno, "syntax", str(exc))]

    findings: list[Finding] = []
    render_signature_seen = False
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = {alias.name.split(".")[-1] for alias in node.names}
            forbidden = sorted(names & PPTX_DIRECT_NAMES)
            if forbidden:
                findings.append(Finding(
                    "error", relative, getattr(node, "lineno", None), "raw_pptx_api",
                    f"Page modules must not import direct sizing/color APIs: {', '.join(forbidden)}",
                ))

        if isinstance(node, ast.FunctionDef) and node.name == "render":
            args = [arg.arg for arg in node.args.args]
            render_signature_seen = args[:2] == ["canvas", "ctx"]

        if isinstance(node, ast.Constant) and isinstance(node.value, str) and HEX_LITERAL.fullmatch(node.value.strip()):
            findings.append(Finding(
                "error", relative, getattr(node, "lineno", None), "raw_color",
                "Use a semantic theme color role instead of a hex literal",
            ))

        if not isinstance(node, ast.Call):
            continue
        chain = _attribute_chain(node.func)
        if ".shapes.add_" in chain:
            findings.append(Finding(
                "error", relative, getattr(node, "lineno", None), "raw_pptx_api",
                "Page modules must use PageCanvas/components instead of slide.shapes.add_*",
            ))

        name = _call_name(node)
        if name in {"set_font", "add_textbox"}:
            for keyword in node.keywords:
                if keyword.arg in {"size", "size_pt"} and _is_numeric_literal(keyword.value):
                    findings.append(Finding(
                        "error", relative, getattr(node, "lineno", None), "raw_type_size",
                        "Use a semantic text_role instead of a numeric font size",
                    ))
            size_index = 1 if name == "set_font" else 6
            if len(node.args) > size_index and _is_numeric_literal(node.args[size_index]):
                findings.append(Finding(
                    "error", relative, getattr(node, "lineno", None), "raw_type_size",
                    "Use a semantic text_role instead of a numeric font size",
                ))

        for index in COORDINATE_ARGUMENTS.get(name, ()):
            if len(node.args) > index and _is_numeric_literal(node.args[index]):
                findings.append(Finding(
                    "error", relative, getattr(node, "lineno", None), "raw_coordinate",
                    f"Use a registered PageCanvas region instead of a numeric coordinate in {name}()",
                ))
                break
        if name in COORDINATE_ARGUMENTS:
            for keyword in node.keywords:
                if keyword.arg in {"x", "y", "w", "h"} and _is_numeric_literal(keyword.value):
                    findings.append(Finding(
                        "error", relative, getattr(node, "lineno", None), "raw_coordinate",
                        f"Use a registered PageCanvas region instead of numeric {keyword.arg}= in {name}()",
                    ))
                    break

    if _is_page_module(path) and not render_signature_seen:
        findings.append(Finding(
            "error", relative, None, "render_signature",
            "Page modules must expose def render(canvas, ctx)",
        ))
    return findings


def iter_python_files(paths: Iterable[Path]) -> Iterable[tuple[Path, Path]]:
    for supplied in paths:
        supplied = supplied.resolve()
        if supplied.is_file():
            yield supplied, supplied.parent
            continue
        for path in sorted(supplied.rglob("*.py")):
            yield path, supplied


def run_qa(paths: Iterable[Path], theme: DeckTheme = DEFAULT_THEME) -> list[Finding]:
    findings: list[Finding] = []
    for path, root in iter_python_files(paths):
        findings.extend(lint_file(path, root, theme))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enforce the consulting-deck visual source contract")
    parser.add_argument("paths", nargs="+", type=Path, help="Page module file or directory")
    parser.add_argument("--theme", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    theme = load_theme(args.theme) if args.theme else DEFAULT_THEME
    findings = run_qa(args.paths, theme)
    if args.json:
        print(json.dumps([asdict(item) for item in findings], ensure_ascii=False, indent=2))
    else:
        for item in findings:
            where = f"{item.path}:{item.line}" if item.line else item.path
            print(f"[{item.severity}] {where} {item.check}: {item.message}")
    return 1 if any(item.severity == "error" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
