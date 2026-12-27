import http.client
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from alsad import (WebServer, element, generate_html, run_native, run_source,
                   transpile_cpp, transpile_js)

HAS_GXX = shutil.which("g++") or shutil.which("c++")
HAS_NODE = shutil.which("node")

FIB = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(30))
"""

TAIL = """
دالة مجموع_ذيلي(ن، المتراكم) {
    إذا ن == 0 { ارجع المتراكم }
    ارجع مجموع_ذيلي(ن - 1، المتراكم + ن)
}
اطبع(مجموع_ذيلي(1000000، 0))
"""


def run_native_out(code, **kwargs):
    out = []
    run_native(code, out=out.append, **kwargs)
    return out


@unittest.skipUnless(HAS_GXX, "يحتاج g++")
class TestNativeSpeed(unittest.TestCase):
    def test_int_param_inference_not_double(self):
        cpp = transpile_cpp(FIB)
        self.assertIn("long long فيب(long long ن)", cpp)

    def test_auto_memoization_pure_recursive(self):
        cpp = transpile_cpp(FIB)
        self.assertIn("static unordered_map<long long, long long> _ذاكرة", cpp)
        self.assertEqual(run_native_out(FIB), ["832040"])

    def test_memo_opt_out(self):
        self.assertNotIn("_ذاكرة", transpile_cpp(FIB, memo=False))

    def test_impure_not_memoized(self):
        code = """
عرّف عداد = 0
دالة فيب(ن) {
    عداد = عداد + 1
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(10))
"""
        self.assertNotIn("_ذاكرة", transpile_cpp(code))

    def test_tail_recursion_becomes_loop(self):
        cpp = transpile_cpp(TAIL)
        self.assertIn("_sad_tail: for (;;)", cpp)
        self.assertEqual(run_native_out(TAIL), ["500000500000"])

    def test_closed_form_loop(self):
        code = """
عرّف س = 0
كرر i من 10 إلى 1 خطوة -3 { س += i }
اطبع(س)
عرّف ص = 0
كرر i من 5 إلى 1 { ص += i }
اطبع(ص)
"""
        cpp = transpile_cpp(code)
        self.assertIn("__int128", cpp)
        self.assertEqual(run_native_out(code), ["22", "0"])

    def test_const_ref_params(self):
        code = """
دالة طول_نص(س) { ارجع طول(س) }
اطبع(طول_نص("مرحبا"))
"""
        self.assertIn("const string& س", transpile_cpp(code))
        self.assertEqual(run_native_out(code), ["5"])

    def test_mutated_param_not_const_ref(self):
        code = """
دالة أضف_واحد(ق) {
    أضف(ق، 1)
    ارجع طول(ق)
}
اطبع(أضف_واحد([1، 2]))
"""
        self.assertIn("vector<long long> ق)", transpile_cpp(code))

    def test_constant_folding(self):
        cpp = transpile_cpp("اطبع(2 + 3 * 4)\nعرّف س = 5\nاطبع(س * 1 + 0)")
        self.assertIn("sad_print(14)", cpp)

    def test_pgo_build_runs(self):
        self.assertEqual(run_native_out(FIB, pgo=True), ["832040"])


@unittest.skipUnless(HAS_NODE, "يحتاج node")
class TestJavaScript(unittest.TestCase):
    def run_js(self, code):
        js = transpile_js(code)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as fh:
            fh.write(js)
            path = fh.name
        try:
            result = subprocess.run(["node", path], capture_output=True,
                                    text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip().splitlines()
        finally:
            os.unlink(path)

    def test_js_parity_with_interpreter(self):
        code = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(20))
عرّف ق = [3، 1، 2]
اطبع(رتب(ق)، ق[-1])
حاول { ارمي "مشكلة" } امسك هـ { اطبع("مسكنا:", هـ) }
"""
        expected = []
        run_source(code, out=expected.append)
        self.assertEqual(self.run_js(code), expected)

    def test_js_classes_and_stdlib(self):
        code = """
صنف كلب {
    دالة إنشاء(هذا، الاسم) { هذا.الاسم = الاسم }
    دالة صوت(هذا) { ارجع "هوهو" }
}
عرّف ك = كلب("ريكس")
اطبع(ك.الاسم، ك.صوت())
استورد رياضيات
اطبع(رياضيات.جذر(81))
"""
        self.assertEqual(self.run_js(code), ["ريكس هوهو", "9"])

    def test_js_dom_helpers_present(self):
        js = transpile_js('عرّف زر = أنشئ_عنصر("button", "اضغط")')
        self.assertIn("sad_b_أنشئ_عنصر", js)
        self.assertIn("addEventListener", js)


class TestHtmlAndServer(unittest.TestCase):
    def test_generate_html_rtl(self):
        page = generate_html('اطبع("مرحباً")', title="تجربة <script>")
        self.assertIn('<html lang="ar" dir="rtl">', page)
        self.assertIn("تجربة &lt;script&gt;", page)
        self.assertIn('id="app"', page)
        self.assertIn('type="module"', page)

    def test_element_escaping(self):
        self.assertEqual(element("p", "<b>نص</b>", class_="x"),
                         '<p class="x">&lt;b&gt;نص&lt;/b&gt;</p>')

    def test_server_routes_and_json(self):
        server = WebServer(port=0)
        server.route("/", lambda req: "<h1>مرحباً</h1>")
        server.route("/api/tasks", lambda req: {"tasks": ["أ"]})
        server.route("/api/echo", lambda req: req.json, methods=["POST"])
        server.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            conn.request("GET", "/api/tasks")
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read()), {"tasks": ["أ"]})
            conn.request("POST", "/api/echo", body=json.dumps({"x": 1}),
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            self.assertEqual(json.loads(response.read()), {"x": 1})
            conn.request("GET", "/nope")
            self.assertEqual(conn.getresponse().status, 404)
        finally:
            server.stop()

    def test_fullstack_example_endpoints(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "fullstack_server",
            os.path.join(os.path.dirname(__file__), "..",
                         "examples", "fullstack", "server.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        server = WebServer(port=0)
        server.route("/", module.home)
        server.route("/api/tasks", module.list_tasks)
        server.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
            conn.request("GET", "/")
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn("مهامي", response.read().decode("utf-8"))
            conn.request("GET", "/api/tasks")
            data = json.loads(conn.getresponse().read())
            self.assertIn("tasks", data)
        finally:
            server.stop()


if __name__ == "__main__":
    unittest.main()
