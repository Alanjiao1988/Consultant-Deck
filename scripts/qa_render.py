"""Render every slide and apply portable, renderer-level smoke QA.

The checks are intentionally renderer-tolerant. They catch conversion failure,
blank pages, gross clipping, implausible ink density and unplanned font
substitution. The generated montage remains the human review surface for
typography, hierarchy and exhibit legibility.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageChops
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.theme import DEFAULT_THEME


@dataclass
class Finding:
    severity: str
    page: int | None
    check: str
    message: str


def _tool(name: str, alternative: str | None = None) -> str:
    resolved = shutil.which(name) or (shutil.which(alternative) if alternative else None)
    if not resolved:
        choices = f"{name}/{alternative}" if alternative else name
        raise RuntimeError(f"Missing render tool: {choices}")
    return resolved


def _run(command: list[str]) -> str:
    result = subprocess.run(
        command,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return result.stdout


def _font_resolution() -> tuple[dict[str, str], list[Finding]]:
    fc_match = shutil.which("fc-match")
    if not fc_match:
        return {}, [Finding("warning", None, "font_fallback", "fc-match is unavailable; font fallback was not preflighted")]
    fonts = DEFAULT_THEME.data["fonts"]
    results: dict[str, str] = {}
    findings: list[Finding] = []
    for family_key, fallback_key in (("latin", "latin"), ("east_asian", "east_asian")):
        requested = str(fonts[family_key])
        resolved = _run([fc_match, "-f", "%{family}", requested]).split(",")[0].strip()
        results[requested] = resolved
        accepted = [requested, *fonts.get("portable_fallbacks", {}).get(fallback_key, [])]
        if not any(name.casefold() in resolved.casefold() for name in accepted):
            findings.append(Finding(
                "warning",
                None,
                "font_fallback",
                f"'{requested}' resolves to unconfigured fallback '{resolved}'",
            ))
    return results, findings


def render_deck(pptx_path: Path, output_dir: Path, dpi: int = 120) -> tuple[Path, list[Path]]:
    soffice = _tool("libreoffice", "soffice")
    pdftoppm = _tool("pdftoppm")
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="consultant-deck-soffice-") as profile:
        _run([
            soffice,
            "--headless",
            f"-env:UserInstallation=file://{profile}",
            "--convert-to",
            "pdf",
            "--outdir",
            str(output_dir),
            str(pptx_path.resolve()),
        ])
    pdf_path = output_dir / f"{pptx_path.stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError("LibreOffice did not produce the expected PDF")

    prefix = output_dir / "rendered-page"
    _run([pdftoppm, "-png", "-r", str(dpi), str(pdf_path), str(prefix)])
    generated = sorted(output_dir.glob("rendered-page-*.png"))
    pages: list[Path] = []
    for index, source in enumerate(generated, start=1):
        target = output_dir / f"page-{index:02d}.png"
        source.replace(target)
        pages.append(target)
    return pdf_path, pages


def _ink_ratio(image: Image.Image) -> float:
    rgb = image.convert("RGB")
    getter = getattr(rgb, "get_flattened_data", rgb.getdata)
    pixels = list(getter())
    return sum(1 for pixel in pixels if min(pixel) < 245) / max(len(pixels), 1)


def inspect_pages(pages: list[Path], expected_count: int) -> list[Finding]:
    findings: list[Finding] = []
    if len(pages) != expected_count:
        findings.append(Finding(
            "error", None, "render_page_count",
            f"Rendered {len(pages)} pages; PPTX contains {expected_count}",
        ))
    for page_num, path in enumerate(pages, start=1):
        with Image.open(path) as opened:
            image = opened.convert("RGB")
        if image.width < 1200 or image.height < 650:
            findings.append(Finding(
                "error", page_num, "render_resolution",
                f"Rendered page is too small: {image.size}",
            ))
        ratio = _ink_ratio(image)
        if not 0.002 <= ratio <= 0.72:
            findings.append(Finding(
                "error", page_num, "render_ink_density",
                f"Non-white pixel ratio {ratio:.3f} suggests a blank or overfilled render",
            ))
        difference = ImageChops.difference(image, Image.new("RGB", image.size, "white"))
        if difference.getbbox() is None:
            findings.append(Finding("error", page_num, "render_blank", "Rendered page is blank"))
            continue
        border = max(2, int(min(image.size) * 0.003))
        edge_regions = [
            image.crop((0, 0, image.width, border)),
            image.crop((0, image.height - border, image.width, image.height)),
            image.crop((0, 0, border, image.height)),
            image.crop((image.width - border, 0, image.width, image.height)),
        ]
        if any(_ink_ratio(region) > 0.08 for region in edge_regions):
            findings.append(Finding(
                "warning", page_num, "render_edge_ink",
                "Visible content reaches the outer render edge; inspect for clipping",
            ))
    return findings


def create_montage(pages: list[Path], output: Path, columns: int = 2) -> Path:
    if not pages:
        raise ValueError("Cannot create a montage without rendered pages")
    opened = [Image.open(path).convert("RGB") for path in pages]
    try:
        thumb_width = 720
        thumbnails: list[Image.Image] = []
        for image in opened:
            thumb_height = round(image.height * thumb_width / image.width)
            thumbnails.append(image.resize((thumb_width, thumb_height), Image.Resampling.LANCZOS))
        gap = 24
        rows = (len(thumbnails) + columns - 1) // columns
        cell_height = max(image.height for image in thumbnails)
        canvas = Image.new(
            "RGB",
            (columns * thumb_width + (columns + 1) * gap, rows * cell_height + (rows + 1) * gap),
            "#D9D9D9",
        )
        for index, image in enumerate(thumbnails):
            row, column = divmod(index, columns)
            x = gap + column * (thumb_width + gap)
            y = gap + row * (cell_height + gap)
            canvas.paste(image, (x, y))
        canvas.save(output)
    finally:
        for image in opened:
            image.close()
    return output


def run_qa(pptx_path: Path, output_dir: Path, dpi: int = 120) -> dict:
    prs = Presentation(str(pptx_path))
    resolved_fonts, font_findings = _font_resolution()
    pdf_path, pages = render_deck(pptx_path, output_dir, dpi=dpi)
    findings = [*font_findings, *inspect_pages(pages, len(prs.slides))]
    montage = create_montage(pages, output_dir / "montage.png")
    report = {
        "pptx": str(pptx_path),
        "pdf": str(pdf_path),
        "pages": [str(path) for path in pages],
        "montage": str(montage),
        "resolved_fonts": resolved_fonts,
        "findings": [asdict(item) for item in findings],
    }
    (output_dir / "render-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render and inspect every slide in a consulting deck")
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--dpi", type=int, default=120)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on-warning", action="store_true")
    args = parser.parse_args(argv)
    output_dir = args.output_dir or args.pptx.with_suffix(".rendered")
    report = run_qa(args.pptx, output_dir, dpi=args.dpi)
    findings = report["findings"]
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Montage: {report['montage']}")
        for finding in findings:
            where = f"page {finding['page']}" if finding["page"] is not None else "deck"
            print(f"[{finding['severity']}] {where} {finding['check']}: {finding['message']}")
    if any(item["severity"] == "error" for item in findings):
        return 1
    if args.fail_on_warning and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
