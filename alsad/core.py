"""لغة الصاد (Al-Sad) — a small, easy Arabic programming language.

Zero-dependency tree-walking interpreter written in Python.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

KEYWORDS = {
    "عرّف": "LET", "عرف": "LET", "let": "LET",
    "إذا": "IF", "اذا": "IF", "if": "IF",
    "وإلا": "ELSE", "والا": "ELSE", "else": "ELSE",
    "بينما": "WHILE", "while": "WHILE",
    "كرر": "FOR", "كرّر": "FOR", "for": "FOR",
    "من": "FROM", "إلى": "TO", "الى": "TO", "خطوة": "STEP",
    "دالة": "FUNC", "func": "FUNC",
    "ارجع": "RETURN", "أرجع": "RETURN", "return": "RETURN",
    "توقف": "BREAK", "توقّف": "BREAK", "break": "BREAK",
    "أكمل": "CONTINUE", "اكمل": "CONTINUE", "continue": "CONTINUE",
    "صحيح": "TRUE", "خطأ": "FALSE", "فارغ": "NONE",
    "و": "AND", "أو": "OR", "او": "OR", "ليس": "NOT",
    "لكل": "FOREACH", "في": "IN", "حاول": "TRY", "امسك": "CATCH", "استورد": "IMPORT",
}
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


class SadError(Exception):
    def __init__(self, message: str, line: int | None = None):
        self.line = line
        super().__init__(f"خطأ في السطر {line}: {message}" if line else f"خطأ: {message}")


@dataclass
class Token:
    type: str
    value: Any
    line: int


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    i, line, n = 0, 1, len(source)
    while i < n:
        ch = source[i]
        if ch in " \t\r":
            i += 1; continue
        if ch == "\n":
            tokens.append(Token("NEWLINE", "\n", line)); line += 1; i += 1; continue
        if ch == "#" or source.startswith("//", i):
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch in "\"'":
            quote, start_line, i, buf = ch, line, i + 1, []
            while i < n and source[i] != quote:
                if source[i] == "\\" and i + 1 < n:
                    i += 1
                    buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}.get(source[i], source[i]))
                else:
                    if source[i] == "\n":
                        line += 1
                    buf.append(source[i])
                i += 1
            if i >= n:
                raise SadError("نص غير مغلق", start_line)
            i += 1
            tokens.append(Token("STRING", "".join(buf), start_line)); continue
        if ch.isdigit():
            start = i
            while i < n and (source[i].isdigit() or source[i] == "."):
                i += 1
            text = source[start:i].translate(ARABIC_DIGITS)
            try:
                value = float(text) if "." in text else int(text)
            except ValueError:
                raise SadError(f"رقم غير صالح: {text}", line)
            tokens.append(Token("NUMBER", value, line)); continue
        if ch == "_" or ch.isalpha():
            start = i
            while i < n and (source[i] == "_" or source[i].isalnum() or source[i] in "ًٌٍَُِّْ"):
                i += 1
            word = source[start:i]
            tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line)); continue
        two = source[i:i+2]
        if two in ("==", "!=", "<=", ">=", "**"):
            tokens.append(Token(two, two, line)); i += 2; continue
        if ch in "+-*/%=<>(){}[],;:!.":
            tokens.append(Token(ch, ch, line)); i += 1; continue
        if ch in "،؛":
            tokens.append(Token("," if ch == "،" else ";", ch, line)); i += 1; continue
        raise SadError(f"حرف غير معروف: {ch}", line)
    tokens.append(Token("EOF", None, line))
    return tokens


# AST nodes are tuples: (kind, line, ...)
class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens, self.pos = tokens, 0

    @property
    def cur(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        tok = self.cur
        if tok.type != "EOF":
            self.pos += 1
        return tok

    def match(self, *types: str) -> Token | None:
        if self.cur.type in types:
            return self.advance()
        return None

    def expect(self, type_: str, msg: str) -> Token:
        if self.cur.type != type_:
            raise SadError(msg, self.cur.line)
        return self.advance()

    def skip_separators(self):
        while self.cur.type in ("NEWLINE", ";"):
            self.advance()

    def parse(self):
        body = self.statements(top=True)
        self.expect("EOF", "نهاية غير متوقعة")
        return body

    def statements(self, top=False):
        out = []
        self.skip_separators()
        while self.cur.type not in ("EOF", "}"):
            out.append(self.statement())
            if self.cur.type not in ("NEWLINE", ";", "}", "EOF"):
                raise SadError("توقعت نهاية السطر", self.cur.line)
            self.skip_separators()
        if not top and self.cur.type == "EOF":
            raise SadError("توقعت } لإغلاق الكتلة", self.cur.line)
        return out

    def block(self):
        self.skip_separators()
        self.expect("{", "توقعت { لبدء الكتلة")
        body = self.statements()
        self.expect("}", "توقعت } لإغلاق الكتلة")
        return body

    def statement(self):
        tok = self.cur
        if tok.type == "LET":
            self.advance()
            name = self.expect("IDENT", "توقعت اسم متغير بعد عرّف").value
            self.expect("=", "توقعت = بعد اسم المتغير")
            return ("let", tok.line, name, self.expression())
        if tok.type == "IF":
            self.advance(); cond = self.expression(); then = self.block()
            otherwise = []
            save = self.pos
            self.skip_separators()
            if self.match("ELSE"):
                otherwise = [self.statement()] if self.cur.type == "IF" else self.block()
            else:
                self.pos = save
            return ("if", tok.line, cond, then, otherwise)
        if tok.type == "WHILE":
            self.advance(); cond = self.expression()
            return ("while", tok.line, cond, self.block())
        if tok.type == "FOR":
            self.advance()
            name = self.expect("IDENT", "توقعت اسم متغير بعد كرر").value
            self.expect("FROM", "توقعت من")
            start = self.expression()
            self.expect("TO", "توقعت إلى")
            end = self.expression()
            step = self.expression() if self.match("STEP") else ("lit", tok.line, 1)
            return ("for", tok.line, name, start, end, step, self.block())
        if tok.type == "FUNC":
            self.advance()
            name = self.expect("IDENT", "توقعت اسم دالة").value
            self.expect("(", "توقعت (")
            params = []
            if self.cur.type != ")":
                params.append(self.expect("IDENT", "توقعت اسم معامل").value)
                while self.match(","):
                    params.append(self.expect("IDENT", "توقعت اسم معامل").value)
            self.expect(")", "توقعت )")
            return ("func", tok.line, name, params, self.block())
        if tok.type == "RETURN":
            self.advance()
            value = None if self.cur.type in ("NEWLINE", ";", "}", "EOF") else self.expression()
            return ("return", tok.line, value)
        if tok.type in ("BREAK", "CONTINUE"):
            self.advance()
            return (tok.type.lower(), tok.line)
        if tok.type == "IMPORT":
            self.advance()
            if self.cur.type == "STRING":
                return ("import", tok.line, self.advance().value)
            name = self.expect("IDENT", "توقعت اسم وحدة أو مسار ملف بعد استورد").value
            return ("import", tok.line, name)
        if tok.type == "FOREACH":
            self.advance()
            name = self.expect("IDENT", "توقعت اسم متغير بعد لكل").value
            self.expect("IN", "توقعت في")
            iterable = self.expression()
            return ("foreach", tok.line, name, iterable, self.block())
        if tok.type == "TRY":
            self.advance(); body = self.block()
            self.skip_separators()
            self.expect("CATCH", "توقعت امسك بعد حاول")
            err = self.expect("IDENT", "توقعت اسم متغير الخطأ").value if self.cur.type == "IDENT" else "الخطأ"
            return ("try", tok.line, body, err, self.block())
        expr = self.expression()
        if self.cur.type == "=":
            if expr[0] not in ("var", "index"):
                raise SadError("لا يمكن الإسناد إلى هذا التعبير", tok.line)
            self.advance()
            return ("assign", tok.line, expr, self.expression())
        return ("expr", tok.line, expr)

    def expression(self):
        return self.or_expr()

    def or_expr(self):
        left = self.and_expr()
        while self.cur.type == "OR":
            tok = self.advance(); left = ("or", tok.line, left, self.and_expr())
        return left

    def and_expr(self):
        left = self.not_expr()
        while self.cur.type == "AND":
            tok = self.advance(); left = ("and", tok.line, left, self.not_expr())
        return left

    def not_expr(self):
        if self.cur.type in ("NOT", "!"):
            tok = self.advance(); return ("not", tok.line, self.not_expr())
        return self.comparison()

    def comparison(self):
        left = self.additive()
        while self.cur.type in ("==", "!=", "<", ">", "<=", ">="):
            tok = self.advance(); left = ("bin", tok.line, tok.type, left, self.additive())
        return left

    def additive(self):
        left = self.multiplicative()
        while self.cur.type in ("+", "-"):
            tok = self.advance(); left = ("bin", tok.line, tok.type, left, self.multiplicative())
        return left

    def multiplicative(self):
        left = self.unary()
        while self.cur.type in ("*", "/", "%"):
            tok = self.advance(); left = ("bin", tok.line, tok.type, left, self.unary())
        return left

    def unary(self):
        if self.cur.type == "-":
            tok = self.advance(); return ("neg", tok.line, self.unary())
        return self.power()

    def power(self):
        left = self.postfix()
        if self.cur.type == "**":
            tok = self.advance(); return ("bin", tok.line, "**", left, self.unary())
        return left

    def postfix(self):
        expr = self.primary()
        while True:
            if self.cur.type == "(":
                tok = self.advance(); args = []
                if self.cur.type != ")":
                    args.append(self.expression())
                    while self.match(","):
                        args.append(self.expression())
                self.expect(")", "توقعت )")
                expr = ("call", tok.line, expr, args)
            elif self.cur.type == ".":
                tok = self.advance()
                attr = self.expect("IDENT", "توقعت اسم خاصية بعد .").value
                expr = ("index", tok.line, expr, ("lit", tok.line, attr))
            elif self.cur.type == "[":
                tok = self.advance(); index = self.expression()
                self.expect("]", "توقعت ]")
                expr = ("index", tok.line, expr, index)
            else:
                return expr

    def primary(self):
        tok = self.advance()
        if tok.type in ("NUMBER", "STRING"):
            return ("lit", tok.line, tok.value)
        if tok.type == "TRUE":
            return ("lit", tok.line, True)
        if tok.type == "FALSE":
            return ("lit", tok.line, False)
        if tok.type == "NONE":
            return ("lit", tok.line, None)
        if tok.type == "IDENT":
            return ("var", tok.line, tok.value)
        if tok.type == "(":
            expr = self.expression(); self.expect(")", "توقعت )"); return expr
        if tok.type == "[":
            items = []
            if self.cur.type != "]":
                items.append(self.expression())
                while self.match(","):
                    if self.cur.type == "]":
                        break
                    items.append(self.expression())
            self.expect("]", "توقعت ]")
            return ("list", tok.line, items)
        if tok.type == "{":
            pairs = []
            if self.cur.type != "}":
                while True:
                    key = self.expression()
                    self.expect(":", "توقعت : في القاموس")
                    pairs.append((key, self.expression()))
                    if not self.match(","):
                        break
                    if self.cur.type == "}":
                        break
            self.expect("}", "توقعت } لإغلاق القاموس")
            return ("dict", tok.line, pairs)
        raise SadError(f"تعبير غير متوقع: {tok.value}", tok.line)


class ReturnSignal(Exception):
    def __init__(self, value): self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Env:
    def __init__(self, parent: "Env | None" = None):
        self.values: dict[str, Any] = {}
        self.parent = parent

    def define(self, name, value):
        self.values[name] = value

    def get(self, name, line):
        if name in self.values:
            return self.values[name]
        if self.parent:
            return self.parent.get(name, line)
        raise SadError(f"متغير غير معرّف: {name}", line)

    def set(self, name, value, line):
        if name in self.values:
            self.values[name] = value
        elif self.parent:
            self.parent.set(name, value, line)
        else:
            raise SadError(f"متغير غير معرّف: {name} — عرّفه أولاً بـ عرّف", line)


def display(value: Any) -> str:
    if value is True:
        return "صحيح"
    if value is False:
        return "خطأ"
    if value is None:
        return "فارغ"
    if isinstance(value, dict):
        return "{" + "، ".join(f'"{k}": {display(v)}' if isinstance(k, str) else f"{display(k)}: {display(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + "، ".join(display(v) if not isinstance(v, str) else f'"{v}"' for v in value) + "]"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


class SadFunction:
    def __init__(self, name, params, body, closure):
        self.name, self.params, self.body, self.closure = name, params, body, closure


class Interpreter:
    def __init__(self, out: Callable[[str], None] | None = None, input_fn=input, base_dir: str | None = None):
        self.base_dir = base_dir or os.getcwd()
        self._imported: set[str] = set()
        self.out = out or (lambda s: print(s))
        self.input_fn = input_fn
        self.globals = Env()
        for name, fn in {
            "اطبع": lambda *a: self.out(" ".join(display(x) for x in a)),
            "طول": lambda x: len(x),
            "نص": lambda x: display(x),
            "رقم": lambda x: float(x) if "." in str(x) else int(str(x).translate(ARABIC_DIGITS)),
            "نوع": lambda x: {bool: "منطقي", int: "رقم", float: "رقم", str: "نص", list: "قائمة", type(None): "فارغ", dict: "قاموس"}.get(type(x), "دالة"),
            "أضف": lambda lst, x: lst.append(x),
            "أدخل": lambda prompt="": self.input_fn(str(prompt)),
            "ادخل": lambda prompt="": self.input_fn(str(prompt)),
            "مفاتيح": lambda d: list(d.keys()), "قيم": lambda d: list(d.values()),
            "يحتوي": lambda c, x: x in c,
            "كبير": lambda s: str(s).upper(), "صغير": lambda s: str(s).lower(),
            "قسم": lambda s, sep=None: str(s).split(sep) if sep else str(s).split(),
            "اجمع": lambda sep, lst: str(sep).join(display(x) for x in lst),
            "استبدل": lambda s, a, b: str(s).replace(str(a), str(b)),
            "يبدأ_ب": lambda s, p: str(s).startswith(str(p)),
            "ينتهي_ب": lambda s, p: str(s).endswith(str(p)),
            "جذر": math.sqrt, "مطلق": abs, "تقريب": round,
            "أرضية": math.floor, "سقف": math.ceil,
            "جيب": math.sin, "جيب_تمام": math.cos, "ظل": math.tan,
            "لوغاريتم": math.log, "ط": math.pi, "عشوائي": random.random,
            "رتب": lambda lst: sorted(lst), "اعكس": lambda lst: list(reversed(lst)),
            "مجموع": lambda lst: sum(lst), "أكبر": lambda lst: max(lst), "أصغر": lambda lst: min(lst),
            "مدى": lambda a, b=None: list(range(a)) if b is None else list(range(a, b)),
            "اقرأ_ملف": lambda path: open(path, encoding="utf-8").read(),
            "اكتب_ملف": lambda path, text: open(path, "w", encoding="utf-8").write(str(text)),
            "أضف_لملف": lambda path, text: open(path, "a", encoding="utf-8").write(str(text)),
        }.items():
            self.globals.define(name, fn)

    def run(self, source: str):
        self.exec_block(Parser(tokenize(source)).parse(), self.globals)

    def exec_block(self, statements, env):
        for stmt in statements:
            self.exec_stmt(stmt, env)

    def exec_stmt(self, stmt, env):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            env.define(stmt[2], self.eval(stmt[3], env))
        elif kind == "assign":
            target, value = stmt[2], self.eval(stmt[3], env)
            if target[0] == "var":
                env.set(target[2], value, line)
            else:
                obj, index = self.eval(target[2], env), self.eval(target[3], env)
                try:
                    obj[index] = value
                except Exception:
                    raise SadError("فهرس غير صالح للإسناد", line)
        elif kind == "expr":
            self.eval(stmt[2], env)
        elif kind == "if":
            branch = stmt[3] if self.truthy(self.eval(stmt[2], env)) else stmt[4]
            self.exec_block(branch, env)
        elif kind == "while":
            while self.truthy(self.eval(stmt[2], env)):
                try:
                    self.exec_block(stmt[3], env)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
        elif kind == "for":
            _, _, name, start_e, end_e, step_e, body = stmt
            start, end, step = self.eval(start_e, env), self.eval(end_e, env), self.eval(step_e, env)
            if step == 0:
                raise SadError("خطوة التكرار لا يمكن أن تكون صفراً", line)
            value = start
            while (value <= end if step > 0 else value >= end):
                child = Env(env); child.define(name, value)
                try:
                    self.exec_block(body, child)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                value += step
        elif kind == "import":
            self.do_import(stmt[2], env, line)
        elif kind == "foreach":
            for item in self.eval(stmt[3], env):
                child = Env(env); child.define(stmt[2], item)
                try:
                    self.exec_block(stmt[4], child)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
        elif kind == "try":
            try:
                self.exec_block(stmt[2], env)
            except SadError as exc:
                child = Env(env); child.define(stmt[3], str(exc))
                self.exec_block(stmt[4], child)
        elif kind == "func":
            env.define(stmt[2], SadFunction(stmt[2], stmt[3], stmt[4], env))
        elif kind == "return":
            raise ReturnSignal(self.eval(stmt[2], env) if stmt[2] else None)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()

    def stdlib(self, name):
        libs = {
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
        return libs.get(name)

    def do_import(self, target, env, line):
        lib = self.stdlib(target)
        if lib is not None:
            env.define(target, lib)
            return
        path = target if os.path.isabs(target) else os.path.join(self.base_dir, target)
        if not os.path.exists(path) and not path.endswith(".sad"):
            path += ".sad"
        real = os.path.realpath(path)
        if real in self._imported:
            return
        if not os.path.exists(real):
            raise SadError(f"وحدة غير موجودة: {target}", line)
        self._imported.add(real)
        old = self.base_dir
        self.base_dir = os.path.dirname(real)
        try:
            with open(real, encoding="utf-8") as fh:
                self.exec_block(Parser(tokenize(fh.read())).parse(), env)
        finally:
            self.base_dir = old

    @staticmethod
    def truthy(value):
        return bool(value)

    def eval(self, expr, env):
        kind, line = expr[0], expr[1]
        if kind == "lit":
            return expr[2]
        if kind == "var":
            return env.get(expr[2], line)
        if kind == "dict":
            return {self.eval(k, env): self.eval(v, env) for k, v in expr[2]}
        if kind == "list":
            return [self.eval(x, env) for x in expr[2]]
        if kind == "not":
            return not self.truthy(self.eval(expr[2], env))
        if kind == "neg":
            return -self.eval(expr[2], env)
        if kind == "and":
            left = self.eval(expr[2], env)
            return self.eval(expr[3], env) if self.truthy(left) else left
        if kind == "or":
            left = self.eval(expr[2], env)
            return left if self.truthy(left) else self.eval(expr[3], env)
        if kind == "index":
            obj, index = self.eval(expr[2], env), self.eval(expr[3], env)
            try:
                return obj[index]
            except Exception:
                raise SadError("فهرس خارج النطاق أو غير صالح", line)
        if kind == "call":
            fn = self.eval(expr[2], env)
            args = [self.eval(a, env) for a in expr[3]]
            if isinstance(fn, SadFunction):
                if len(args) != len(fn.params):
                    raise SadError(f"الدالة {fn.name} تتوقع {len(fn.params)} معاملاً، وصلها {len(args)}", line)
                child = Env(fn.closure)
                for param, arg in zip(fn.params, args):
                    child.define(param, arg)
                try:
                    self.exec_block(fn.body, child)
                except ReturnSignal as ret:
                    return ret.value
                return None
            if callable(fn):
                try:
                    return fn(*args)
                except SadError:
                    raise
                except Exception as exc:
                    raise SadError(str(exc), line)
            raise SadError("هذا ليس دالة يمكن استدعاؤها", line)
        if kind == "bin":
            op, left, right = expr[2], self.eval(expr[3], env), self.eval(expr[4], env)
            try:
                if op == "+":
                    if isinstance(left, str) or isinstance(right, str):
                        return display(left) + display(right) if not (isinstance(left, str) and isinstance(right, str)) else left + right
                    return left + right
                if op == "-": return left - right
                if op == "*": return left * right
                if op == "/":
                    if right == 0: raise SadError("القسمة على صفر غير ممكنة", line)
                    result = left / right
                    return int(result) if float(result).is_integer() else result
                if op == "%":
                    if right == 0: raise SadError("القسمة على صفر غير ممكنة", line)
                    return left % right
                if op == "**": return left ** right
                if op == "==": return left == right
                if op == "!=": return left != right
                if op == "<": return left < right
                if op == ">": return left > right
                if op == "<=": return left <= right
                if op == ">=": return left >= right
            except SadError:
                raise
            except Exception:
                raise SadError(f"لا يمكن تنفيذ {op} على {display(left)} و {display(right)}", line)
        raise SadError("تعبير غير معروف", line)


def run_source(source: str, out=None) -> Interpreter:
    interp = Interpreter(out=out)
    interp.run(source)
    return interp


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("--version", "-v", "الإصدار"):
        print("لغة الصاد 0.1.0")
        return 0
    if argv and argv[0] in ("run", "شغّل", "شغل"):
        argv = argv[1:]
    elif argv and argv[0] in ("repl", "تفاعلي"):
        argv = []
    elif argv and argv[0] in ("check", "افحص") and len(argv) > 1:
        try:
            with open(argv[1], encoding="utf-8") as fh:
                Parser(tokenize(fh.read())).parse()
            print("سليم ✓")
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("new", "جديد") and len(argv) > 1:
        os.makedirs(argv[1], exist_ok=True)
        with open(os.path.join(argv[1], "main.sad"), "w", encoding="utf-8") as fh:
            fh.write('اطبع("مرحباً من لغة الصاد!")\n')
        print(f"تم إنشاء مشروع {argv[1]}")
        return 0
    interp = Interpreter(base_dir=os.path.dirname(os.path.abspath(argv[-1])) if argv else None)
    try:
        if argv and argv[0] in ("-h", "--help", "مساعدة"):
            print("لغة الصاد — الاستخدام: python -m alsad [--سريع] ملف.sad   أو بدون ملف للوضع التفاعلي")
            return 0
        fast = any(a in ("--fast", "--سريع", "-س") for a in argv)
        argv = [a for a in argv if a not in ("--fast", "--سريع", "-س")]
        if argv:
            with open(argv[0], encoding="utf-8") as fh:
                source = fh.read()
            if fast:
                from .compiler import run_fast
                run_fast(source, base_dir=os.path.dirname(os.path.abspath(argv[0])))
            else:
                interp.run(source)
        else:
            print("لغة الصاد — اكتب كوداً، و«خروج» للإنهاء")
            while True:
                try:
                    line = input("صاد> ")
                except EOFError:
                    break
                if line.strip() in ("خروج", "exit", "quit"):
                    break
                if line.strip():
                    try:
                        interp.run(line)
                    except SadError as exc:
                        print(exc)
    except (SadError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    except ReturnSignal:
        print("خطأ: ارجع تُستخدم داخل دالة فقط", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
