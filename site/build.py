"""بناء موقع لغة الصاد: app.sad (صاد) + style.css ← index.html + app.js."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alsad.web import generate_html, transpile_js  # noqa: E402

site = pathlib.Path(__file__).resolve().parent
source = (site / "app.sad").read_text(encoding="utf-8")
css = (site / "style.css").read_text(encoding="utf-8")
(site / "index.html").write_text(
    generate_html(source, title="لغة الصاد — برمج بلغتك العربية", css=css,
                  base_dir=str(site)), encoding="utf-8")
(site / "app.js").write_text(transpile_js(source, base_dir=str(site)),
                             encoding="utf-8")
print("تم بناء site/index.html و site/app.js من site/app.sad")
