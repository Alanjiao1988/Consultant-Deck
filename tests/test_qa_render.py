from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.qa_render import create_montage, inspect_pages


def test_render_inspection_catches_blank_page(tmp_path):
    blank = tmp_path / "page-01.png"
    Image.new("RGB", (1600, 900), "white").save(blank)
    findings = inspect_pages([blank], expected_count=1)
    assert any(item.check in {"render_blank", "render_ink_density"} for item in findings)


def test_render_inspection_and_montage_accept_visible_content(tmp_path):
    page = tmp_path / "page-01.png"
    image = Image.new("RGB", (1600, 900), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((120, 100, 1200, 620), fill="#F2F2F2", outline="#1F3864", width=5)
    draw.rectangle((160, 150, 700, 220), fill="#1F3864")
    image.save(page)
    assert not any(item.severity == "error" for item in inspect_pages([page], expected_count=1))
    montage = create_montage([page], tmp_path / "montage.png")
    assert montage.exists() and montage.stat().st_size > 0
