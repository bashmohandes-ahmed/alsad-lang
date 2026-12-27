"""اختبارات الأيقونات: دالة أيقونة() ومكتبة أيقونات والفافيكون والموقع."""
import pathlib
import unittest

from alsad.compiler import run_fast
from alsad.core import Interpreter
from alsad.icons import ICONS, icon_svg
from alsad.vm import run_bytecode
from alsad.web import generate_html, transpile_js

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestIcons(unittest.TestCase):
    def test_builtin_all_modes(self):
        code = 'اطبع(طول(أيقونة("قلب"، 32)))'
        for runner in (lambda o: Interpreter(out=o.append).run(code),
                       lambda o: run_fast(code, out=o.append),
                       lambda o: run_bytecode(code, out=o.append)):
            out = []
            runner(out)
            self.assertEqual(out, [str(len(icon_svg("قلب", 32)))])

    def test_library_all_modes(self):
        code = ('استورد أيقونات\n'
                'اطبع(أيقونات.عدد()، أيقونات.موجودة("برق")، أيقونات.موجودة("وهمي"))')
        for runner in (lambda o: Interpreter(out=o.append).run(code),
                       lambda o: run_fast(code, out=o.append),
                       lambda o: run_bytecode(code, out=o.append)):
            out = []
            runner(out)
            self.assertEqual(out, [f"{len(ICONS)} صحيح خطأ"])

    def test_unknown_icon_errors(self):
        with self.assertRaises(Exception):
            icon_svg("وهمي")

    def test_web_icon_and_favicon(self):
        js = transpile_js('أضف_للصفحة(أيقونة("برق"، 28))')
        self.assertIn("sad_b_أيقونة", js)
        self.assertIn("sad_icons", js)
        html = generate_html('اطبع(1)')
        self.assertIn('rel="icon"', html)
        self.assertIn("favicon.svg", html)
        self.assertTrue((ROOT / "site/favicon.svg").exists())
        self.assertIn("<svg", (ROOT / "site/favicon.svg").read_text(encoding="utf-8"))

    def test_site_has_icon_gallery(self):
        source = (ROOT / "site/app.sad").read_text(encoding="utf-8")
        self.assertIn("أيقونات مدمجة", source)
        self.assertIn('أيقونة("صاد"', source)
        html = (ROOT / "site/index.html").read_text(encoding="utf-8")
        self.assertIn("icon-gallery", html)
        self.assertIn("favicon.svg", html)


if __name__ == "__main__":
    unittest.main()
