"""اختبارات مترجم البايت‌كود والآلة الافتراضية وملفات .sadbc."""
import os
import tempfile
import unittest

from alsad.core import SadError
from alsad.vm import (VM, compile_bytecode, compile_file, disassemble,
                      dumps_bytecode, loads_bytecode, run_bytecode, run_sadbc)


def vm_out(code, **kwargs):
    out = []
    run_bytecode(code, out=out.append, **kwargs)
    return out


class TestBytecodeVM(unittest.TestCase):
    def test_arithmetic_and_control(self):
        self.assertEqual(vm_out("""
عرّف مجموع = 0
كرر i من 1 إلى 100 { مجموع += i }
اطبع(مجموع)
عرّف عد = 0
بينما عد < 3 { عد += 1 }
اطبع(عد)
لكل س في [1، 2، 3، 4] {
    إذا س == 2 { أكمل }
    إذا س == 4 { توقف }
    اطبع(س)
}
كرر i من 10 إلى 1 خطوة -3 { اطبع(i) }
"""), ["5050", "3", "1", "3", "10", "7", "4", "1"])

    def test_functions_closures_recursion(self):
        self.assertEqual(vm_out("""
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(15))
دالة عدّاد(بداية) {
    عرّف عد = بداية
    دالة زد() {
        عد += 1
        ارجع عد
    }
    ارجع زد
}
عرّف ز = عدّاد(10)
اطبع(ز()، ز())
"""), ["610", "11 12"])

    def test_classes_inheritance(self):
        self.assertEqual(vm_out("""
صنف حيوان {
    دالة إنشاء(هذا، اسم) { هذا.اسم = اسم }
    دالة صوت(هذا) { ارجع "..." }
    دالة عرّف_بنفسك(هذا) { ارجع هذا.اسم + ": " + هذا.صوت() }
}
صنف كلب يرث حيوان {
    دالة صوت(هذا) { ارجع "هوهو" }
}
اطبع(كلب("ريكس").عرّف_بنفسك())
اطبع(نوع(كلب("أ")))
"""), ["ريكس: هوهو", "كلب"])

    def test_try_finally_throw(self):
        self.assertEqual(vm_out("""
حاول { ارمي "مشكلة" } امسك رسالة { اطبع("مسكت:", رسالة) } أخيراً { اطبع("أخيراً") }
حاول { اطبع(1 / 0) } امسك رسالة { اطبع("قسمة") }
"""), ["مسكت: مشكلة", "أخيراً", "قسمة"])

    def test_types_and_const(self):
        self.assertEqual(vm_out("""
عرّف س: رقم = 5
دالة ضعف(ن: رقم): رقم { ارجع ن * 2 }
اطبع(ضعف(س))
ثابت حد = 10
اطبع(حد)
"""), ["10", "10"])
        with self.assertRaises(SadError):
            vm_out('عرّف س: رقم = "نص"')
        with self.assertRaises(Exception):
            vm_out("ثابت حد = 10\nحد = 11")

    def test_imports_stdlib_sad_and_python(self):
        self.assertEqual(vm_out("""
استورد رياضيات
استورد خوارزميات
اطبع(رياضيات.جذر(81)، خوارزميات.فرز_دمج([3، 1، 2]))
"""), ["9 [1، 2، 3]"])

    def test_async(self):
        self.assertEqual(vm_out("""
غير_متزامنة دالة اجلب() { ارجع 42 }
اطبع(انتظر اجلب())
"""), ["42"])

    def test_sadbc_roundtrip(self):
        code = compile_bytecode('اطبع("سلام"، 6 * 7)')
        restored = loads_bytecode(dumps_bytecode(code))
        out = []
        VM(out=out.append).run_code(restored)
        self.assertEqual(out, ["سلام 42"])

    def test_sadbc_file_and_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "برنامج.sad")
            with open(source, "w", encoding="utf-8") as fh:
                fh.write('اطبع("من ملف بايت‌كود")')
            compiled = compile_file(source)
            self.assertTrue(compiled.endswith(".sadbc"))
            out = []
            run_sadbc(compiled, out=out.append)
            self.assertEqual(out, ["من ملف بايت‌كود"])
            with open(compiled, "rb") as fh:
                data = bytearray(fh.read())
            data[-1] ^= 0xFF
            with self.assertRaises(SadError):
                loads_bytecode(bytes(data))
            with self.assertRaises(SadError):
                loads_bytecode(b"not bytecode")

    def test_disassemble(self):
        text = disassemble(compile_bytecode("اطبع(1 + 2)"))
        self.assertIn("LOAD_CONST", text)
        self.assertIn("BINARY", text)
        self.assertIn("CALL", text)

    def test_nested_function_capture_three_levels(self):
        self.assertEqual(vm_out("""
دالة خارجية(أ) {
    دالة وسطى(ب) {
        دالة داخلية(ج) { ارجع أ + ب + ج }
        ارجع داخلية
    }
    ارجع وسطى
}
اطبع(خارجية(1)(2)(3))
"""), ["6"])


if __name__ == "__main__":
    unittest.main()
