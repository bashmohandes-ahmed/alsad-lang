"""المترجم السريع للغة الصاد: يحوّل كود الصاد إلى Python ثم ينفّذه.

هذا يعطي سرعة قريبة من Python نفسها بدل تفسير شجرة AST عقدةً عقدة.
"""
from __future__ import annotations

import json
import math
import os
import random
import time
import urllib.request

from .core import Parser, display, tokenize

BUILTIN_NAMES = {
    "اطبع", "طول", "نص", "رقم", "نوع", "أضف", "أدخل", "ادخل", "مفاتيح", "قيم",
    "يحتوي", "كبير", "صغير", "قسم", "اجمع", "استبدل", "يبدأ_ب", "ينتهي_ب",
    "جذر", "مطلق", "تقريب", "أرضية", "سقف", "جيب", "جيب_تمام", "ظل",
    "لوغاريتم", "ط", "عشوائي", "رتب", "اعكس", "مجموع", "أكبر", "أصغر",
    "مدى", "اقرأ_ملف", "اكتب_ملف", "أضف_لملف",
}


def _range_inclusive(start, end, step):
    return range(start, end + (1 if step > 0 else -1), step)


def runtime_namespace(out=None, input_fn=input):
    emit = out or (lambda s: print(s))
    return {
        "_مدى_شامل": _range_inclusive,
        "اطبع": lambda *a: emit(" ".join(display(x) for x in a)),
        "طول": len, "نص": display,
        "رقم": lambda x: float(x) if "." in str(x) else int(x),
        "نوع": lambda x: {bool: "منطقي", int: "رقم", float: "رقم", str: "نص",
                           list: "قائمة", dict: "قاموس", type(None): "فارغ"}.get(type(x), "دالة"),
        "أضف": lambda lst, x: lst.append(x),
        "أدخل": lambda prompt="": input_fn(str(prompt)),
        "ادخل": lambda prompt="": input_fn(str(prompt)),
        "مفاتيح": lambda d: list(d.keys()), "قيم": lambda d: list(d.values()),
        "يحتوي": lambda c, x: x in c,
        "كبير": lambda s: str(s).upper(), "صغير": lambda s: str(s).lower(),
        "قسم": lambda s, sep=None: str(s).split(sep) if sep else str(s).split(),
        "اجمع": lambda sep, lst: str(sep).join(display(x) for x in lst),
        "استبدل": lambda s, a, b: str(s).replace(str(a), str(b)),
        "يبدأ_ب": lambda s, p: str(s).startswith(str(p)),
        "ينتهي_ب": lambda s, p: str(s).endswith(str(p)),
        "جذر": math.sqrt, "مطلق": abs, "تقريب": round,
        "أرضية": math.floor, "سقف": math.ceil, "جيب": math.sin,
        "جيب_تمام": math.cos, "ظل": math.tan, "لوغاريتم": math.log,
        "ط": math.pi, "عشوائي": random.random,
        "رتب": lambda lst: sorted(lst), "اعكس": lambda lst: list(reversed(lst)),
        "مجموع": sum, "أكبر": max, "أصغر": min,
        "مدى": lambda a, b=None: list(range(a)) if b is None else list(range(a, b)),
        "اقرأ_ملف": lambda path: open(path, encoding="utf-8").read(),
        "اكتب_ملف": lambda path, text: open(path, "w", encoding="utf-8").write(str(text)),
        "أضف_لملف": lambda path, text: open(path, "a", encoding="utf-8").write(str(text)),
    }


STDLIB = {
    "رياضيات": {"جذر": math.sqrt, "مطلق": abs, "تقريب": round, "أرضية": math.floor,
                "سقف": math.ceil, "جيب": math.sin, "جيب_تمام": math.cos, "ط": math.pi},
    "نصوص": {"كبير": lambda s: str(s).upper(), "صغير": lambda s: str(s).lower(),
             "قسم": lambda s, sep=None: str(s).split(sep) if sep else str(s).split(),
             "اجمع": lambda sep, lst: str(sep).join(display(x) for x in lst)},
    "قوائم": {"رتب": lambda lst: sorted(lst), "اعكس": lambda lst: list(reversed(lst)),
              "مجموع": sum, "أكبر": max, "أصغر": min},
    "وقت": {"الآن": time.time, "نام": time.sleep},
    "جيبسون": {"حلل": json.loads, "نص": lambda obj: json.dumps(obj, ensure_ascii=False)},
    "json": {"حلل": json.loads, "نص": lambda obj: json.dumps(obj, ensure_ascii=False)},
    "ويب": {"اجلب": lambda url: urllib.request.urlopen(url, timeout=15).read().decode("utf-8", "replace")},
    "ملفات": {"اقرأ": lambda path: open(path, encoding="utf-8").read(),
              "اكتب": lambda path, text: open(path, "w", encoding="utf-8").write(str(text)),
              "يوجد": os.path.exists},
}


class Compiler:
    def __init__(self, base_dir=None):
        self.lines: list[str] = []
        self.base_dir = base_dir or os.getcwd()
        self._imported: set[str] = set()

    def compile(self, source: str) -> str:
        self.block(Parser(tokenize(source)).parse(), 0)
        return "\n".join(self.lines) + "\n"

    def emit(self, indent, text):
        self.lines.append("    " * indent + text)

    def block(self, statements, indent):
        if not statements:
            self.emit(indent, "pass")
            return
        for stmt in statements:
            self.stmt(stmt, indent)

    def stmt(self, stmt, indent):
        kind = stmt[0]
        if kind == "import":
            target = stmt[2]
            if target in STDLIB:
                self.emit(indent, f"{target} = _مكتبة({target!r})")
                return
            path = target if os.path.isabs(target) else os.path.join(self.base_dir, target)
            if not os.path.exists(path) and not path.endswith(".sad"):
                path += ".sad"
            real = os.path.realpath(path)
            if real in self._imported:
                return
            self._imported.add(real)
            with open(real, encoding="utf-8") as fh:
                sub = Compiler(base_dir=os.path.dirname(real))
                sub._imported = self._imported
                sub.block(Parser(tokenize(fh.read())).parse(), indent)
                self.lines.extend(sub.lines)
        elif kind == "let":
            self.emit(indent, f"{stmt[2]} = {self.expr(stmt[3])}")
        elif kind == "assign":
            self.emit(indent, f"{self.expr(stmt[2])} = {self.expr(stmt[3])}")
        elif kind == "expr":
            self.emit(indent, self.expr(stmt[2]))
        elif kind == "if":
            self.emit(indent, f"if {self.expr(stmt[2])}:")
            self.block(stmt[3], indent + 1)
            if stmt[4]:
                self.emit(indent, "else:")
                self.block(stmt[4], indent + 1)
        elif kind == "while":
            self.emit(indent, f"while {self.expr(stmt[2])}:")
            self.block(stmt[3], indent + 1)
        elif kind == "for":
            self.emit(indent, f"for {stmt[2]} in _مدى_شامل({self.expr(stmt[3])}, {self.expr(stmt[4])}, {self.expr(stmt[5])}):")
            self.block(stmt[6], indent + 1)
        elif kind == "foreach":
            self.emit(indent, f"for {stmt[2]} in {self.expr(stmt[3])}:")
            self.block(stmt[4], indent + 1)
        elif kind == "try":
            self.emit(indent, "try:")
            self.block(stmt[2], indent + 1)
            self.emit(indent, "except Exception as _خطأ_داخلي:")
            self.emit(indent + 1, f"{stmt[3]} = str(_خطأ_داخلي)")
            self.block(stmt[4], indent + 1)
        elif kind == "func":
            self.emit(indent, f"def {stmt[2]}({', '.join(stmt[3])}):")
            self.block(stmt[4], indent + 1)
        elif kind == "return":
            self.emit(indent, f"return {self.expr(stmt[2]) if stmt[2] else 'None'}")
        elif kind in ("break", "continue"):
            self.emit(indent, kind)

    def expr(self, expr) -> str:
        kind = expr[0]
        if kind == "lit":
            return repr(expr[2])
        if kind == "var":
            return expr[2]
        if kind == "list":
            return "[" + ", ".join(self.expr(x) for x in expr[2]) + "]"
        if kind == "dict":
            return "{" + ", ".join(f"{self.expr(k)}: {self.expr(v)}" for k, v in expr[2]) + "}"
        if kind == "not":
            return f"(not {self.expr(expr[2])})"
        if kind == "neg":
            return f"(-{self.expr(expr[2])})"
        if kind in ("and", "or"):
            return f"({self.expr(expr[2])} {kind} {self.expr(expr[3])})"
        if kind == "index":
            return f"{self.expr(expr[2])}[{self.expr(expr[3])}]"
        if kind == "call":
            return f"{self.expr(expr[2])}({', '.join(self.expr(a) for a in expr[3])})"
        if kind == "bin":
            op = expr[2]
            if op == "/":
                return f"({self.expr(expr[3])} / {self.expr(expr[4])})"
            return f"({self.expr(expr[3])} {op} {self.expr(expr[4])})"
        raise ValueError(f"unknown node {kind}")


def compile_source(source: str, base_dir=None) -> str:
    return Compiler(base_dir=base_dir).compile(source)


def run_fast(source: str, out=None, input_fn=input, base_dir=None) -> dict:
    namespace = runtime_namespace(out=out, input_fn=input_fn)
    namespace["_مكتبة"] = lambda name: STDLIB[name]
    code = compile(compile_source(source, base_dir=base_dir), "<alsad>", "exec")
    exec(code, namespace)  # noqa: S102 - executing the user's own Al-Sad program
    return namespace
