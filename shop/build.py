"""بناء سوق الصاد: app.sad + style.css ← index.html + app.js."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alsad.web import generate_html, transpile_js  # noqa: E402

shop = pathlib.Path(__file__).resolve().parent
source = (shop / "app.sad").read_text(encoding="utf-8")
css = (shop / "style.css").read_text(encoding="utf-8")
(shop / "index.html").write_text(
    generate_html(source, title="سوق الصاد — متجر مكتوب بلغة الصاد", css=css,
                  base_dir=str(shop)), encoding="utf-8")
(shop / "app.js").write_text(transpile_js(source, base_dir=str(shop)),
                             encoding="utf-8")
print("تم بناء shop/index.html و shop/app.js من shop/app.sad")
