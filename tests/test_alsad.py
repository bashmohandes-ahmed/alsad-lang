import unittest

from alsad import SadError, run_fast, run_source


def run(code):
    out = []
    run_source(code, out=out.append)
    return out


class TestAlSad(unittest.TestCase):
    def test_hello(self):
        self.assertEqual(run('اطبع("مرحباً بالعالم")'), ["مرحباً بالعالم"])

    def test_variable_and_arithmetic(self):
        self.assertEqual(run("عرّف س = 6\nعرّف ص = 7\nاطبع(س * ص)"), ["42"])

    def test_arabic_digits(self):
        self.assertEqual(run("اطبع(٢ + ٣)"), ["5"])

    def test_precedence_and_power(self):
        self.assertEqual(run("اطبع(2 + 3 * 4)\nاطبع(2 ** 10)"), ["14", "1024"])

    def test_string_concat(self):
        self.assertEqual(run('عرّف ا = "أحمد"\nاطبع("أهلاً " + ا)'), ["أهلاً أحمد"])

    def test_if_else(self):
        code = 'عرّف ن = 10\nإذا ن > 5 { اطبع("كبير") } وإلا { اطبع("صغير") }'
        self.assertEqual(run(code), ["كبير"])

    def test_else_if(self):
        code = 'عرّف ن = 3\nإذا ن == 1 { اطبع("واحد") } وإلا إذا ن == 3 { اطبع("ثلاثة") } وإلا { اطبع("غير") }'
        self.assertEqual(run(code), ["ثلاثة"])

    def test_while(self):
        code = "عرّف i = 1\nعرّف م = 0\nبينما i <= 5 {\n م = م + i\n i = i + 1\n}\nاطبع(م)"
        self.assertEqual(run(code), ["15"])

    def test_for_inclusive(self):
        self.assertEqual(run("كرر i من 1 إلى 3 { اطبع(i) }"), ["1", "2", "3"])

    def test_for_step_and_break(self):
        code = "كرر i من 0 إلى 20 خطوة 5 {\n إذا i == 10 { توقف }\n اطبع(i)\n}"
        self.assertEqual(run(code), ["0", "5"])

    def test_function_and_return(self):
        code = "دالة مربع(ن) { ارجع ن * ن }\nاطبع(مربع(9))"
        self.assertEqual(run(code), ["81"])

    def test_recursion_fibonacci(self):
        code = ("دالة فيب(ن) {\n إذا ن < 2 { ارجع ن }\n"
                " ارجع فيب(ن - 1) + فيب(ن - 2)\n}\nاطبع(فيب(10))")
        self.assertEqual(run(code), ["55"])

    def test_lists(self):
        code = "عرّف ق = [10، 20، 30]\nأضف(ق، 40)\nاطبع(طول(ق))\nاطبع(ق[1])\nق[0] = 99\nاطبع(ق[0])"
        self.assertEqual(run(code), ["4", "20", "99"])

    def test_logic(self):
        self.assertEqual(run("اطبع(صحيح و خطأ)\nاطبع(صحيح أو خطأ)\nاطبع(ليس صحيح)"),
                         ["خطأ", "صحيح", "خطأ"])

    def test_comparison(self):
        self.assertEqual(run("اطبع(5 >= 5)\nاطبع(5 != 5)"), ["صحيح", "خطأ"])

    def test_builtins(self):
        self.assertEqual(run('اطبع(نوع(5))\nاطبع(نوع("س"))\nاطبع(طول("سلام"))'),
                         ["رقم", "نص", "4"])

    def test_comments_and_semicolons(self):
        self.assertEqual(run("# تعليق\nاطبع(1); اطبع(2) // آخر"), ["1", "2"])

    def test_undefined_variable_error(self):
        with self.assertRaises(SadError):
            run("اطبع(غير_موجود)")

    def test_division_by_zero_error(self):
        with self.assertRaises(SadError):
            run("اطبع(1 / 0)")

    def test_syntax_error(self):
        with self.assertRaises(SadError):
            run("عرّف = 5")



class TestAlSadFeatures(unittest.TestCase):
    def test_dict(self):
        code = 'عرّف شخص = {"الاسم": "أحمد"، "العمر": 21}\nاطبع(شخص["الاسم"])\nشخص["العمر"] = 22\nاطبع(شخص["العمر"])\nاطبع(طول(مفاتيح(شخص)))'
        self.assertEqual(run(code), ["أحمد", "22", "2"])

    def test_foreach(self):
        code = "عرّف م = 0\nلكل ن في [1، 2، 3، 4] {\n م = م + ن\n}\nاطبع(م)"
        self.assertEqual(run(code), ["10"])

    def test_strings_and_math(self):
        code = 'اطبع(كبير("sad"))\nاطبع(قسم("أ ب ج"))\nاطبع(جذر(144))\nاطبع(أكبر([3، 9، 4]))'
        self.assertEqual(run(code), ["SAD", '["أ"، "ب"، "ج"]', "12", "9"])

    def test_try_catch(self):
        code = 'حاول {\n اطبع(1 / 0)\n} امسك خطأ_ما {\n اطبع("تم الإمساك")\n}'
        self.assertEqual(run(code), ["تم الإمساك"])

    def test_fast_compiler_matches(self):
        code = ("دالة فيب(ن) {\n إذا ن < 2 { ارجع ن }\n ارجع فيب(ن - 1) + فيب(ن - 2)\n}\n"
                "عرّف م = 0\nكرر i من 1 إلى 100 { م = م + i }\nاطبع(فيب(15))\nاطبع(م)")
        fast_out = []
        run_fast(code, out=fast_out.append)
        self.assertEqual(fast_out, run(code))
        self.assertEqual(fast_out, ["610", "5050"])

    def test_file_roundtrip(self):
        import os, tempfile
        path = os.path.join(tempfile.mkdtemp(), "x.txt")
        code = f'اكتب_ملف("{path}"، "سلام")\nاطبع(اقرأ_ملف("{path}"))'
        self.assertEqual(run(code), ["سلام"])



class TestAlSadModules(unittest.TestCase):
    def test_stdlib_and_dot(self):
        code = "استورد رياضيات\nاستورد جيبسون\nاطبع(رياضيات.جذر(49))\nعرّف د = جيبسون.حلل(\"{\\\"س\\\": 5}\")\nاطبع(د[\"س\"])"
        self.assertEqual(run(code), ["7", "5"])

    def test_import_file_module(self):
        import os, tempfile
        from alsad import Interpreter
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "mod.sad"), "w", encoding="utf-8") as fh:
            fh.write("دالة ثلاثي(ن) { ارجع ن * 3 }\n")
        out = []
        Interpreter(out=out.append, base_dir=folder).run('استورد "mod.sad"\nاطبع(ثلاثي(14))')
        self.assertEqual(out, ["42"])

    def test_fast_import_stdlib(self):
        out = []
        run_fast("استورد رياضيات\nاطبع(رياضيات.جذر(16))", out=out.append)
        self.assertEqual(out, ["4"])


if __name__ == "__main__":
    unittest.main()
