"""فاحص أنواع ثابت للغة الصاد — يمسك أخطاء الأنواع قبل التشغيل."""
from __future__ import annotations

from .core import Parser, make_stdlib, tokenize

BUILTIN_TYPES = {
    "اطبع": "فارغ", "طول": "رقم", "نص": "نص", "رقم": "رقم", "نوع": "نص",
    "أضف": "فارغ", "أدخل": "نص", "ادخل": "نص", "مفاتيح": "قائمة", "قيم": "قائمة",
    "يحتوي": "منطقي", "كبير": "نص", "صغير": "نص", "قسم": "قائمة", "اجمع": "نص",
    "استبدل": "نص", "يبدأ_ب": "منطقي", "ينتهي_ب": "منطقي", "جذر": "رقم",
    "مطلق": "رقم", "تقريب": "رقم", "أرضية": "رقم", "سقف": "رقم", "جيب": "رقم",
    "جيب_تمام": "رقم", "ظل": "رقم", "لوغاريتم": "رقم", "ط": "رقم", "عشوائي": "رقم",
    "رتب": "قائمة", "اعكس": "قائمة", "مجموع": "رقم", "أكبر": "أي", "أصغر": "أي",
    "مدى": "قائمة", "اقرأ_ملف": "نص", "اكتب_ملف": "رقم", "أضف_لملف": "رقم",
    "تأكد": "منطقي", "قالب": "نص", "طبق": "قائمة", "صفّي": "قائمة", "صفي": "قائمة",
    "اختزل": "أي", "متوسط": "رقم", "وسيط": "رقم", "احذف": "أي", "أدخل_عند": "فارغ",
    "نسخ": "أي", "فريد": "قائمة", "كلها": "منطقي", "بعضها": "منطقي", "عدّ": "رقم",
    "موضع": "رقم", "أيقونة": "نص", "قص": "نص", "عكس_نص": "نص", "نام": "فارغ", "الآن": "رقم",
}
NUMERIC = {"رقم", "عدد", "عشري"}


def _compatible(declared: str | None, actual: str) -> bool:
    if not declared or declared == "أي" or actual == "أي":
        return True
    if declared == actual:
        return True
    if declared in NUMERIC and actual in NUMERIC:
        return True
    return False


class Checker:
    def __init__(self):
        self.errors: list[str] = []
        self.functions: dict[str, tuple[list, str | None]] = {}
        self.classes: set[str] = set()
        self.scopes: list[dict[str, str]] = [dict(BUILTIN_TYPES)]

    def error(self, line, msg):
        self.errors.append(f"خطأ نوع في السطر {line}: {msg}")

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def check(self, source: str) -> list[str]:
        body = Parser(tokenize(source)).parse()
        # تسجيل الدوال والأصناف أولاً (يسمح بالاستدعاء قبل التعريف ظاهرياً)
        for stmt in body:
            if stmt[0] == "func":
                self.functions[stmt[2]] = (stmt[3], stmt[5])
            elif stmt[0] == "class":
                self.classes.add(stmt[2])
                self.scopes[0][stmt[2]] = "صنف"
        self.block(body, ret_type=None)
        return self.errors

    def block(self, statements, ret_type):
        for stmt in statements:
            self.stmt(stmt, ret_type)

    def stmt(self, stmt, ret_type):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            actual = self.expr(stmt[3])
            if not _compatible(stmt[4], actual):
                self.error(line, f"نوع {stmt[2]} المعلن {stmt[4]} لكن القيمة {actual}")
            self.scopes[-1][stmt[2]] = stmt[4] or actual
        elif kind == "assign":
            actual = self.expr(stmt[3])
            target = stmt[2]
            if target[0] == "var":
                declared = self.lookup(target[2])
                if declared is None:
                    self.error(line, f"متغير غير معرّف: {target[2]}")
                elif not _compatible(declared, actual):
                    self.error(line, f"لا يمكن إسناد {actual} إلى {target[2]} من نوع {declared}")
            else:
                self.expr(target)
        elif kind == "expr":
            self.expr(stmt[2])
        elif kind == "if":
            self.expr(stmt[2]); self.block(stmt[3], ret_type); self.block(stmt[4], ret_type)
        elif kind == "while":
            self.expr(stmt[2]); self.block(stmt[3], ret_type)
        elif kind == "for":
            for e in stmt[3:6]:
                self.expr(e)
            self.scopes.append({stmt[2]: "رقم"})
            self.block(stmt[6], ret_type)
            self.scopes.pop()
        elif kind == "foreach":
            self.expr(stmt[3])
            self.scopes.append({stmt[2]: "أي"})
            self.block(stmt[4], ret_type)
            self.scopes.pop()
        elif kind == "try":
            self.block(stmt[2], ret_type)
            self.scopes.append({stmt[3]: "أي"})
            self.block(stmt[4], ret_type)
            self.scopes.pop()
            self.block(stmt[5], ret_type)
        elif kind == "func":
            self.functions[stmt[2]] = (stmt[3], stmt[5])
            self.scopes[-1][stmt[2]] = "دالة"
            self.scopes.append({p: (t or "أي") for p, t in stmt[3]})
            self.block(stmt[4], stmt[5])
            self.scopes.pop()
        elif kind == "class":
            self.classes.add(stmt[2])
            self.scopes[-1][stmt[2]] = "صنف"
            for method in stmt[4]:
                self.scopes.append({p: (t or "أي") for p, t in method[3]})
                self.block(method[4], method[5])
                self.scopes.pop()
        elif kind == "return":
            actual = self.expr(stmt[2]) if stmt[2] else "فارغ"
            if ret_type and not _compatible(ret_type, actual):
                self.error(line, f"الدالة ترجع {actual} لكن المعلن {ret_type}")
        elif kind == "greeting":
            pass
        elif kind == "throw":
            self.expr(stmt[2])
        elif kind == "import":
            self.scopes[-1][stmt[2]] = "وحدة"

    def expr(self, expr) -> str:
        kind, line = expr[0], expr[1]
        if kind == "lit":
            value = expr[2]
            if isinstance(value, bool):
                return "منطقي"
            if isinstance(value, (int, float)):
                return "رقم"
            if isinstance(value, str):
                return "نص"
            return "فارغ"
        if kind == "var":
            found = self.lookup(expr[2])
            if found is None and expr[2] not in self.functions:
                self.error(line, f"متغير غير معرّف: {expr[2]}")
                return "أي"
            return found or "دالة"
        if kind == "list":
            for item in expr[2]:
                self.expr(item)
            return "قائمة"
        if kind == "dict":
            for k, v in expr[2]:
                self.expr(k); self.expr(v)
            return "قاموس"
        if kind == "not":
            self.expr(expr[2]); return "منطقي"
        if kind == "neg":
            self.expr(expr[2]); return "رقم"
        if kind in ("and", "or"):
            self.expr(expr[2]); return self.expr(expr[3])
        if kind == "await":
            return self.expr(expr[2])
        if kind == "attr":
            self.expr(expr[2]); return "أي"
        if kind == "index":
            self.expr(expr[2]); self.expr(expr[3]); return "أي"
        if kind == "call":
            callee = expr[2]
            arg_types = [self.expr(a) for a in expr[3]]
            if callee[0] == "var":
                name = callee[2]
                if name in self.classes:
                    return name
                if name in self.functions:
                    params, ret = self.functions[name]
                    for (pname, ptype), actual in zip(params, arg_types):
                        if not _compatible(ptype, actual):
                            self.error(line, f"معامل {pname} في {name} نوعه {ptype} لكن وصل {actual}")
                    return ret or "أي"
                if name in BUILTIN_TYPES:
                    return BUILTIN_TYPES[name]
            else:
                self.expr(callee)
            return "أي"
        if kind == "bin":
            op = expr[2]
            left, right = self.expr(expr[3]), self.expr(expr[4])
            if op in ("==", "!=", "<", ">", "<=", ">="):
                return "منطقي"
            if op == "+" and (left == "نص" or right == "نص"):
                return "نص"
            if left in NUMERIC and right in NUMERIC:
                return "رقم"
            if left == "قائمة" and right == "قائمة" and op == "+":
                return "قائمة"
            if left != "أي" and right != "أي":
                self.error(line, f"لا يمكن تنفيذ {op} على {left} و {right}")
            return "أي"
        return "أي"


def check_types(source: str) -> list[str]:
    """يرجع قائمة أخطاء الأنواع (فارغة = سليم)."""
    return Checker().check(source)
