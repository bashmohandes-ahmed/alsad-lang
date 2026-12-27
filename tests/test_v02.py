import shutil
import unittest

from alsad import SadError, check_types, run_fast, run_source, transpile_cpp


def run(code):
    out = []
    run_source(code, out=out.append)
    return out


def run_f(code):
    out = []
    run_fast(code, out=out.append)
    return out


OOP = """
صنف حيوان {
    دالة إنشاء(هذا، الاسم) { هذا.الاسم = الاسم }
    دالة صوت(هذا) { ارجع "..." }
    دالة عرّف_بنفسك(هذا) { ارجع هذا.الاسم + " يقول " + هذا.صوت() }
}
صنف كلب يرث حيوان {
    دالة صوت(هذا) { ارجع "هوهو" }
}
عرّف ك = كلب("ريكس")
اطبع(ك.عرّف_بنفسك())
اطبع(ك.الاسم)
اطبع(نوع(ك))
"""


class TestOOP(unittest.TestCase):
    def test_class_inheritance(self):
        self.assertEqual(run(OOP), ["ريكس يقول هوهو", "ريكس", "كلب"])

    def test_class_fast_parity(self):
        self.assertEqual(run_f(OOP), run(OOP))

    def test_field_assignment(self):
        code = "صنف عداد {\n دالة إنشاء(هذا) { هذا.قيمة = 0 }\n دالة زد(هذا) { هذا.قيمة += 1\n ارجع هذا.قيمة }\n}\nعرّف ع = عداد()\nاطبع(ع.زد())\nاطبع(ع.زد())\nع.قيمة = 10\nاطبع(ع.قيمة)"
        self.assertEqual(run(code), ["1", "2", "10"])
        self.assertEqual(run_f(code), ["1", "2", "10"])

    def test_missing_attribute_error(self):
        with self.assertRaises(SadError):
            run("صنف س { دالة إنشاء(هذا) { هذا.أ = 1 } }\nعرّف ك = س()\nاطبع(ك.ب)")


class TestTypes(unittest.TestCase):
    def test_typed_let_and_function(self):
        code = "عرّف س: رقم = 5\nدالة جمع(أ: رقم، ب: رقم): رقم { ارجع أ + ب }\nاطبع(جمع(س، 3))"
        self.assertEqual(run(code), ["8"])
        self.assertEqual(run_f(code), ["8"])

    def test_typed_let_mismatch(self):
        with self.assertRaises(SadError):
            run('عرّف س: رقم = "نص"')

    def test_typed_assign_mismatch(self):
        with self.assertRaises(SadError):
            run('عرّف س: رقم = 5\nس = "نص"')

    def test_typed_param_mismatch(self):
        with self.assertRaises(SadError):
            run('دالة جمع(أ: رقم) { ارجع أ }\nاطبع(جمع("س"))')

    def test_typed_return_mismatch(self):
        with self.assertRaises(SadError):
            run('دالة س(): رقم { ارجع "نص" }\nاطبع(س())')

    def test_checker_clean(self):
        self.assertEqual(check_types("عرّف س: رقم = 5\nاطبع(س + 1)"), [])

    def test_checker_catches_mismatch(self):
        errors = check_types('عرّف س: رقم = "نص"')
        self.assertEqual(len(errors), 1)
        self.assertIn("رقم", errors[0])

    def test_checker_catches_undefined(self):
        self.assertTrue(check_types("اطبع(غير_موجود)"))

    def test_checker_function_signature(self):
        errors = check_types('دالة جمع(أ: رقم): رقم { ارجع أ }\nاطبع(جمع("س"))')
        self.assertEqual(len(errors), 1)


class TestAsyncAndErrors(unittest.TestCase):
    def test_async_await(self):
        code = "غير_متزامنة دالة اجلب() { ارجع 42 }\nعرّف مهمة = اجلب()\nاطبع(نوع(مهمة))\nاطبع(انتظر مهمة)"
        self.assertEqual(run(code), ["مهمة", "42"])

    def test_async_fast_parity(self):
        code = "غير_متزامنة دالة اجلب() { ارجع 42 }\nاطبع(انتظر اجلب())"
        self.assertEqual(run_f(code), ["42"])

    def test_throw_catch_finally(self):
        code = 'حاول { ارمي "مشكلة" } امسك هـ { اطبع("مسكنا:", هـ) } أخيراً { اطبع("انتهى") }'
        self.assertEqual(run(code), ["مسكنا: مشكلة", "انتهى"])
        self.assertEqual(run_f(code), ["مسكنا: مشكلة", "انتهى"])

    def test_finally_without_catch(self):
        code = "عرّف س = 0\nحاول { س = 1 } أخيراً { س = س + 10 }\nاطبع(س)"
        self.assertEqual(run(code), ["11"])

    def test_const(self):
        self.assertEqual(run("ثابت حد = 10\nاطبع(حد)"), ["10"])
        with self.assertRaises(SadError):
            run("ثابت حد = 10\nحد = 11")

    def test_compound_assign(self):
        code = "عرّف س = 10\nس += 5\nس -= 3\nس *= 2\nاطبع(س)"
        self.assertEqual(run(code), ["24"])
        self.assertEqual(run_f(code), ["24"])

    def test_assert_builtin(self):
        self.assertEqual(run('تأكد(1 < 2، "يجب")\nاطبع("تمام")'), ["تمام"])
        with self.assertRaises(SadError):
            run('تأكد(خطأ، "فشل")')


class TestStdlibV02(unittest.TestCase):
    def test_higher_order(self):
        code = ("دالة مربع(ن) { ارجع ن * ن }\n"
                "دالة زوجي(ن) { ارجع ن % 2 == 0 }\n"
                "اطبع(طبق(مربع، [1، 2، 3]))\n"
                "اطبع(صفّي(زوجي، [1، 2، 3، 4]))\n"
                "اطبع(متوسط([2، 4، 6]))")
        self.assertEqual(run(code), ["[1، 4، 9]", "[2، 4]", "4"])
        self.assertEqual(run_f(code), run(code))

    def test_new_modules(self):
        code = ("استورد إحصاء\nاستورد تشفير\nاستورد نمط\n"
                "اطبع(إحصاء.وسيط([1، 3، 5]))\n"
                "اطبع(طول(تشفير.بصمة(\"صاد\")))\n"
                "اطبع(نمط.يطابق(\"[0-9]+\", \"123\"))")
        self.assertEqual(run(code), ["3", "64", "صحيح"])
        self.assertEqual(run_f(code), run(code))

    def test_template_and_list_ops(self):
        code = ('اطبع(قالب("مرحباً {الاسم}", {"الاسم": "أحمد"}))\n'
                "عرّف ق = [3، 1، 2، 2]\nاطبع(فريد(ق))\nاطبع(كلها([صحيح، صحيح]))")
        self.assertEqual(run(code), ["مرحباً أحمد", "[3، 1، 2]", "صحيح"])


class TestNativeCpp(unittest.TestCase):
    FIB = ("دالة فيب(ن) {\n إذا ن < 2 { ارجع ن }\n ارجع فيب(ن - 1) + فيب(ن - 2)\n}\n"
           "اطبع(فيب(20))\n")

    def test_transpile_contains_cpp(self):
        cpp = transpile_cpp(self.FIB)
        self.assertIn("long long", cpp)
        self.assertIn("int main()", cpp)

    @unittest.skipUnless(shutil.which("g++"), "g++ غير موجود")
    def test_native_fib(self):
        from alsad import run_native
        out = []
        self.assertEqual(run_native(self.FIB, out=out.append), 0)
        self.assertEqual(out, ["6765"])

    @unittest.skipUnless(shutil.which("g++"), "g++ غير موجود")
    def test_native_oop_and_strings(self):
        from alsad import run_native
        code = ("صنف نقطة {\n دالة إنشاء(هذا، س، ص) { هذا.س = س\n هذا.ص = ص }\n"
                " دالة مسافة(هذا) { ارجع جذر(هذا.س * هذا.س + هذا.ص * هذا.ص) }\n}\n"
                "عرّف ن = نقطة(3، 4)\nاطبع(ن.مسافة())\nاطبع(\"النقطة: \" + ن.س)")
        out = []
        self.assertEqual(run_native(code, out=out.append), 0)
        self.assertEqual(out, ["5", "النقطة: 3"])

    @unittest.skipUnless(shutil.which("g++"), "g++ غير موجود")
    def test_native_loop_and_list(self):
        from alsad import run_native
        code = ("عرّف م = 0\nكرر i من 1 إلى 100 { م += i }\nاطبع(م)\n"
                "عرّف ق = [5، 2، 8]\nأضف(ق، 1)\nاطبع(مجموع(ق)، أكبر(ق))")
        out = []
        self.assertEqual(run_native(code, out=out.append), 0)
        self.assertEqual(out, ["5050", "16 8"])


if __name__ == "__main__":
    unittest.main()
