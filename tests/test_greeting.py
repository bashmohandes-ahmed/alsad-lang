"""اختبارات التحية الافتتاحية: السلام عليكم كأول سطر في البرنامج."""
import os
import shutil
import subprocess
import tempfile
import unittest

from alsad.checker import check_types
from alsad.compiler import run_fast
from alsad.core import Interpreter
from alsad.vm import run_bytecode
from alsad.web import transpile_js

HAS_NODE = shutil.which("node")
HAS_GXX = shutil.which("g++") or shutil.which("c++")

PROGRAM = "السلام عليكم\nاطبع(\"مرحباً\")\n"
FULL = "السلام عليكم ورحمة الله وبركاته!\nاطبع(1 + 2)\n"


def outputs(code):
    results = []
    for runner in (
        lambda out: Interpreter(out=out.append).run(code),
        lambda out: run_fast(code, out=out.append),
        lambda out: run_bytecode(code, out=out.append),
    ):
        out = []
        runner(out)
        results.append(out)
    return results


class TestGreeting(unittest.TestCase):
    def test_greeting_first_statement_all_modes(self):
        for out in outputs(PROGRAM):
            self.assertEqual(out, ["وعليكم السلام", "مرحباً"])

    def test_full_greeting_with_exclamation(self):
        for out in outputs(FULL):
            self.assertEqual(out, ["وعليكم السلام ورحمة الله وبركاته", "3"])

    def test_greeting_inside_function(self):
        for out in outputs("دالة حيّي() {\n    السلام عليكم\n}\nحيّي()\n"):
            self.assertEqual(out, ["وعليكم السلام"])

    def test_salam_still_usable_as_variable(self):
        for out in outputs("عرّف السلام = 5\nاطبع(السلام)\n"):
            self.assertEqual(out, ["5"])

    def test_checker_accepts_greeting(self):
        self.assertEqual(check_types(PROGRAM), [])

    @unittest.skipUnless(HAS_NODE, "يحتاج node")
    def test_greeting_javascript(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "app.js")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(transpile_js(PROGRAM))
            result = subprocess.run(["node", path], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip().splitlines(),
                         ["وعليكم السلام", "مرحباً"])

    @unittest.skipUnless(HAS_GXX, "يحتاج g++")
    def test_greeting_native(self):
        from alsad.cpp import run_native
        out = []
        run_native(PROGRAM, out=out.append)
        self.assertEqual(out, ["وعليكم السلام", "مرحباً"])


if __name__ == "__main__":
    unittest.main()
