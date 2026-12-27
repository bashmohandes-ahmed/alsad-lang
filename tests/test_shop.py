import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestShop(unittest.TestCase):
    def test_shop_builds_and_js_valid(self):
        subprocess.run(["python3", "shop/build.py"], cwd=ROOT, check=True,
                       capture_output=True)
        subprocess.run(["node", "--check", "shop/app.js"], cwd=ROOT,
                       check=True, capture_output=True)
        html = (ROOT / "shop/index.html").read_text(encoding="utf-8")
        self.assertIn("سوق الصاد", html)

    def test_dict_delete_builtin(self):
        from alsad.core import run_source
        out = []
        run_source('عرّف س = {"أ": 1، "ب": 2}\nاحذف(س، "أ")\nاطبع(طول(س))',
                   out=out.append)
        self.assertEqual(out[-1], "1")


if __name__ == "__main__":
    unittest.main()
