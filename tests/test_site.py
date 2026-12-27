import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alsad.web import generate_html, transpile_js  # noqa: E402


class TestSite(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / "site/app.sad").read_text(encoding="utf-8")
        self.css = (ROOT / "site/style.css").read_text(encoding="utf-8")

    def test_site_transpiles(self):
        js = transpile_js(self.source, base_dir=str(ROOT / "site"))
        for text in ("برمج بلغتك العربية", "لماذا لغة الصاد", "فيبوناتشي",
                     "className"):
            self.assertIn(text, js)

    def test_site_html_generated(self):
        html = generate_html(self.source, title="لغة الصاد", css=self.css,
                             base_dir=str(ROOT / "site"))
        self.assertIn('dir="rtl"', html)
        self.assertIn("hero-badge", html)
        self.assertIn("linear-gradient", html)

    def test_generated_files_exist(self):
        subprocess.run([sys.executable, str(ROOT / "site/build.py")],
                       check=True, capture_output=True)
        self.assertTrue((ROOT / "site/index.html").exists())
        self.assertTrue((ROOT / "site/app.js").exists())

    def test_class_attr_and_multiline_list(self):
        js = transpile_js('عرّف ق = [\n1،\n2\n]\nعرّف e = أنشئ_عنصر("div")\n'
                          'e.صنف = "card"\nاطبع(ق)')
        self.assertIn("className", js)


if __name__ == "__main__":
    unittest.main()
