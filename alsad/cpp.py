"""المترجم الأصلي للغة الصاد: الصاد ← C++17 ← ملف تنفيذي أصلي (g++ -O3).

يستنتج الأنواع (عدد صحيح/عشري/نص/منطقي/قائمة/قاموس/صنف) ويولّد كود C++
مباشراً بلا طبقة تفسير، فيقترب أداؤه من C++ المكتوبة يدوياً لنفس الخوارزمية.
يدعم: الدوال والاستدعاء الذاتي، الأصناف والوراثة، القوائم والقواميس،
النصوص، الحلقات والشروط، حاول/امسك/أخيراً، وارمي.
لا يدعم: غير_متزامنة، الاستيراد من ملفات، وبعض الدوال المدمجة الديناميكية
(تلك تعمل في المفسّر والوضع السريع).
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys

from .core import Parser, SadError, tokenize

CPP_KEYWORDS = {
    "int", "double", "float", "char", "bool", "void", "class", "struct", "return",
    "if", "else", "while", "for", "new", "delete", "this", "template", "typename",
    "namespace", "using", "public", "private", "virtual", "static", "const",
    "auto", "long", "short", "unsigned", "signed", "switch", "case", "break",
    "continue", "try", "catch", "throw", "sizeof", "nullptr", "true", "false",
}

HEADER = r"""
#include <bits/stdc++.h>
using namespace std;
static string sad_str(long long v){ return to_string(v); }
static string sad_str(int v){ return to_string(v); }
static string sad_str(double v){ if (v==floor(v) && fabs(v)<1e15) return to_string((long long)v);
  ostringstream o; o<<setprecision(15)<<v; return o.str(); }
static string sad_str(bool v){ return v?"صحيح":"خطأ"; }
static string sad_str(const string& v){ return v; }
template<typename T> static string sad_str(const vector<T>& v){
  string s="["; for(size_t i=0;i<v.size();i++){ if(i) s+="، "; s+=sad_str(v[i]); } return s+"]"; }
template<typename K,typename V> static string sad_str(const map<K,V>& m){
  string s="{"; bool f=true; for(auto& kv:m){ if(!f) s+="، "; f=false;
  s+=sad_str(kv.first)+": "+sad_str(kv.second);} return s+"}"; }
static void sad_print(){ cout<<"\n"; }
template<typename T,typename... R> static void sad_print(T&& first, R&&... rest){
  cout<<sad_str(first); if constexpr(sizeof...(rest)>0){ cout<<" "; sad_print(rest...); }
  else cout<<"\n"; }
template<typename T> static long long sad_len(const T& v){ return (long long)v.size(); }
template<typename T> static T sad_sum(const vector<T>& v){ return accumulate(v.begin(),v.end(),T{}); }
template<typename T> static T sad_maxv(const vector<T>& v){ return *max_element(v.begin(),v.end()); }
template<typename T> static T sad_minv(const vector<T>& v){ return *min_element(v.begin(),v.end()); }
"""

# نوع الصاد -> نوع C++
TYPE_MAP = {"رقم": "double", "عدد": "long long", "عشري": "double", "نص": "string",
            "منطقي": "bool", "فارغ": "void"}


def sanitize(name: str) -> str:
    if name == "هذا":
        return "(*this)"
    out = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in name)
    if not out or out[0].isdigit() or out in CPP_KEYWORDS:
        out = "sad_" + out
    return out


class CppTranspiler:
    def __init__(self):
        self.functions: dict[str, dict] = {}   # name -> {params:[(n,t)], ret, body, async}
        self.classes: dict[str, dict] = {}     # name -> {base, methods, fields:{}}
        self.scopes: list[dict[str, str]] = [{}]
        self.lines: list[str] = []
        self.current_class: str | None = None
        self.current_ret = "void"

    # ---------- استنتاج الأنواع ----------
    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def infer(self, expr) -> str:
        kind = expr[0]
        if kind == "lit":
            v = expr[2]
            if isinstance(v, bool):
                return "bool"
            if isinstance(v, int):
                return "long long"
            if isinstance(v, float):
                return "double"
            if isinstance(v, str):
                return "string"
            return "void"
        if kind == "var":
            return self.lookup(expr[2]) or "double"
        if kind == "list":
            elem = self.infer(expr[2][0]) if expr[2] else "double"
            return f"vector<{elem}>"
        if kind == "dict":
            if expr[2]:
                return f"map<{self.infer(expr[2][0][0])}, {self.infer(expr[2][0][1])}>"
            return "map<string, double>"
        if kind == "not":
            return "bool"
        if kind == "neg":
            return self.infer(expr[2])
        if kind in ("and", "or"):
            return "bool"
        if kind == "await":
            return self.infer(expr[2])
        if kind == "index":
            obj_t = self.infer(expr[2])
            if obj_t.startswith("vector<"):
                return obj_t[7:-1]
            if obj_t.startswith("map<"):
                return obj_t[4:-1].split(", ", 1)[1]
            if obj_t == "string":
                return "string"
            return "double"
        if kind == "attr":
            obj_t = self.infer(expr[2])
            cls = self.classes.get(obj_t)
            if cls:
                if expr[3] in cls["fields"]:
                    return cls["fields"][expr[3]]
                method = self.find_method(obj_t, expr[3])
                if method:
                    return method["ret"]
            return "double"
        if kind == "call":
            callee = expr[2]
            if callee[0] == "var":
                name = callee[2]
                if name in self.classes:
                    return name
                if name in self.functions:
                    return self.functions[name]["ret"]
                return {
                    "طول": "long long", "نص": "string", "رقم": "double", "نوع": "string",
                    "جذر": "double", "مطلق": self.infer(expr[3][0]) if expr[3] else "double",
                    "تقريب": "double", "أرضية": "double", "سقف": "double", "جيب": "double",
                    "جيب_تمام": "double", "ظل": "double", "لوغاريتم": "double",
                    "عشوائي": "double", "متوسط": "double", "وسيط": "double",
                    "مجموع": self.infer(expr[3][0])[7:-1] if expr[3] and self.infer(expr[3][0]).startswith("vector<") else "double",
                    "أكبر": self.infer(expr[3][0])[7:-1] if expr[3] and self.infer(expr[3][0]).startswith("vector<") else "double",
                    "أصغر": self.infer(expr[3][0])[7:-1] if expr[3] and self.infer(expr[3][0]).startswith("vector<") else "double",
                    "رتب": self.infer(expr[3][0]) if expr[3] else "vector<double>",
                    "اعكس": self.infer(expr[3][0]) if expr[3] else "vector<double>",
                    "مدى": "vector<long long>", "قسم": "vector<string>", "اجمع": "string",
                    "كبير": "string", "صغير": "string", "استبدل": "string", "قص": "string",
                    "عكس_نص": "string", "قالب": "string", "اقرأ_ملف": "string",
                    "يحتوي": "bool", "يبدأ_ب": "bool", "ينتهي_ب": "bool", "تأكد": "bool",
                    "الآن": "double", "مفاتيح": "vector<string>",
                }.get(name, "double")
            if callee[0] == "attr":
                obj_t = self.infer(callee[2])
                method = self.find_method(obj_t, callee[3])
                if method:
                    return method["ret"]
            return "double"
        if kind == "bin":
            op = expr[2]
            if op in ("==", "!=", "<", ">", "<=", ">="):
                return "bool"
            left, right = self.infer(expr[3]), self.infer(expr[4])
            if op == "+" and (left == "string" or right == "string"):
                return "string"
            if left.startswith("vector<") and op == "+":
                return left
            if "double" in (left, right) or op == "/":
                return "double"
            return "long long"
        return "double"

    def find_method(self, class_name, method_name):
        cls = self.classes.get(class_name)
        while cls:
            if method_name in cls["methods"]:
                return cls["methods"][method_name]
            cls = self.classes.get(cls["base"]) if cls["base"] else None
        return None

    # ---------- جمع التعريفات ----------
    def collect(self, body):
        for stmt in body:
            if stmt[0] == "func":
                if stmt[6]:
                    raise SadError("الوضع الأصلي لا يدعم غير_متزامنة بعد — استخدم المفسّر أو --سريع", stmt[1])
                self.functions[stmt[2]] = {
                    "params": [(p, TYPE_MAP.get(t) if t else None) for p, t in stmt[3]],
                    "ret": TYPE_MAP.get(stmt[5]) if stmt[5] else None,
                    "body": stmt[4], "line": stmt[1],
                }
            elif stmt[0] == "class":
                methods = {}
                for m in stmt[4]:
                    if m[6]:
                        raise SadError("الوضع الأصلي لا يدعم غير_متزامنة بعد", m[1])
                    methods[m[2]] = {
                        "params": [(p, TYPE_MAP.get(t) if t else None) for p, t in m[3][1:]],
                        "ret": TYPE_MAP.get(m[5]) if m[5] else None,
                        "body": m[4], "line": m[1],
                    }
                self.classes[stmt[2]] = {"base": stmt[3], "methods": methods, "fields": {}}
        # استنتاج معاملات الدوال من مواقع الاستدعاء، ونوع الإرجاع من ارجع
        for _ in range(3):
            self.infer_calls(body)
            for name, fn in self.functions.items():
                self.infer_function(fn)
            for cls_name, cls in self.classes.items():
                self.current_class = cls_name
                for method in cls["methods"].values():
                    self.infer_function(method, cls_name)
                self.current_class = None
        for fn in self.functions.values():
            fn["params"] = [(p, t or "double") for p, t in fn["params"]]
            fn["ret"] = fn["ret"] or "void"
        for cls in self.classes.values():
            for method in cls["methods"].values():
                method["params"] = [(p, t or "double") for p, t in method["params"]]
                method["ret"] = method["ret"] or "void"

    def infer_function(self, fn, class_name=None):
        scope = {p: t for p, t in fn["params"] if t}
        if class_name:
            scope["هذا"] = class_name
            for fname, ftype in self.classes[class_name]["fields"].items():
                scope.setdefault(fname, ftype)
        self.scopes.append(scope)
        self.collect_vars(fn["body"])
        if fn["ret"] is None:
            for stmt in self.walk(fn["body"]):
                if stmt[0] == "return" and stmt[2] is not None:
                    fn["ret"] = self.infer(stmt[2])
                    break
        self.scopes.pop()

    def walk(self, statements):
        for stmt in statements:
            yield stmt
            for part in stmt[2:]:
                if isinstance(part, list) and part and isinstance(part[0], tuple):
                    yield from self.walk(part)

    def collect_vars(self, body):
        for stmt in self.walk(body):
            if stmt[0] == "let":
                self.scopes[-1][stmt[2]] = TYPE_MAP.get(stmt[4]) if stmt[4] else self.infer(stmt[3])
            elif stmt[0] == "for":
                self.scopes[-1][stmt[2]] = "long long"
            elif stmt[0] == "assign" and stmt[2][0] == "attr" and self.current_class:
                # هذا.حقل = قيمة داخل إنشاء => تعريف حقل
                if stmt[2][2][0] == "var" and stmt[2][2][2] == "هذا":
                    fields = self.classes[self.current_class]["fields"]
                    fields.setdefault(stmt[2][3], self.infer(stmt[3]))

    def infer_calls(self, body):
        for stmt in self.walk(body):
            self.infer_calls_expr(stmt)

    def infer_calls_expr(self, node):
        if isinstance(node, tuple):
            if node and node[0] == "call" and node[2][0] == "var":
                fn = self.functions.get(node[2][2])
                if fn:
                    for i, arg in enumerate(node[3]):
                        if i < len(fn["params"]) and fn["params"][i][1] is None:
                            fn["params"][i] = (fn["params"][i][0], self.infer(arg))
                cls = self.classes.get(node[2][2])
                if cls:
                    init = cls["methods"].get("إنشاء") or cls["methods"].get("انشاء")
                    if init:
                        for i, arg in enumerate(node[3]):
                            if i < len(init["params"]) and init["params"][i][1] is None:
                                init["params"][i] = (init["params"][i][0], self.infer(arg))
            for part in node[1:]:
                self.infer_calls_expr(part)
        elif isinstance(node, list):
            for part in node:
                self.infer_calls_expr(part)

    # ---------- توليد الكود ----------
    def emit(self, indent, text):
        self.lines.append("    " * indent + text)

    def transpile(self, source: str) -> str:
        body = Parser(tokenize(source)).parse()
        for stmt in body:
            if stmt[0] == "import":
                raise SadError("الوضع الأصلي لا يدعم الاستيراد بعد — استخدم المفسّر أو --سريع", stmt[1])
        self.collect(body)
        self.lines = [HEADER]
        # إعلانات مسبقة للأصناف والدوال
        for name in self.classes:
            self.emit(0, f"struct {sanitize(name)};")
        for name, fn in self.functions.items():
            params = ", ".join(f"{t} {sanitize(p)}" for p, t in fn["params"])
            self.emit(0, f"{fn['ret']} {sanitize(name)}({params});")
        for name, cls in self.classes.items():
            self.gen_class(name, cls)
        for name, fn in self.functions.items():
            self.gen_function(name, fn)
        self.emit(0, "int main(){")
        self.scopes = [{}]
        self.collect_vars(body)
        for stmt in body:
            if stmt[0] not in ("func", "class"):
                self.stmt(stmt, 1)
        self.emit(1, "return 0;")
        self.emit(0, "}")
        return "\n".join(self.lines) + "\n"

    def gen_class(self, name, cls):
        base = f" : public {sanitize(cls['base'])}" if cls["base"] else ""
        self.emit(0, f"struct {sanitize(name)}{base} {{")
        # حقول الأب لا تُكرر
        inherited = set()
        parent = self.classes.get(cls["base"]) if cls["base"] else None
        while parent:
            inherited |= set(parent["fields"])
            parent = self.classes.get(parent["base"]) if parent["base"] else None
        for fname, ftype in cls["fields"].items():
            if fname not in inherited:
                self.emit(1, f"{ftype} {sanitize(fname)};")
        self.current_class = name
        for mname, method in cls["methods"].items():
            params = ", ".join(f"{t} {sanitize(p)}" for p, t in method["params"])
            if mname in ("إنشاء", "انشاء"):
                self.emit(1, f"{sanitize(name)}({params}) {{")
            else:
                self.emit(1, f"{method['ret']} {sanitize(mname)}({params}) {{")
            self.scopes.append({p: t for p, t in method["params"]} | {"هذا": name})
            self.collect_vars(method["body"])
            self.current_ret = method["ret"]
            for stmt in method["body"]:
                self.stmt(stmt, 2)
            self.scopes.pop()
            self.emit(1, "}")
        if cls["base"] and not any(m in cls["methods"] for m in ("إنشاء", "انشاء")):
            self.emit(1, f"using {sanitize(cls['base'])}::{sanitize(cls['base'])};")
        self.current_class = None
        self.emit(0, "};")

    def gen_function(self, name, fn):
        params = ", ".join(f"{t} {sanitize(p)}" for p, t in fn["params"])
        self.emit(0, f"{fn['ret']} {sanitize(name)}({params}) {{")
        self.scopes.append(dict(fn["params"]))
        self.collect_vars(fn["body"])
        self.current_ret = fn["ret"]
        for stmt in fn["body"]:
            self.stmt(stmt, 1)
        self.scopes.pop()
        self.emit(0, "}")

    def stmt(self, stmt, indent):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            type_ = TYPE_MAP.get(stmt[4]) if stmt[4] else self.infer(stmt[3])
            self.scopes[-1][stmt[2]] = type_
            self.emit(indent, f"{type_} {sanitize(stmt[2])} = {self.expr(stmt[3])};")
        elif kind == "assign":
            self.emit(indent, f"{self.expr(stmt[2])} = {self.expr(stmt[3])};")
        elif kind == "expr":
            self.emit(indent, f"{self.expr(stmt[2])};")
        elif kind == "if":
            self.emit(indent, f"if ({self.expr(stmt[2])}) {{")
            for s in stmt[3]:
                self.stmt(s, indent + 1)
            if stmt[4]:
                self.emit(indent, "} else {")
                for s in stmt[4]:
                    self.stmt(s, indent + 1)
            self.emit(indent, "}")
        elif kind == "while":
            self.emit(indent, f"while ({self.expr(stmt[2])}) {{")
            for s in stmt[3]:
                self.stmt(s, indent + 1)
            self.emit(indent, "}")
        elif kind == "for":
            self.scopes[-1][stmt[2]] = "long long"
            var = sanitize(stmt[2])
            self.emit(indent, f"for (long long {var} = {self.expr(stmt[3])}, _نهاية = {self.expr(stmt[4])}, "
                              f"_خطوة = {self.expr(stmt[5])}; _خطوة > 0 ? {var} <= _نهاية : {var} >= _نهاية; {var} += _خطوة) {{")
            for s in stmt[6]:
                self.stmt(s, indent + 1)
            self.emit(indent, "}")
        elif kind == "foreach":
            elem_t = self.infer(stmt[3])
            inner = elem_t[7:-1] if elem_t.startswith("vector<") else "auto"
            self.scopes[-1][stmt[2]] = inner if inner != "auto" else "double"
            self.emit(indent, f"for (auto& {sanitize(stmt[2])} : {self.expr(stmt[3])}) {{")
            for s in stmt[4]:
                self.stmt(s, indent + 1)
            self.emit(indent, "}")
        elif kind == "try":
            self.emit(indent, "try {")
            for s in stmt[2]:
                self.stmt(s, indent + 1)
            if stmt[4]:
                self.emit(indent, "} catch (const std::exception& _استثناء) {")
                self.scopes.append({stmt[3]: "string"})
                self.emit(indent + 1, f"string {sanitize(stmt[3])} = _استثناء.what();")
                for s in stmt[4]:
                    self.stmt(s, indent + 1)
                self.scopes.pop()
            self.emit(indent, "}")
            for s in stmt[5]:  # أخيراً: تُنفذ بعدها (تقريب آمن بلا قفزات)
                self.stmt(s, indent)
        elif kind == "throw":
            self.emit(indent, f"throw runtime_error(sad_str({self.expr(stmt[2])}));")
        elif kind == "return":
            self.emit(indent, f"return {self.expr(stmt[2])};" if stmt[2] else "return;")
        elif kind in ("break", "continue"):
            self.emit(indent, f"{kind};")
        elif kind in ("func", "class"):
            pass
        else:
            raise SadError(f"الوضع الأصلي لا يدعم: {kind}", line)

    def expr(self, expr) -> str:
        kind = expr[0]
        if kind == "lit":
            v = expr[2]
            if isinstance(v, bool):
                return "true" if v else "false"
            if v is None:
                return "0"
            if isinstance(v, str):
                escaped = v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
                return f'string("{escaped}")'
            return repr(v)
        if kind == "var":
            if expr[2] == "ط":
                return "M_PI"
            return sanitize(expr[2])
        if kind == "list":
            elem = self.infer(expr)[7:-1]
            items = ", ".join(self.expr(x) for x in expr[2])
            return f"vector<{elem}>{{{items}}}"
        if kind == "dict":
            type_ = self.infer(expr)
            pairs = ", ".join(f"{{{self.expr(k)}, {self.expr(v)}}}" for k, v in expr[2])
            return f"{type_}{{{pairs}}}"
        if kind == "not":
            return f"(!{self.expr(expr[2])})"
        if kind == "neg":
            return f"(-{self.expr(expr[2])})"
        if kind in ("and", "or"):
            return f"({self.expr(expr[2])} {'&&' if kind == 'and' else '||'} {self.expr(expr[3])})"
        if kind == "await":
            raise SadError("الوضع الأصلي لا يدعم انتظر بعد", expr[1])
        if kind == "index":
            return f"{self.expr(expr[2])}[{self.expr(expr[3])}]"
        if kind == "attr":
            obj = expr[2]
            if obj[0] == "var" and obj[2] == "هذا":
                return f"this->{sanitize(expr[3])}"
            return f"{self.expr(obj)}.{sanitize(expr[3])}"
        if kind == "call":
            return self.call(expr)
        if kind == "bin":
            op = expr[2]
            left_t, right_t = self.infer(expr[3]), self.infer(expr[4])
            left, right = self.expr(expr[3]), self.expr(expr[4])
            if op == "+" and (left_t == "string" or right_t == "string"):
                return f"(sad_str({left}) + sad_str({right}))"
            if op == "**":
                return f"pow((double){left}, (double){right})"
            if op == "/":
                return f"((double){left} / (double){right})"
            return f"({left} {op} {right})"
        raise SadError(f"تعبير غير مدعوم في الوضع الأصلي: {kind}", expr[1])

    def call(self, expr) -> str:
        callee, args = expr[2], [self.expr(a) for a in expr[3]]
        joined = ", ".join(args)
        if callee[0] == "attr":
            return f"{self.expr(callee)}({joined})"
        if callee[0] != "var":
            return f"{self.expr(callee)}({joined})"
        name = callee[2]
        if name in self.classes or name in self.functions:
            return f"{sanitize(name)}({joined})"
        builtin = {
            "اطبع": f"sad_print({joined})",
            "طول": f"sad_len({args[0]})" if args else "0",
            "نص": f"sad_str({args[0]})" if args else 'string("")',
            "رقم": f"stod(sad_str({args[0]}))" if args else "0",
            "جذر": f"sqrt((double){args[0]})", "مطلق": f"abs({args[0]})",
            "تقريب": f"round((double){args[0]})", "أرضية": f"floor((double){args[0]})",
            "سقف": f"ceil((double){args[0]})", "جيب": f"sin((double){args[0]})",
            "جيب_تمام": f"cos((double){args[0]})", "ظل": f"tan((double){args[0]})",
            "لوغاريتم": f"log((double){args[0]})",
            "عشوائي": "((double)rand() / RAND_MAX)",
            "أضف": f"{args[0]}.push_back({args[1]})" if len(args) > 1 else "",
            "احذف": f"{args[0]}.erase({args[0]}.begin() + {args[1]})" if len(args) > 1 else "",
            "مجموع": f"sad_sum({args[0]})", "أكبر": f"sad_maxv({args[0]})",
            "أصغر": f"sad_minv({args[0]})",
            "متوسط": f"(sad_sum({args[0]}) / (double){args[0]}.size())",
            "يحتوي": f"(find({args[0]}.begin(), {args[0]}.end(), {args[1]}) != {args[0]}.end())" if len(args) > 1 else "false",
            "كبير": f"([](string s){{ for(char& c: s) c=toupper(c); return s; }})({args[0]})",
            "صغير": f"([](string s){{ for(char& c: s) c=tolower(c); return s; }})({args[0]})",
            "مدى": (f"([](long long a, long long b){{ vector<long long> v; "
                    f"for(long long i=a;i<b;i++) v.push_back(i); return v; }})"
                    f"({args[0] if len(args) > 1 else '0'}, {args[-1]})"),
            "تأكد": f"({args[0]} ? true : throw runtime_error({args[1] if len(args) > 1 else chr(34)+'فشل التأكد'+chr(34)}))",
            "نام": f"this_thread::sleep_for(chrono::duration<double>({args[0]}))",
        }
        if name in builtin:
            return builtin[name]
        raise SadError(f"الدالة {name} غير مدعومة في الوضع الأصلي بعد — استخدم المفسّر أو --سريع", expr[1])


def transpile_cpp(source: str) -> str:
    return CppTranspiler().transpile(source)


def compile_native(source: str, cache_dir: str | None = None) -> str:
    """يترجم ويجمّع بـ g++ -O3 -march=native، مع تخزين مؤقت حسب بصمة المصدر."""
    gxx = shutil.which("g++") or shutil.which("c++")
    if not gxx:
        raise SadError("الوضع الأصلي يحتاج g++ — ثبّته أولاً")
    cpp = transpile_cpp(source)
    digest = hashlib.sha256(cpp.encode()).hexdigest()[:16]
    cache = cache_dir or os.path.join(os.path.expanduser("~"), ".cache", "alsad")
    os.makedirs(cache, exist_ok=True)
    binary = os.path.join(cache, f"sad-{digest}")
    if os.path.exists(binary):
        return binary
    cpp_path = os.path.join(cache, f"sad-{digest}.cpp")
    with open(cpp_path, "w", encoding="utf-8") as fh:
        fh.write(cpp)
    result = subprocess.run(
        [gxx, "-O3", "-march=native", "-std=c++17", cpp_path, "-o", binary],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise SadError(f"فشل تجميع C++:\n{result.stderr[:2000]}")
    return binary


def run_native(source: str, out=None) -> int:
    binary = compile_native(source)
    if out is None:
        return subprocess.run([binary]).returncode
    result = subprocess.run([binary], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        out(line)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result.returncode
