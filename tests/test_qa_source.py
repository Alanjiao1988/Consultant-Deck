from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.qa_source import run_qa


def test_clean_page_canvas_module_passes(tmp_path):
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "page_01.py").write_text(
        """def render(canvas, ctx):
    canvas.title(ctx.page_brief['action_title'])
    canvas.table(ctx.headers, ctx.rows, region='primary')
    canvas.footer(page_num=ctx.page_num, source=ctx.source)
""",
        encoding="utf-8",
    )
    assert run_qa([pages]) == []


def test_raw_page_module_apis_are_rejected(tmp_path):
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "page_02.py").write_text(
        """from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor

def render(slide, ctx):
    color = '#123456'
    slide.shapes.add_textbox(Cm(1), Cm(1), Cm(2), Cm(1))
    add_textbox(slide, 'x', 1, 2, 3, 4, size=9.5)
""",
        encoding="utf-8",
    )
    findings = run_qa([pages])
    checks = {item.check for item in findings}
    assert {"raw_pptx_api", "raw_color", "raw_type_size", "raw_coordinate", "render_signature"} <= checks
