"""اختبارات دفعة الويب والبيانات: 10 مكتبات جديدة (الإجمالي 83 وحدة .sad)."""
import glob
import os
import unittest

from alsad.compiler import run_fast
from alsad.core import Interpreter
from alsad.vm import run_bytecode


def all_modes(code):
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


class Test83Libraries(unittest.TestCase):
    def assert_modes(self, code, expected):
        for out in all_modes(code):
            self.assertEqual(out, expected)

    def test_count_is_83(self):
        folder = os.path.join(os.path.dirname(__file__), "..", "alsad", "مكتبة")
        self.assertEqual(len(glob.glob(os.path.join(folder, "*.sad"))), 83)

    def test_web_batch(self):
        self.assert_modes("""
استورد جلسات
استورد كعكات
استورد ترويسات
استورد قوالب_متقدمة
استورد تنقل
عرّف ج = جلسات.إنشاء_جلسة("أحمد"، 0، 100)
اطبع(جلسات.متبقي(ج، 30)، جلسات.نسبة_مستهلكة(ج، 25)، جلسات.هل_منتهية(ج، 100))
اطبع(كعكات.قيمة("a=1; b=2"، "b")، كعكات.عدد("a=1; b=2")، كعكات.هل_آمنة(كعكات.بناء_آمن("s"، "x"، 1)))
اطبع(ترويسات.نوع_محتوى("json")، ترويسات.هل_نجاح(200)، ترويسات.سطر_حالة(404))
اطبع(قوالب_متقدمة.عرض("مرحباً {{اسم}}"، {"اسم": "<أحمد>"}))
اطبع(تنقل.أب("/a/b/c")، تنقل.صفحات(95، 10)، تنقل.نطاق_صفحات(5، 10))
""", ["70 25 صحيح", "2 2 صحيح",
      "application/json صحيح HTTP/1.1 404 Not Found",
      "مرحباً &lt;أحمد&gt;", "/a/b 10 [3، 4، 5، 6، 7]"])

    def test_data_batch(self):
        self.assert_modes("""
استورد خرائط_موقع
استورد تغذية
استورد تعليقات
استورد جداول_متقدمة
استورد استعلامات
اطبع(خرائط_موقع.عدد_روابط(خرائط_موقع.فريدة(["x"، "x"، "y"]))، خرائط_موقع.هل_صالحة(["x"]))
اطبع(تغذية.عدد_كلمات("واحد اثنان ثلاثة")، تغذية.ملخص("abcdef"، 3))
عرّف ت = تعليقات.اعتماد(تعليقات.إنشاء("سارة"، "رائع"))
اطبع(طول(تعليقات.معتمدة([ت]))، تعليقات.هل_مزعج("http://x"))
عرّف صفوف = [{"اسم": "أ"، "درجة": 10}، {"اسم": "ب"، "درجة": 20}]
اطبع(جداول_متقدمة.مجموع_عمود(صفوف، "درجة")، جداول_متقدمة.أكبر_صف(صفوف، "درجة")["اسم"])
اطبع(استعلامات.عدد_حسب(صفوف، "درجة"، 20)، استعلامات.ترتيب_تنازلي_قيم([1، 3، 2]))
""", ["2 صحيح", "3 abc...", "1 صحيح", "30 ب", "1 [3، 2، 1]"])


if __name__ == "__main__":
    unittest.main()
