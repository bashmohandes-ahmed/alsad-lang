"""لغة الصاد (Al-Sad) — a small, easy Arabic programming language.

Zero-dependency tree-walking interpreter written in Python.
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import json
import math
import os
import random
import re
import statistics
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
    "صنف": "CLASS", "كلاس": "CLASS", "class": "CLASS",
    "يرث": "EXTENDS", "extends": "EXTENDS",
    "غير_متزامنة": "ASYNC", "غير_متزامن": "ASYNC", "async": "ASYNC",
    "انتظر": "AWAIT", "await": "AWAIT",
    "ارمِ": "THROW", "ارمي": "THROW", "throw": "THROW",
    "أخيراً": "FINALLY", "اخيراً": "FINALLY", "أخيرا": "FINALLY", "finally": "FINALLY",
    "ثابت": "CONST", "const": "CONST",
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
        if two in ("==", "!=", "<=", ">=", "**", "+=", "-=", "*=", "/="):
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

    def optional_type(self):
        if self.match(":"):
            return self.expect("IDENT", "توقعت اسم نوع بعد :").value
        return None

    def parse_function(self, is_async=False):
        tok = self.expect("FUNC", "توقعت دالة")
        name = self.expect("IDENT", "توقعت اسم دالة").value
        self.expect("(", "توقعت (")
        params = []
        if self.cur.type != ")":
            while True:
                pname = self.expect("IDENT", "توقعت اسم معامل").value
                params.append((pname, self.optional_type()))
                if not self.match(","):
                    break
        self.expect(")", "توقعت )")
        ret_type = self.optional_type()
        return ("func", tok.line, name, params, self.block(), ret_type, is_async)

    def statement(self):
        tok = self.cur
        if (tok.type == "IDENT" and tok.value == "السلام"
                and self.pos + 1 < len(self.tokens)
                and self.tokens[self.pos + 1].type == "IDENT"
                and self.tokens[self.pos + 1].value == "عليكم"):
            self.advance(); self.advance()
            full = False
            words = [t.value for t in self.tokens[self.pos:self.pos + 3]]
            if words == ["ورحمة", "الله", "وبركاته"]:
                self.pos += 3
                full = True
            self.match("!")
            return ("greeting", tok.line, full)
        if tok.type in ("LET", "CONST"):
            self.advance()
            name = self.expect("IDENT", "توقعت اسم متغير بعد عرّف").value
            type_name = self.optional_type()
            self.expect("=", "توقعت = بعد اسم المتغير")
            return ("let", tok.line, name, self.expression(), type_name, tok.type == "CONST")
        if tok.type == "CLASS":
            self.advance()
            name = self.expect("IDENT", "توقعت اسم صنف").value
            base = None
            if self.match("EXTENDS"):
                base = self.expect("IDENT", "توقعت اسم الصنف الأب بعد يرث").value
            self.skip_separators()
            self.expect("{", "توقعت { لبدء الصنف")
            methods = []
            self.skip_separators()
            while self.cur.type != "}":
                is_async = bool(self.match("ASYNC"))
                methods.append(self.parse_function(is_async))
                self.skip_separators()
            self.expect("}", "توقعت } لإغلاق الصنف")
            return ("class", tok.line, name, base, methods)
        if tok.type == "ASYNC":
            self.advance()
            return self.parse_function(is_async=True)
        if tok.type == "THROW":
            self.advance()
            return ("throw", tok.line, self.expression())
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
            return self.parse_function()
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
            err, handler = "الخطأ", []
            if self.match("CATCH"):
                err = self.expect("IDENT", "توقعت اسم متغير الخطأ").value if self.cur.type == "IDENT" else "الخطأ"
                handler = self.block()
                self.skip_separators()
            finally_body = self.block() if self.match("FINALLY") else []
            if not handler and not finally_body:
                raise SadError("توقعت امسك أو أخيراً بعد حاول", tok.line)
            return ("try", tok.line, body, err, handler, finally_body)
        expr = self.expression()
        if self.cur.type == "=":
            if expr[0] not in ("var", "index", "attr"):
                raise SadError("لا يمكن الإسناد إلى هذا التعبير", tok.line)
            self.advance()
            return ("assign", tok.line, expr, self.expression())
        if self.cur.type in ("+=", "-=", "*=", "/="):
            if expr[0] not in ("var", "index", "attr"):
                raise SadError("لا يمكن الإسناد إلى هذا التعبير", tok.line)
            op = self.advance().type[0]
            return ("assign", tok.line, expr, ("bin", tok.line, op, expr, self.expression()))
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
        if self.cur.type == "AWAIT":
            tok = self.advance(); return ("await", tok.line, self.unary())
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
                # «صنف» كلمة مفتاحية لكنها أيضاً خاصية DOM (className)
                if self.cur.type == "CLASS":
                    attr = self.advance().value
                else:
                    attr = self.expect("IDENT", "توقعت اسم خاصية بعد .").value
                expr = ("attr", tok.line, expr, attr)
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
            self.skip_separators()
            if self.cur.type != "]":
                items.append(self.expression())
                self.skip_separators()
                while self.match(","):
                    self.skip_separators()
                    if self.cur.type == "]":
                        break
                    items.append(self.expression())
                    self.skip_separators()
            self.expect("]", "توقعت ]")
            return ("list", tok.line, items)
        if tok.type == "{":
            pairs = []
            self.skip_separators()
            if self.cur.type != "}":
                while True:
                    key = self.expression()
                    self.expect(":", "توقعت : في القاموس")
                    pairs.append((key, self.expression()))
                    self.skip_separators()
                    if not self.match(","):
                        break
                    self.skip_separators()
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


class SadThrow(Exception):
    def __init__(self, value, line=None):
        self.value, self.line = value, line
        super().__init__(display(value))


TYPE_CHECKS = {
    "رقم": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "عدد": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "عشري": lambda v: isinstance(v, float),
    "نص": lambda v: isinstance(v, str),
    "منطقي": lambda v: isinstance(v, bool),
    "قائمة": lambda v: isinstance(v, list),
    "قاموس": lambda v: isinstance(v, dict),
    "فارغ": lambda v: v is None,
    "أي": lambda v: True,
}


def type_name(value: Any) -> str:
    if isinstance(value, bool):
        return "منطقي"
    if isinstance(value, (int, float)):
        return "رقم"
    if isinstance(value, str):
        return "نص"
    if isinstance(value, list):
        return "قائمة"
    if isinstance(value, dict):
        return "قاموس"
    if value is None:
        return "فارغ"
    if isinstance(value, SadInstance):
        return value.cls.name
    if isinstance(value, SadClass):
        return "صنف"
    if isinstance(value, SadTask):
        return "مهمة"
    return "دالة"


def check_type(value, type_name_, line, name="القيمة"):
    if not type_name_ or type_name_ == "أي":
        return value
    checker = TYPE_CHECKS.get(type_name_)
    ok = checker(value) if checker else type_name(value) == type_name_
    if not ok:
        raise SadError(f"نوع {name} يجب أن يكون {type_name_}، لكنه {type_name(value)}", line)
    return value


class Env:
    __slots__ = ("values", "types", "consts", "parent")

    def __init__(self, parent: "Env | None" = None):
        self.values: dict[str, Any] = {}
        self.types: dict[str, str] = {}
        self.consts: set[str] = set()
        self.parent = parent

    def define(self, name, value, type_name_=None, const=False):
        self.values[name] = value
        if type_name_:
            self.types[name] = type_name_
        if const:
            self.consts.add(name)

    def get(self, name, line):
        env = self
        while env is not None:
            if name in env.values:
                return env.values[name]
            env = env.parent
        raise SadError(f"متغير غير معرّف: {name}", line)

    def set(self, name, value, line):
        env = self
        while env is not None:
            if name in env.values:
                if name in env.consts:
                    raise SadError(f"لا يمكن تغيير الثابت: {name}", line)
                check_type(value, env.types.get(name), line, name)
                env.values[name] = value
                return
            env = env.parent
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
    if isinstance(value, SadInstance):
        return f"<{value.cls.name}>"
    if isinstance(value, SadClass):
        return f"<صنف {value.name}>"
    if isinstance(value, SadTask):
        return "<مهمة>"
    return str(value)


class SadFunction:
    __slots__ = ("name", "params", "body", "closure", "ret_type", "is_async")

    def __init__(self, name, params, body, closure, ret_type=None, is_async=False):
        # params: list of (name, type|None); tolerate plain strings
        self.params = [(p, None) if isinstance(p, str) else p for p in params]
        self.name, self.body, self.closure = name, body, closure
        self.ret_type, self.is_async = ret_type, is_async


class SadClass:
    __slots__ = ("name", "base", "methods", "closure")

    def __init__(self, name, base, methods, closure):
        self.name, self.base, self.methods, self.closure = name, base, methods, closure

    def find_method(self, name):
        cls = self
        while cls is not None:
            if name in cls.methods:
                return cls.methods[name]
            cls = cls.base
        return None


class SadInstance:
    __slots__ = ("cls", "fields")

    def __init__(self, cls):
        self.cls, self.fields = cls, {}


class SadBoundMethod:
    __slots__ = ("instance", "fn")

    def __init__(self, instance, fn):
        self.instance, self.fn = instance, fn


class SadTask:
    __slots__ = ("fn", "args", "line", "done", "result")

    def __init__(self, fn, args, line):
        self.fn, self.args, self.line = fn, args, line
        self.done, self.result = False, None


def make_stdlib() -> dict[str, dict[str, Any]]:
    """المكتبة القياسية — مشتركة بين المفسّر والمترجم السريع."""
    return {
        "رياضيات": {"جذر": math.sqrt, "مطلق": abs, "تقريب": round, "أرضية": math.floor,
                    "سقف": math.ceil, "جيب": math.sin, "جيب_تمام": math.cos, "ظل": math.tan,
                    "لوغاريتم": math.log, "ط": math.pi, "هـ": math.e,
                    "قاسم_مشترك": math.gcd, "مضاعف_مشترك": math.lcm, "عاملي": math.factorial},
        "نصوص": {"كبير": lambda s: str(s).upper(), "صغير": lambda s: str(s).lower(),
                 "قسم": lambda s, sep=None: str(s).split(sep) if sep else str(s).split(),
                 "اجمع": lambda sep, lst: str(sep).join(display(x) for x in lst),
                 "استبدل": lambda s, a, b: str(s).replace(str(a), str(b)),
                 "قص": lambda s: str(s).strip(), "عكس": lambda s: str(s)[::-1],
                 "يبدأ_ب": lambda s, p: str(s).startswith(str(p)),
                 "ينتهي_ب": lambda s, p: str(s).endswith(str(p))},
        "قوائم": {"رتب": lambda lst: sorted(lst), "اعكس": lambda lst: list(reversed(lst)),
                  "مجموع": sum, "أكبر": max, "أصغر": min,
                  "فريد": lambda lst: list(dict.fromkeys(lst))},
        "وقت": {"الآن": time.time, "نام": time.sleep},
        "تاريخ": {"اليوم": lambda: datetime.date.today().isoformat(),
                  "الآن": lambda: datetime.datetime.now().isoformat(timespec="seconds")},
        "عشوائيات": {"رقم": random.random, "عدد": random.randint,
                        "اختيار": random.choice, "خلط": lambda lst: random.sample(lst, len(lst)),
                        "بذرة": random.seed},
        "إحصاء": {"متوسط": statistics.mean, "وسيط": statistics.median,
                  "انحراف": statistics.pstdev, "مجموع": sum},
        "نمط": {"بحث": lambda p, s: (m.group(0) if (m := re.search(p, str(s))) else None),
                "كل": lambda p, s: re.findall(p, str(s)),
                "استبدل": lambda p, r, s: re.sub(p, str(r), str(s)),
                "يطابق": lambda p, s: bool(re.fullmatch(p, str(s)))},
        "تشفير": {"بصمة": lambda s: hashlib.sha256(str(s).encode()).hexdigest(),
                  "ترميز64": lambda s: base64.b64encode(str(s).encode()).decode(),
                  "فك64": lambda s: base64.b64decode(str(s)).decode()},
        "نظام": {"بيئة": lambda name, default=None: os.environ.get(name, default),
                 "مجلد": os.getcwd, "منصة": lambda: sys.platform},
        "جيبسون": {"حلل": json.loads, "نص": lambda obj: json.dumps(obj, ensure_ascii=False)},
        "json": {"حلل": json.loads, "نص": lambda obj: json.dumps(obj, ensure_ascii=False)},
        "ويب": {"اجلب": lambda url: urllib.request.urlopen(url, timeout=15).read().decode("utf-8", "replace")},
        "ملفات": {"اقرأ": lambda path: open(path, encoding="utf-8").read(),
                  "اكتب": lambda path, text: open(path, "w", encoding="utf-8").write(str(text)),
                  "أضف": lambda path, text: open(path, "a", encoding="utf-8").write(str(text)),
                  "يوجد": os.path.exists, "احذف": os.remove, "قائمة": os.listdir},
    }


# أسماء وحدات بديلة مريحة
STDLIB_ALIASES = {}

SAD_LIBRARY_DIR = "مكتبة"


def find_sad_module(name: str, base_dir: str | None = None) -> str | None:
    """ابحث عن وحدة مكتوبة بلغة الصاد نفسها (.sad) بالاسم المجرد.

    ترتيب البحث: مكتبة/ بجانب البرنامج، ثم مكتبة/ في مجلد العمل،
    ثم المكتبة المدمجة داخل حزمة alsad، ثم مكتبة/ في جذر المشروع.
    """
    if not name or "/" in name or "\\" in name or name.endswith(".sad"):
        return None
    here = os.path.dirname(os.path.abspath(__file__))
    roots = []
    if base_dir:
        roots.append(base_dir)
    roots += [os.getcwd(), here, os.path.dirname(here)]
    for root in roots:
        candidate = os.path.join(root, SAD_LIBRARY_DIR, name + ".sad")
        if os.path.exists(candidate):
            return os.path.realpath(candidate)
    return None


def sad_module_exports(statements) -> list[str]:
    """أسماء المستوى الأعلى التي تُصدّرها وحدة صاد."""
    names = []
    for stmt in statements:
        if stmt[0] in ("func", "class", "let"):
            if stmt[2] not in names:
                names.append(stmt[2])
    return names


from .icons import icon_svg as _icon_svg


class Interpreter:
    def __init__(self, out: Callable[[str], None] | None = None, input_fn=input, base_dir: str | None = None):
        self.base_dir = base_dir or os.getcwd()
        self._imported: set[str] = set()
        self._modules: dict[str, dict] = {}
        self.out = out or (lambda s: print(s))
        self.input_fn = input_fn
        self.globals = Env()
        for name, fn in {
            "اطبع": lambda *a: self.out(" ".join(display(x) for x in a)),
            "طول": lambda x: len(x),
            "نص": lambda x: display(x),
            "رقم": lambda x: float(x) if "." in str(x) else int(str(x).translate(ARABIC_DIGITS)),
            "نوع": type_name,
            "تأكد": self._assert, "قالب": lambda tpl, data: re.sub(
                r"\{(\w+)\}", lambda m: display(data.get(m.group(1), "")), str(tpl)),
            "طبق": lambda fn, lst: [self.call_value(fn, [x], None) for x in lst],
            "صفّي": lambda fn, lst: [x for x in lst if self.call_value(fn, [x], None)],
            "صفي": lambda fn, lst: [x for x in lst if self.call_value(fn, [x], None)],
            "اختزل": self._reduce,
            "متوسط": statistics.mean, "وسيط": statistics.median,
            "احذف": lambda lst, i: lst.pop(i), "أدخل_عند": lambda lst, i, x: lst.insert(i, x),
            "نسخ": lambda x: list(x) if isinstance(x, list) else dict(x),
            "فريد": lambda lst: list(dict.fromkeys(lst)),
            "كلها": lambda lst: all(lst), "بعضها": lambda lst: any(lst),
            "عدّ": lambda lst, x: lst.count(x), "موضع": lambda lst, x: lst.index(x),
            "قص": lambda s: str(s).strip(), "عكس_نص": lambda s: str(s)[::-1],
            "نام": time.sleep, "الآن": time.time,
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
            "أيقونة": lambda name, size=24, color="currentColor": _icon_svg(name, size, color),
        }.items():
            self.globals.define(name, fn)

    @staticmethod
    def _assert(cond, message="فشل التأكد"):
        if not cond:
            raise SadError(str(message))
        return True

    def _reduce(self, fn, lst, start=None):
        items = list(lst)
        acc = start if start is not None else items.pop(0)
        for x in items:
            acc = self.call_value(fn, [acc, x], None)
        return acc

    def run(self, source: str):
        self.exec_block(Parser(tokenize(source)).parse(), self.globals)

    def call_value(self, fn, args, line):
        if isinstance(fn, SadBoundMethod):
            return self.call_value(fn.fn, [fn.instance, *args], line)
        if isinstance(fn, SadClass):
            instance = SadInstance(fn)
            init = fn.find_method("إنشاء") or fn.find_method("انشاء")
            if init is not None:
                self._call_sad(init, [instance, *args], line)
            elif args:
                raise SadError(f"الصنف {fn.name} لا يأخذ معاملات (لا توجد دالة إنشاء)", line)
            return instance
        if isinstance(fn, SadFunction):
            if fn.is_async:
                return SadTask(fn, args, line)
            return self._call_sad(fn, args, line)
        if callable(fn):
            try:
                return fn(*args)
            except (SadError, SadThrow):
                raise
            except Exception as exc:
                raise SadError(str(exc), line)
        raise SadError("هذا ليس دالة يمكن استدعاؤها", line)

    def _call_sad(self, fn, args, line):
        if len(args) != len(fn.params):
            raise SadError(f"الدالة {fn.name} تتوقع {len(fn.params)} معاملاً، وصلها {len(args)}", line)
        child = Env(fn.closure)
        for (pname, ptype), arg in zip(fn.params, args):
            check_type(arg, ptype, line, pname)
            child.define(pname, arg, ptype)
        try:
            self.exec_block(fn.body, child)
        except ReturnSignal as ret:
            return check_type(ret.value, fn.ret_type, line, f"نتيجة {fn.name}")
        return check_type(None, fn.ret_type, line, f"نتيجة {fn.name}")

    def exec_block(self, statements, env):
        for stmt in statements:
            self.exec_stmt(stmt, env)

    def exec_stmt(self, stmt, env):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            value = check_type(self.eval(stmt[3], env), stmt[4], line, stmt[2])
            env.define(stmt[2], value, stmt[4], stmt[5])
        elif kind == "assign":
            target, value = stmt[2], self.eval(stmt[3], env)
            if target[0] == "var":
                env.set(target[2], value, line)
            elif target[0] == "attr":
                obj = self.eval(target[2], env)
                if isinstance(obj, SadInstance):
                    obj.fields[target[3]] = value
                elif isinstance(obj, dict):
                    obj[target[3]] = value
                else:
                    raise SadError("لا يمكن إسناد خاصية إلى هذه القيمة", line)
            else:
                obj, index = self.eval(target[2], env), self.eval(target[3], env)
                try:
                    obj[index] = value
                except Exception:
                    raise SadError("فهرس غير صالح للإسناد", line)
        elif kind == "class":
            base = None
            if stmt[3]:
                base = env.get(stmt[3], line)
                if not isinstance(base, SadClass):
                    raise SadError(f"{stmt[3]} ليس صنفاً", line)
            methods = {m[2]: SadFunction(m[2], m[3], m[4], env, m[5], m[6]) for m in stmt[4]}
            env.define(stmt[2], SadClass(stmt[2], base, methods, env))
        elif kind == "greeting":
            self.out("وعليكم السلام ورحمة الله وبركاته" if stmt[2] else "وعليكم السلام")
        elif kind == "throw":
            raise SadThrow(self.eval(stmt[2], env), line)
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
                try:
                    self.exec_block(stmt[2], env)
                except SadThrow as thrown:
                    if not stmt[4]:
                        raise
                    child = Env(env); child.define(stmt[3], thrown.value)
                    self.exec_block(stmt[4], child)
                except SadError as exc:
                    if not stmt[4]:
                        raise
                    child = Env(env); child.define(stmt[3], str(exc))
                    self.exec_block(stmt[4], child)
            finally:
                if stmt[5]:
                    self.exec_block(stmt[5], env)
        elif kind == "func":
            env.define(stmt[2], SadFunction(stmt[2], stmt[3], stmt[4], env, stmt[5], stmt[6]))
        elif kind == "return":
            raise ReturnSignal(self.eval(stmt[2], env) if stmt[2] else None)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()

    def stdlib(self, name):
        return make_stdlib().get(STDLIB_ALIASES.get(name, name))

    def do_import(self, target, env, line):
        lib = self.stdlib(target)
        if lib is not None:
            env.define(target, lib)
            return
        sad_path = find_sad_module(target, self.base_dir)
        if sad_path is not None:
            if sad_path in self._modules:
                env.define(target, self._modules[sad_path])
                return
            exports: dict = {}
            self._modules[sad_path] = exports  # يكسر الاستيراد الدائري
            module_env = Env(self.globals)
            old = self.base_dir
            self.base_dir = os.path.dirname(sad_path)
            try:
                with open(sad_path, encoding="utf-8") as fh:
                    self.exec_block(Parser(tokenize(fh.read())).parse(), module_env)
            finally:
                self.base_dir = old
            exports.update(module_env.values)
            env.define(target, exports)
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
        if kind == "attr":
            obj, attr = self.eval(expr[2], env), expr[3]
            if isinstance(obj, SadInstance):
                if attr in obj.fields:
                    return obj.fields[attr]
                method = obj.cls.find_method(attr)
                if method is not None:
                    return SadBoundMethod(obj, method)
                raise SadError(f"لا توجد خاصية {attr} في {obj.cls.name}", line)
            if isinstance(obj, dict):
                if attr in obj:
                    return obj[attr]
                raise SadError(f"لا يوجد مفتاح {attr}", line)
            raise SadError(f"لا توجد خاصية {attr} في {type_name(obj)}", line)
        if kind == "await":
            value = self.eval(expr[2], env)
            if isinstance(value, SadTask):
                if not value.done:
                    value.result = self._call_sad(value.fn, value.args, value.line)
                    value.done = True
                return value.result
            return value
        if kind == "call":
            fn = self.eval(expr[2], env)
            args = [self.eval(a, env) for a in expr[3]]
            return self.call_value(fn, args, line)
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
        print("لغة الصاد 0.5.0")
        return 0
    if argv and argv[0] in ("نسّق", "نسق", "format", "fmt") and len(argv) > 1:
        try:
            from .tools import format_source
            check = "--check" in argv or "--افحص" in argv
            path = [a for a in argv[1:] if not a.startswith("-")][0]
            source = open(path, encoding="utf-8").read()
            formatted = format_source(source)
            if check:
                print("منسّق ✓" if formatted == source else "يحتاج تنسيقاً")
                return 0 if formatted == source else 1
            open(path, "w", encoding="utf-8").write(formatted)
            print(f"تم تنسيق {path}")
            return 0
        except (OSError, IndexError) as exc:
            print(exc, file=sys.stderr); return 1
    if argv and argv[0] in ("حلّل", "حلل", "lint") and len(argv) > 1:
        try:
            from .tools import lint_file
            issues = lint_file(argv[1])
            for issue in issues: print(issue)
            print("لا مشاكل ✓" if not issues else f"{len(issues)} ملاحظة")
            return 1 if any(i.severity == "تحذير" for i in issues) else 0
        except OSError as exc:
            print(exc, file=sys.stderr); return 1
    if argv and argv[0] in ("حزمة", "package", "pkg"):
        try:
            from .tools import add_dependency, init_package, install_dependencies, read_manifest
            action = argv[1] if len(argv) > 1 else "list"
            if action in ("init", "تهيئة"):
                data = init_package(argv[2] if len(argv) > 2 else ".")
                print(f"تم إنشاء حزمة {data['الاسم']}")
            elif action in ("add", "أضف") and len(argv) > 3:
                add_dependency(".", argv[2], argv[3]); print(f"أُضيفت {argv[2]}")
            elif action in ("install", "ثبّت", "ثبت"):
                installed = install_dependencies(argv[2] if len(argv) > 2 else ".")
                print("ثُبّت: " + (", ".join(installed) if installed else "لا اعتماديات"))
            else:
                print(read_manifest(argv[2] if len(argv) > 2 else "."))
            return 0
        except Exception as exc:
            print(exc, file=sys.stderr); return 1
    if argv and argv[0] in ("صحّح", "صحح", "debug") and len(argv) > 1:
        try:
            from .tools import SadDebugger
            breaks = [int(a.split("=",1)[1]) for a in argv if a.startswith("--break=") or a.startswith("--نقطة=")]
            result = SadDebugger(breaks).run(open(argv[1], encoding="utf-8").read(),
                                             base_dir=os.path.dirname(os.path.abspath(argv[1])))
            for out in result["output"]: print(out)
            print("الأسطر:", [t["line"] for t in result["trace"]])
            print("نقاط التوقف:", result["breakpoint_hits"])
            print("المتغيرات:", result["variables"])
            return 0
        except Exception as exc:
            print(exc, file=sys.stderr); return 1
    if argv and argv[0] in ("run", "شغّل", "شغل"):
        argv = argv[1:]
    elif argv and argv[0] in ("repl", "تفاعلي"):
        argv = []
    elif argv and argv[0] in ("check", "افحص") and len(argv) > 1:
        try:
            with open(argv[1], encoding="utf-8") as fh:
                source = fh.read()
            Parser(tokenize(source)).parse()
            from .checker import check_types
            errors = check_types(source)
            if errors:
                for err in errors:
                    print(err, file=sys.stderr)
                return 1
            print("سليم ✓")
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("ترجم", "transpile") and len(argv) > 1:
        try:
            with open(argv[1], encoding="utf-8") as fh:
                from .cpp import transpile_cpp
                print(transpile_cpp(fh.read()))
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("--js", "جافاسكريبت", "js") and len(argv) > 1:
        try:
            with open(argv[1], encoding="utf-8") as fh:
                from .web import transpile_js
                js = transpile_js(fh.read(), base_dir=os.path.dirname(os.path.abspath(argv[1])))
            if len(argv) > 2:
                with open(argv[2], "w", encoding="utf-8") as fh:
                    fh.write(js)
                print(f"تم إنشاء {argv[2]}")
            else:
                print(js)
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("--html", "صفحة", "html") and len(argv) > 1:
        try:
            with open(argv[1], encoding="utf-8") as fh:
                from .web import generate_html
                page = generate_html(fh.read(), base_dir=os.path.dirname(os.path.abspath(argv[1])))
            out_path = argv[2] if len(argv) > 2 else os.path.splitext(argv[1])[0] + ".html"
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(page)
            print(f"تم إنشاء {out_path}")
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
    elif argv and argv[0] in ("جمّع", "جمع", "compile-bytecode") and len(argv) > 1:
        try:
            from .vm import compile_file
            print(f"تم إنشاء {compile_file(argv[1], argv[2] if len(argv) > 2 else None)}")
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("شغّل-بايت", "شغل-بايت", "--sadbc") and len(argv) > 1:
        try:
            from .vm import run_sadbc
            run_sadbc(argv[1])
            return 0
        except Exception as exc:
            print(exc, file=sys.stderr)
            return 1
    elif argv and argv[0] in ("فكك", "فكّك", "--dis") and len(argv) > 1:
        try:
            from .vm import compile_bytecode, disassemble, loads_bytecode
            if argv[1].endswith(".sadbc"):
                with open(argv[1], "rb") as fh:
                    code = loads_bytecode(fh.read())
            else:
                with open(argv[1], encoding="utf-8") as fh:
                    code = compile_bytecode(fh.read())
            print(disassemble(code))
            return 0
        except (SadError, OSError) as exc:
            print(exc, file=sys.stderr)
            return 1
    interp = Interpreter(base_dir=os.path.dirname(os.path.abspath(argv[-1])) if argv else None)
    try:
        if argv and argv[0] in ("-h", "--help", "مساعدة"):
            print("لغة الصاد — الاستخدام: python -m alsad [--سريع|--بايت|--أصلي] ملف.sad | جمّع ملف.sad | شغّل-بايت ملف.sadbc | فكك ملف.sad | --js ملف.sad | --html ملف.sad   أو بدون ملف للوضع التفاعلي")
            return 0
        fast = any(a in ("--fast", "--سريع", "-س") for a in argv)
        bytecode = any(a in ("--bytecode", "--بايت", "-ب") for a in argv)
        pgo = any(a in ("--pgo", "--أصلي-محسّن") for a in argv)
        native = pgo or any(a in ("--native", "--أصلي", "-أ") for a in argv)
        no_memo = any(a in ("--no-memo", "--بلا-تذكير") for a in argv)
        argv = [a for a in argv if a not in ("--fast", "--سريع", "-س", "--native", "--أصلي", "-أ",
                                              "--pgo", "--أصلي-محسّن", "--no-memo", "--بلا-تذكير",
                                              "--bytecode", "--بايت", "-ب")]
        if argv:
            with open(argv[0], encoding="utf-8") as fh:
                source = fh.read()
            if native:
                from .cpp import run_native
                return run_native(source, memo=not no_memo, pgo=pgo)
            elif bytecode:
                from .vm import VM, VMThrow
                try:
                    VM(base_dir=os.path.dirname(os.path.abspath(argv[0]))).run_source(source)
                except VMThrow as thrown:
                    print(f"خطأ غير مُمسك: {display(thrown.value)}", file=sys.stderr)
                    return 1
            elif fast:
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
    except SadThrow as thrown:
        print(f"خطأ غير مُمسك: {display(thrown.value)}", file=sys.stderr)
        return 1
    except (SadError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    except ReturnSignal:
        print("خطأ: ارجع تُستخدم داخل دالة فقط", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
