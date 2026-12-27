"""المترجم السريع للغة الصاد: يحوّل كود الصاد إلى Python ثم ينفّذه.

هذا يعطي سرعة قريبة من Python نفسها بدل تفسير شجرة AST عقدةً عقدة.
"""
from __future__ import annotations

import asyncio
import math
import os
import random
import re
import statistics
import time
from types import SimpleNamespace

from .icons import icon_svg as _icon_svg
from .core import (Parser, check_type, display, find_sad_module, make_stdlib,
                   sad_module_exports, tokenize, type_name)

BUILTIN_NAMES = {
    "اطبع", "طول", "نص", "رقم", "نوع", "أضف", "أدخل", "ادخل", "مفاتيح", "قيم",
    "يحتوي", "كبير", "صغير", "قسم", "اجمع", "استبدل", "يبدأ_ب", "ينتهي_ب",
    "جذر", "مطلق", "تقريب", "أرضية", "سقف", "جيب", "جيب_تمام", "ظل",
    "لوغاريتم", "ط", "عشوائي", "رتب", "اعكس", "مجموع", "أكبر", "أصغر",
    "مدى", "اقرأ_ملف", "اكتب_ملف", "أضف_لملف", "أيقونة",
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
        "نوع": lambda x: "مهمة" if asyncio.iscoroutine(x) else (type_name(x) if isinstance(x, (bool, int, float, str, list, dict, type(None))) else type(x).__name__),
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
        "_تحقق_نوع": check_type,
        "تأكد": lambda cond, message="فشل التأكد": (_ for _ in ()).throw(Exception(str(message))) if not cond else True,
        "قالب": lambda tpl, data: re.sub(r"\{(\w+)\}", lambda m: display(data.get(m.group(1), "")), str(tpl)),
        "طبق": lambda fn, lst: [fn(x) for x in lst],
        "صفّي": lambda fn, lst: [x for x in lst if fn(x)],
        "صفي": lambda fn, lst: [x for x in lst if fn(x)],
        "اختزل": lambda fn, lst, start=None: __import__("functools").reduce(fn, lst, start) if start is not None else __import__("functools").reduce(fn, lst),
        "متوسط": statistics.mean, "وسيط": statistics.median,
        "احذف": lambda lst, i: lst.pop(i), "أدخل_عند": lambda lst, i, x: lst.insert(i, x),
        "نسخ": lambda x: list(x) if isinstance(x, list) else dict(x),
        "فريد": lambda lst: list(dict.fromkeys(lst)),
        "كلها": lambda lst: all(lst), "بعضها": lambda lst: any(lst),
        "عدّ": lambda lst, x: lst.count(x), "موضع": lambda lst, x: lst.index(x),
        "قص": lambda s: str(s).strip(), "عكس_نص": lambda s: str(s)[::-1],
        "نام": time.sleep, "الآن": time.time,
        "اقرأ_ملف": lambda path: open(path, encoding="utf-8").read(),
        "اكتب_ملف": lambda path, text: open(path, "w", encoding="utf-8").write(str(text)),
        "أضف_لملف": lambda path, text: open(path, "a", encoding="utf-8").write(str(text)),
        "أيقونة": lambda name, size=24, color="currentColor": _icon_svg(name, size, color),
    }


STDLIB = {name: SimpleNamespace(**lib) for name, lib in make_stdlib().items()}


class Compiler:
    def __init__(self, base_dir=None):
        self.lines: list[str] = []
        self.base_dir = base_dir or os.getcwd()
        self._imported: set[str] = set()
        self._module_counter = 0
        self.has_await = False
        self.ret_types: list = []

    def compile(self, source: str) -> str:
        self.block(Parser(tokenize(source)).parse(), 0)
        body = "\n".join(self.lines) + "\n"
        if self.has_await:
            indented = "\n".join("    " + ln if ln.strip() else ln for ln in body.splitlines())
            body = ("async def _رئيسي_صاد():\n" + indented +
                    "\nimport asyncio as _asyncio\n_asyncio.run(_رئيسي_صاد())\n")
        return body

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
            sad_path = find_sad_module(target, self.base_dir)
            if sad_path is not None:
                if sad_path in self._imported:
                    return
                self._imported.add(sad_path)
                with open(sad_path, encoding="utf-8") as fh:
                    body = Parser(tokenize(fh.read())).parse()
                exports = sad_module_exports(body)
                self._module_counter += 1
                builder = f"_بناء_وحدة_{self._module_counter}"
                self.emit(indent, f"def {builder}():")
                sub = Compiler(base_dir=os.path.dirname(sad_path))
                sub._imported = self._imported
                sub._module_counter = self._module_counter
                sub.block(body, indent + 1)
                self._module_counter = sub._module_counter
                self.lines.extend(sub.lines)
                pairs = ", ".join(f"{name!r}: {name}" for name in exports)
                self.emit(indent + 1, f"return _وحدة({{{pairs}}})")
                self.emit(indent, f"{target} = {builder}()")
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
            value = self.expr(stmt[3])
            if stmt[4]:
                value = f"_تحقق_نوع({value}, {stmt[4]!r}, {stmt[1]}, {stmt[2]!r})"
            self.emit(indent, f"{stmt[2]} = {value}")
        elif kind == "class":
            base = f"({stmt[3]})" if stmt[3] else ""
            self.emit(indent, f"class {stmt[2]}{base}:")
            if not stmt[4]:
                self.emit(indent + 1, "pass")
            for method in stmt[4]:
                self.method(method, indent + 1)
        elif kind == "greeting":
            self.emit(indent, "اطبع('وعليكم السلام ورحمة الله وبركاته')" if stmt[2] else "اطبع('وعليكم السلام')")
        elif kind == "throw":
            self.emit(indent, f"raise Exception({self.expr(stmt[2])})")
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
            if stmt[4]:
                self.emit(indent, "except Exception as _خطأ_داخلي:")
                self.emit(indent + 1, f"{stmt[3]} = _خطأ_داخلي.args[0] if _خطأ_داخلي.args else str(_خطأ_داخلي)")
                self.block(stmt[4], indent + 1)
            if stmt[5]:
                self.emit(indent, "finally:")
                self.block(stmt[5], indent + 1)
        elif kind == "func":
            self.function(stmt, indent)
        elif kind == "return":
            value = self.expr(stmt[2]) if stmt[2] else "None"
            ret = self.ret_types[-1] if self.ret_types else None
            if ret:
                value = f"_تحقق_نوع({value}, {ret!r}, {stmt[1]}, 'النتيجة')"
            self.emit(indent, f"return {value}")
        elif kind in ("break", "continue"):
            self.emit(indent, kind)

    def function(self, stmt, indent, name=None, params=None):
        params = stmt[3] if params is None else params
        prefix = "async def" if stmt[6] else "def"
        self.emit(indent, f"{prefix} {name or stmt[2]}({', '.join(p for p, _ in params)}):")
        for pname, ptype in params:
            if ptype and pname != "self":
                self.emit(indent + 1, f"_تحقق_نوع({pname}, {ptype!r}, {stmt[1]}, {pname!r})")
        self.ret_types.append(stmt[5])
        self.block(stmt[4], indent + 1)
        self.ret_types.pop()

    def method(self, stmt, indent):
        name = "__init__" if stmt[2] in ("إنشاء", "انشاء") else stmt[2]
        params = [("self" if p == "هذا" else p, t) for p, t in stmt[3]]
        self.function(stmt, indent, name=name, params=params)

    def expr(self, expr) -> str:
        kind = expr[0]
        if kind == "lit":
            return repr(expr[2])
        if kind == "var":
            return "self" if expr[2] == "هذا" else expr[2]
        if kind == "attr":
            return f"{self.expr(expr[2])}.{expr[3]}"
        if kind == "await":
            self.has_await = True
            return f"(await {self.expr(expr[2])})"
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
            if expr[3][0] == "lit" and expr[4][0] == "lit" and op in ("+", "-", "*", "**"):
                try:
                    folded = {"+" : lambda a, b: a + b, "-": lambda a, b: a - b,
                              "*": lambda a, b: a * b, "**": lambda a, b: a ** b}[op](expr[3][2], expr[4][2])
                    return repr(folded)
                except Exception:
                    pass
            if op == "/":
                return f"({self.expr(expr[3])} / {self.expr(expr[4])})"
            return f"({self.expr(expr[3])} {op} {self.expr(expr[4])})"
        raise ValueError(f"unknown node {kind}")


def compile_source(source: str, base_dir=None) -> str:
    return Compiler(base_dir=base_dir).compile(source)


def run_fast(source: str, out=None, input_fn=input, base_dir=None) -> dict:
    namespace = runtime_namespace(out=out, input_fn=input_fn)
    namespace["_مكتبة"] = lambda name: STDLIB[name]
    namespace["_وحدة"] = lambda d: SimpleNamespace(**d)
    code = compile(compile_source(source, base_dir=base_dir), "<alsad>", "exec")
    exec(code, namespace)  # noqa: S102 - executing the user's own Al-Sad program
    return namespace
