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
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <numeric>
#include <stdexcept>
#include <string>
#include <thread>
#include <tuple>
#include <unordered_map>
#include <utility>
#include <vector>
using namespace std;
static string sad_str(long long v){ char b[32]; auto r=to_chars(b,b+32,v); return string(b,r.ptr); }
static string sad_str(int v){ return sad_str((long long)v); }
static string sad_str(double v){ if (v==floor(v) && fabs(v)<1e15) return sad_str((long long)v);
  char b[64]; auto r=to_chars(b,b+64,v,chars_format::general,15); return string(b,r.ptr); }
static string sad_str(bool v){ return v?"صحيح":"خطأ"; }
static string sad_str(const string& v){ return v; }
template<typename T> static string sad_str(const vector<T>& v){
  string s="["; s.reserve(v.size()*8+2);
  for(size_t i=0;i<v.size();i++){ if(i) s+="، "; s+=sad_str(v[i]); } return s+"]"; }
template<typename K,typename V> static string sad_str(const map<K,V>& m){
  string s="{"; bool f=true; for(auto& kv:m){ if(!f) s+="، "; f=false;
  s+=sad_str(kv.first)+": "+sad_str(kv.second);} return s+"}"; }
static void sad_print(){ cout.put('\n'); }
template<typename T,typename... R> static void sad_print(T&& first, R&&... rest){
  cout<<sad_str(first); if constexpr(sizeof...(rest)>0){ cout.put(' '); sad_print(rest...); }
  else cout.put('\n'); }
template<typename T> static long long sad_len(const T& v){ return (long long)v.size(); }
static long long sad_len(const string& v){ long long n=0;
  for(unsigned char c: v) if((c & 0xC0) != 0x80) n++; return n; }
static string sad_char_at(const string& v, long long idx){
  long long total = sad_len(v); if(idx < 0) idx += total;
  long long cur = 0;
  for(size_t i=0;i<v.size();){
    size_t len = 1; unsigned char c = v[i];
    if((c & 0xE0) == 0xC0) len=2; else if((c & 0xF0) == 0xE0) len=3;
    else if((c & 0xF8) == 0xF0) len=4;
    if(cur == idx) return v.substr(i, len);
    i += len; cur++;
  }
  return "";
}
template<typename T> static T sad_sum(const vector<T>& v){ return accumulate(v.begin(),v.end(),T{}); }
template<typename T> static T sad_maxv(const vector<T>& v){ return *max_element(v.begin(),v.end()); }
template<typename T> static T sad_minv(const vector<T>& v){ return *min_element(v.begin(),v.end()); }
struct sad_tuple_hash{
  template<typename... T> size_t operator()(const tuple<T...>& t) const {
    size_t h=0;
    apply([&](const T&... xs){ ((h ^= hash<decay_t<T>>{}(xs) + 0x9e3779b97f4a7c15ULL + (h<<6) + (h>>2)), ...); }, t);
    return h;
  }
};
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


PURE_BUILTINS = {
    "طول", "نص", "رقم", "نوع", "جذر", "مطلق", "تقريب", "أرضية", "سقف",
    "جيب", "جيب_تمام", "ظل", "لوغاريتم", "مجموع", "أكبر", "أصغر", "متوسط",
    "وسيط", "يحتوي", "كبير", "صغير", "مدى", "رتب", "اعكس", "قسم", "اجمع",
    "استبدل", "قص", "عكس_نص", "قالب", "مفاتيح", "يبدأ_ب", "ينتهي_ب",
}
SCALAR_TYPES = {"long long", "double", "bool", "string"}


class CppTranspiler:
    def __init__(self, memo=True):
        self.memo_enabled = memo
        self.current_function = None
        self.current_params = []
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
            return self.lookup(expr[2]) or "?"
        if kind == "list":
            if not expr[2]:
                return "vector<double>"
            types = [self.infer(item) for item in expr[2]]
            if len(set(types)) > 1 and all(t in self.classes for t in types):
                common = self._common_base(types)
                if common:
                    return f"vector<shared_ptr<{common}>>"
            return f"vector<{types[0]}>"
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
            return "?"
        if kind == "attr":
            obj_t = self.infer(expr[2])
            if obj_t.startswith("shared_ptr<"):
                obj_t = obj_t[11:-1]
            cls = self.classes.get(obj_t)
            if cls:
                if expr[3] in cls["fields"]:
                    return cls["fields"][expr[3]]
                method = self.find_method(obj_t, expr[3])
                if method:
                    return method["ret"] or "?"
            return "?"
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
                    "جذر": "double", "مطلق": self.infer(expr[3][0]) if expr[3] else "?",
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
                    "عكس_نص": "string", "أيقونة": "string", "قالب": "string", "اقرأ_ملف": "string",
                    "يحتوي": "bool", "يبدأ_ب": "bool", "ينتهي_ب": "bool", "تأكد": "bool",
                    "الآن": "double", "مفاتيح": "vector<string>",
                }.get(name, "?")
            if callee[0] == "attr":
                obj_t = self.infer(callee[2])
                if obj_t.startswith("shared_ptr<"):
                    obj_t = obj_t[11:-1]
                method = self.find_method(obj_t, callee[3])
                if method:
                    return method["ret"] or "?"
            return "?"
        if kind == "bin":
            op = expr[2]
            left_e, right_e = expr[3], expr[4]
            lok, lv = self._const_value(left_e)
            rok, rv = self._const_value(right_e)
            if op == "+" and rok and rv == 0 and self.infer(left_e) != "string":
                return self.expr(left_e)
            if op == "+" and lok and lv == 0 and self.infer(right_e) != "string":
                return self.expr(right_e)
            if op == "-" and rok and rv == 0:
                return self.expr(left_e)
            if op == "*" and rok and rv == 1:
                return self.expr(left_e)
            if op == "*" and lok and lv == 1:
                return self.expr(right_e)
            if op == "*" and ((rok and rv == 0 and self._is_pure_expr(left_e))
                              or (lok and lv == 0 and self._is_pure_expr(right_e))):
                return "0"
            if op == "/" and rok and rv == 1:
                return f"((double){self.expr(left_e)})"
            if op == "**" and rok and rv == 1:
                return f"pow((double){self.expr(left_e)}, 1.0)" if False else self.expr(left_e)
            if op == "**" and rok and rv == 2 and left_e[0] in ("var", "lit"):
                x = self.expr(left_e)
                return f"((double)({x}) * (double)({x}))"
            if op == "**" and rok and rv == 0 and self._is_pure_expr(left_e):
                return "1.0"
            if op in ("==", "<=", ">=") and left_e == right_e and self._is_pure_expr(left_e):
                return "true"
            if op in ("!=", "<", ">") and left_e == right_e and self._is_pure_expr(left_e):
                return "false"
            if op in ("==", "!=", "<", ">", "<=", ">="):
                return "bool"
            left, right = self.infer(expr[3]), self.infer(expr[4])
            if op == "+" and (left == "string" or right == "string"):
                return "string"
            if left.startswith("vector<") and op == "+":
                return left
            if op == "/":
                return "double"
            if left == "?":
                return right
            if right == "?":
                return left
            if "double" in (left, right):
                return "double"
            return "long long"
        return "?"

    def _ancestors(self, class_name):
        chain = []
        cls = self.classes.get(class_name)
        while cls:
            chain.append(class_name)
            class_name = cls["base"]
            cls = self.classes.get(class_name) if class_name else None
        return chain

    def _common_base(self, types):
        common = self._ancestors(types[0])
        for type_ in types[1:]:
            ancestors = set(self._ancestors(type_))
            common = [c for c in common if c in ancestors]
        return common[0] if common else None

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
            fn["params"] = [(p, t if t and t != "?" else "double") for p, t in fn["params"]]
            fn["ret"] = fn["ret"] if fn["ret"] and fn["ret"] != "?" else ("double" if fn["ret"] == "?" else "void")
        for cls in self.classes.values():
            for method in cls["methods"].values():
                method["params"] = [(p, t if t and t != "?" else "double") for p, t in method["params"]]
                method["ret"] = method["ret"] if method["ret"] and method["ret"] != "?" else ("double" if method["ret"] == "?" else "void")
        self.analyze()


    # ---------- تحليلات التحسين: نقاء/تذكير/ذيل/مراجع ----------
    def _nodes(self, node):
        if isinstance(node, tuple):
            yield node
            for part in node[1:]:
                yield from self._nodes(part)
        elif isinstance(node, list):
            for part in node:
                yield from self._nodes(part)

    def _locals(self, fn):
        names = {name for name, _ in fn["params"]}
        for node in self._nodes(fn["body"]):
            if node and node[0] == "let":
                names.add(node[2])
            elif node and node[0] in ("for", "foreach"):
                names.add(node[2])
            elif node and node[0] == "try" and node[3]:
                names.add(node[3])
        return names

    def _is_pure(self, fn, pure_names):
        locals_ = self._locals(fn)
        for node in self._nodes(fn["body"]):
            if not node:
                continue
            kind = node[0]
            if kind in ("try", "throw", "func", "class", "import", "await"):
                return False
            if kind == "assign":
                if node[2][0] != "var" or node[2][2] not in locals_:
                    return False
            elif kind == "var":
                name = node[2]
                if name not in locals_ and name not in pure_names and name != "ط":
                    return False
            elif kind == "call":
                callee = node[2]
                if callee[0] != "var":
                    return False
                if callee[2] not in pure_names and callee[2] not in PURE_BUILTINS:
                    return False
            elif kind == "attr":
                return False
        return True

    def _self_calls(self, name, fn):
        calls = []
        for node in self._nodes(fn["body"]):
            if node and node[0] == "call" and node[2][0] == "var" and node[2][2] == name:
                calls.append(node)
        return calls

    def _tail_calls(self, name, fn):
        tail = []
        for node in self._nodes(fn["body"]):
            if not node:
                continue
            if node[0] == "return" and node[2] and node[2][0] == "call" \
                    and node[2][2][0] == "var" and node[2][2][2] == name:
                tail.append(node[2])
            elif node[0] == "expr" and node[2][0] == "call" \
                    and node[2][2][0] == "var" and node[2][2][2] == name:
                tail.append(node[2])
        return tail

    def _param_refs(self, fn):
        mutated = set()
        param_names = {name for name, _ in fn["params"]}
        for node in self._nodes(fn["body"]):
            if not node:
                continue
            if node[0] == "assign":
                target = node[2]
                while target[0] in ("attr", "index"):
                    target = target[2]
                if target[0] == "var" and target[2] in param_names:
                    mutated.add(target[2])
            elif node[0] == "call" and node[2][0] == "var" \
                    and node[2][2] in ("أضف", "احذف") and node[3]:
                target = node[3][0]
                while target[0] in ("attr", "index"):
                    target = target[2]
                if target[0] == "var" and target[2] in param_names:
                    mutated.add(target[2])
        return [
            (type_ == "string" or type_.startswith(("vector<", "map<")))
            and name not in mutated
            for name, type_ in fn["params"]
        ]

    def analyze(self):
        pure_names = set(self.functions)
        changed = True
        while changed:
            changed = False
            for name in list(pure_names):
                if not self._is_pure(self.functions[name], pure_names):
                    pure_names.discard(name)
                    changed = True
        for name, fn in self.functions.items():
            self_calls = self._self_calls(name, fn)
            tail_calls = self._tail_calls(name, fn)
            fn["recursive"] = bool(self_calls)
            fn["tail"] = bool(self_calls) and len(tail_calls) == len(self_calls)
            fn["memo"] = bool(
                self.memo_enabled and self_calls and not fn["tail"]
                and name in pure_names and fn["params"]
                and fn["ret"] in SCALAR_TYPES
                and all(t in SCALAR_TYPES for _, t in fn["params"]))
            fn["param_ref"] = self._param_refs(fn)
            fn["small"] = len(list(self._nodes(fn["body"]))) <= 40 and not self_calls
        for cls in self.classes.values():
            for method in cls["methods"].values():
                method["param_ref"] = self._param_refs(method)
                method["recursive"] = False
                method["tail"] = False
                method["memo"] = False
                method["small"] = False

    def _sig_params(self, fn):
        refs = fn.get("param_ref") or [False] * len(fn["params"])
        return ", ".join(
            f"{'const ' if ref else ''}{type_}{'&' if ref else ''} {sanitize(name)}"
            for (name, type_), ref in zip(fn["params"], refs))

    def infer_function(self, fn, class_name=None):
        scope = {p: t for p, t in fn["params"] if t}
        if class_name:
            scope["هذا"] = class_name
            for fname, ftype in self.classes[class_name]["fields"].items():
                scope.setdefault(fname, ftype)
        self.scopes.append(scope)
        self.collect_vars(fn["body"])
        if fn["ret"] in (None, "?"):
            for stmt in self.walk(fn["body"]):
                if stmt[0] == "return" and stmt[2] is not None:
                    inferred = self.infer(stmt[2])
                    if inferred != "?":
                        fn["ret"] = inferred
                        break
                    fn["ret"] = "?"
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
                    inferred = self.infer(stmt[3])
                    if fields.get(stmt[2][3]) in (None, "?"):
                        fields[stmt[2][3]] = inferred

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
                            inferred = self.infer(arg)
                            if inferred not in ("?", "void"):
                                fn["params"][i] = (fn["params"][i][0], inferred)
                cls = self.classes.get(node[2][2])
                if cls:
                    init = self.find_method(node[2][2], "إنشاء") or self.find_method(node[2][2], "انشاء")
                    if init:
                        for i, arg in enumerate(node[3]):
                            if i < len(init["params"]) and init["params"][i][1] is None:
                                inferred = self.infer(arg)
                                if inferred not in ("?", "void"):
                                    init["params"][i] = (init["params"][i][0], inferred)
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
            self.emit(0, f"{fn['ret']} {sanitize(name)}({self._sig_params(fn)});")
            if fn.get("memo"):
                self.emit(0, f"{fn['ret']} {sanitize(name)}_impl({self._sig_params(fn)});")
        for name, cls in self.classes.items():
            self.gen_class(name, cls)
        for name, fn in self.functions.items():
            self.gen_function(name, fn)
        self.emit(0, "int main(){")
        self.emit(1, "ios::sync_with_stdio(false);")
        self.emit(1, "cin.tie(nullptr);")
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
                self.emit(1, f"{ftype if ftype != '?' else 'double'} {sanitize(fname)};")
        self.current_class = name
        has_subclass = any(c["base"] == name for c in self.classes.values())
        if has_subclass:
            self.emit(1, f"virtual ~{sanitize(name)}() = default;")
        for mname, method in cls["methods"].items():
            params = self._sig_params(method)
            if mname in ("إنشاء", "انشاء"):
                self.emit(1, f"{sanitize(name)}({params}) {{")
            else:
                overrides = cls["base"] and self.find_method(cls["base"], mname)
                virtual = "virtual " if (has_subclass or overrides) else ""
                override = " override" if overrides else ""
                self.emit(1, f"{virtual}{method['ret']} {sanitize(mname)}({params}){override} {{")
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
        params = self._sig_params(fn)
        if fn.get("memo"):
            # غلاف تذكير: الدالة نقية ومستدعية ذاتياً، فالنتيجة نفسها للمدخل نفسه
            types = [t for _, t in fn["params"]]
            names = [sanitize(n) for n, _ in fn["params"]]
            if len(types) == 1:
                key_type, key_expr = types[0], names[0]
                cache_type = f"unordered_map<{key_type}, {fn['ret']}>"
            else:
                key_type = f"tuple<{', '.join(types)}>"
                key_expr = f"{key_type}{{{', '.join(names)}}}"
                cache_type = f"unordered_map<{key_type}, {fn['ret']}, sad_tuple_hash>"
            self.emit(0, f"{fn['ret']} {sanitize(name)}({params}) {{")
            self.emit(1, f"static {cache_type} _ذاكرة;")
            self.emit(1, f"auto _مفتاح = {key_expr};")
            self.emit(1, "auto _موجود = _ذاكرة.find(_مفتاح);")
            self.emit(1, "if (_موجود != _ذاكرة.end()) return _موجود->second;")
            self.emit(1, f"{fn['ret']} _نتيجة = {sanitize(name)}_impl({', '.join(names)});")
            self.emit(1, "_ذاكرة.emplace(_مفتاح, _نتيجة);")
            self.emit(1, "return _نتيجة;")
            self.emit(0, "}")
            impl_name = f"{sanitize(name)}_impl"
        else:
            impl_name = sanitize(name)
        attr = ""
        if fn.get("small"):
            attr = "inline __attribute__((always_inline)) "
        elif fn.get("recursive"):
            attr = "__attribute__((hot)) "
        self.emit(0, f"{attr}{fn['ret']} {impl_name}({params}) {{")
        self.scopes.append(dict(fn["params"]))
        self.collect_vars(fn["body"])
        self.current_ret = fn["ret"]
        self.current_function = name if fn.get("tail") else None
        self.current_params = fn["params"]
        if fn.get("tail"):
            # تحويل الاستدعاء الذاتي الذيلي إلى حلقة: لا نمو للمكدس
            self.emit(1, "_sad_tail: for (;;) {")
            for stmt in fn["body"]:
                self.stmt(stmt, 2)
            self.emit(2, "break;")
            self.emit(1, "}")
            if fn["ret"] != "void":
                self.emit(1, "return {};")
        else:
            for stmt in fn["body"]:
                self.stmt(stmt, 1)
        self.current_function = None
        self.current_params = []
        self.scopes.pop()
        self.emit(0, "}")


    def _is_tail_call(self, expr):
        return bool(self.current_function and expr and expr[0] == "call"
                    and expr[2][0] == "var" and expr[2][2] == self.current_function)

    def _emit_tail_jump(self, call, indent):
        # تقييم كل الحجج في مؤقتات أولاً ثم الإسناد دفعة واحدة (تبادل آمن)
        self.emit(indent, "{")
        for i, ((_, type_), arg) in enumerate(zip(self.current_params, call[3])):
            self.emit(indent + 1, f"{type_} _tail{i} = {self.expr(arg)};")
        for i, (name, _) in enumerate(self.current_params[:len(call[3])]):
            self.emit(indent + 1, f"{sanitize(name)} = _tail{i};")
        self.emit(indent + 1, "goto _sad_tail;")
        self.emit(indent, "}")

    @staticmethod
    def _const_int(expr):
        if expr[0] == "lit" and isinstance(expr[2], int) and not isinstance(expr[2], bool):
            return expr[2]
        if expr[0] == "neg":
            inner = CppTranspiler._const_int(expr[2])
            return -inner if inner is not None else None
        return None

    def _closed_form(self, stmt, indent):
        """حلقة تجميع واحدة => صيغة مغلقة O(1) بدل O(n)، بحساب __int128 آمن."""
        _, _, loop_var, start, end, step, body = stmt
        if len(body) != 1 or body[0][0] != "assign":
            return False
        if not self._const_int(step):
            return False
        target, value = body[0][2], body[0][3]
        if target[0] != "var" or target[2] == loop_var:
            return False
        if self.lookup(target[2]) != "long long":
            return False
        if self.infer(start) != "long long" or self.infer(end) != "long long":
            return False
        if value[0] != "bin" or value[2] != "+":
            return False
        left, right = value[3], value[4]
        if left[0] == "var" and left[2] == target[2]:
            addend = right
        elif right[0] == "var" and right[2] == target[2]:
            addend = left
        else:
            return False
        is_loop_var = addend[0] == "var" and addend[2] == loop_var
        if not is_loop_var:
            # ثابت بالنسبة للحلقة: لا استدعاءات، لا متغير الحلقة، لا المجمع نفسه
            for node in self._nodes(addend):
                if node and node[0] == "call":
                    return False
                if node and node[0] == "var" and node[2] in (loop_var, target[2]):
                    return False
            if self.infer(addend) != "long long":
                return False
        step_v = self._const_int(step)
        acc = sanitize(target[2])
        self.emit(indent, "{")
        self.emit(indent + 1, f"__int128 _بداية = {self.expr(start)};")
        self.emit(indent + 1, f"__int128 _نهاية = {self.expr(end)};")
        if step_v > 0:
            self.emit(indent + 1, f"__int128 _عدد = _نهاية >= _بداية ? (_نهاية - _بداية) / {step_v} + 1 : 0;")
        else:
            self.emit(indent + 1, f"__int128 _عدد = _نهاية <= _بداية ? (_بداية - _نهاية) / {-step_v} + 1 : 0;")
        if is_loop_var:
            self.emit(indent + 1, f"{acc} += (long long)(_عدد * (2 * _بداية + (_عدد - 1) * {step_v}) / 2);")
        else:
            self.emit(indent + 1, f"{acc} += (long long)(({self.expr(addend)}) * _عدد);")
        self.emit(indent, "}")
        return True

    def stmt(self, stmt, indent):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            type_ = TYPE_MAP.get(stmt[4]) if stmt[4] else self.infer(stmt[3])
            if type_ in ("?", None):
                type_ = "double"
            self.scopes[-1][stmt[2]] = type_
            self.emit(indent, f"{type_} {sanitize(stmt[2])} = {self.expr(stmt[3])};")
        elif kind == "assign":
            self.emit(indent, f"{self.expr(stmt[2])} = {self.expr(stmt[3])};")
        elif kind == "expr":
            if self._is_tail_call(stmt[2]):
                self._emit_tail_jump(stmt[2], indent)
            else:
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
            if self._closed_form(stmt, indent):
                pass
            elif self._const_int(stmt[5]):
                step = self._const_int(stmt[5])
                cond = f"{var} <= _نهاية" if step > 0 else f"{var} >= _نهاية"
                incr = f"++{var}" if step == 1 else f"{var} += {step}"
                self.emit(indent, f"for (long long {var} = {self.expr(stmt[3])}, _نهاية = {self.expr(stmt[4])}; {cond}; {incr}) {{")
                for s in stmt[6]:
                    self.stmt(s, indent + 1)
                self.emit(indent, "}")
            else:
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
        elif kind == "greeting":
            self.emit(indent, 'sad_print(string("وعليكم السلام ورحمة الله وبركاته"));' if stmt[2] else 'sad_print(string("وعليكم السلام"));')
        elif kind == "throw":
            self.emit(indent, f"throw runtime_error(sad_str({self.expr(stmt[2])}));")
        elif kind == "return":
            if stmt[2] and self._is_tail_call(stmt[2]):
                self._emit_tail_jump(stmt[2], indent)
            else:
                self.emit(indent, f"return {self.expr(stmt[2])};" if stmt[2] else "return;")
        elif kind in ("break", "continue"):
            self.emit(indent, f"{kind};")
        elif kind in ("func", "class"):
            pass
        else:
            raise SadError(f"الوضع الأصلي لا يدعم: {kind}", line)


    def _const_value(self, expr):
        kind = expr[0]
        if kind == "lit":
            return True, expr[2]
        if kind == "neg":
            ok, v = self._const_value(expr[2])
            return (True, -v) if ok and isinstance(v, (int, float)) and not isinstance(v, bool) else (False, None)
        if kind == "not":
            ok, v = self._const_value(expr[2])
            return (True, not v) if ok else (False, None)
        if kind in ("and", "or"):
            ok1, a = self._const_value(expr[2]); ok2, b = self._const_value(expr[3])
            if ok1 and ok2:
                return True, bool(a and b) if kind == "and" else bool(a or b)
            return False, None
        if kind == "bin":
            ok1, a = self._const_value(expr[3]); ok2, b = self._const_value(expr[4])
            if not (ok1 and ok2):
                return False, None
            op = expr[2]
            try:
                if op == "+": return True, a + b
                if op == "-": return True, a - b
                if op == "*": return True, a * b
                if op == "/": return (True, a / b) if b != 0 else (False, None)
                if op == "%": return (True, a % b) if b != 0 else (False, None)
                if op == "**":
                    v = a ** b
                    return (True, v) if isinstance(v, (int, float)) and abs(v) < 1e308 else (False, None)
                if op == "==": return True, a == b
                if op == "!=": return True, a != b
                if op == "<": return True, a < b
                if op == ">": return True, a > b
                if op == "<=": return True, a <= b
                if op == ">=": return True, a >= b
            except Exception:
                return False, None
        return False, None

    def _is_pure_expr(self, expr):
        return not any(n and n[0] == "call" for n in self._nodes(expr))

    def expr(self, expr) -> str:
        kind = expr[0]
        if kind in ("bin", "neg", "not", "and", "or"):
            ok, value = self._const_value(expr)
            if ok:
                return self.expr(("lit", expr[1], value))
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
            if elem.startswith("shared_ptr<"):
                parts = []
                for item in expr[2]:
                    item_t = self.infer(item)
                    if item[0] == "call" and item[2][0] == "var" and item[2][2] in self.classes:
                        args = ", ".join(self.expr(a) for a in item[3])
                        parts.append(f"make_shared<{sanitize(item_t)}>({args})")
                    else:
                        parts.append(f"make_shared<{sanitize(item_t)}>({self.expr(item)})")
                return f"vector<{elem}>{{{', '.join(parts)}}}"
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
            if self.infer(expr[2]) == "string":
                return f"sad_char_at({self.expr(expr[2])}, {self.expr(expr[3])})"
            return f"{self.expr(expr[2])}[{self.expr(expr[3])}]"
        if kind == "attr":
            obj = expr[2]
            if obj[0] == "var" and obj[2] == "هذا":
                return f"this->{sanitize(expr[3])}"
            if self.infer(obj).startswith("shared_ptr<"):
                return f"{self.expr(obj)}->{sanitize(expr[3])}"
            return f"{self.expr(obj)}.{sanitize(expr[3])}"
        if kind == "call":
            return self.call(expr)
        if kind == "bin":
            op = expr[2]
            left_e, right_e = expr[3], expr[4]
            lok, lv = self._const_value(left_e)
            rok, rv = self._const_value(right_e)
            if op == "+" and rok and rv == 0 and self.infer(left_e) != "string":
                return self.expr(left_e)
            if op == "+" and lok and lv == 0 and self.infer(right_e) != "string":
                return self.expr(right_e)
            if op == "-" and rok and rv == 0:
                return self.expr(left_e)
            if op == "*" and rok and rv == 1:
                return self.expr(left_e)
            if op == "*" and lok and lv == 1:
                return self.expr(right_e)
            if op == "*" and ((rok and rv == 0 and self._is_pure_expr(left_e))
                              or (lok and lv == 0 and self._is_pure_expr(right_e))):
                return "0"
            if op == "/" and rok and rv == 1:
                return f"((double){self.expr(left_e)})"
            if op == "**" and rok and rv == 1:
                return f"pow((double){self.expr(left_e)}, 1.0)" if False else self.expr(left_e)
            if op == "**" and rok and rv == 2 and left_e[0] in ("var", "lit"):
                x = self.expr(left_e)
                return f"((double)({x}) * (double)({x}))"
            if op == "**" and rok and rv == 0 and self._is_pure_expr(left_e):
                return "1.0"
            if op in ("==", "<=", ">=") and left_e == right_e and self._is_pure_expr(left_e):
                return "true"
            if op in ("!=", "<", ">") and left_e == right_e and self._is_pure_expr(left_e):
                return "false"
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


def transpile_cpp(source: str, memo: bool = True) -> str:
    return CppTranspiler(memo=memo).transpile(source)


def compile_native(source: str, cache_dir: str | None = None,
                   memo: bool = True, pgo: bool = False) -> str:
    """يترجم ويجمّع بـ g++ -O3 -march=native، مع تخزين مؤقت حسب بصمة المصدر.

    pgo=True: تجميع على مرحلتين (Profile-Guided Optimization) — يُشغّل
    البرنامج مرة لجمع بيانات الأداء ثم يعيد التجميع بها، فيُنفَّذ البرنامج
    مرتين إجمالاً؛ لا تستخدمه إن كان للبرنامج آثار جانبية لا تريد تكرارها.
    """
    gxx = shutil.which("g++") or shutil.which("c++")
    if not gxx:
        raise SadError("الوضع الأصلي يحتاج g++ — ثبّته أولاً")
    cpp = transpile_cpp(source, memo=memo)
    needs_exceptions = any(word in source for word in
                           ("حاول", "ارمي", "ارمِ", "تأكد", "رقم("))
    flags = ["-O3", "-march=native", "-std=c++17", "-DNDEBUG",
             "-fno-rtti", "-flto=auto", "-funroll-loops"]
    if not needs_exceptions:
        flags.append("-fno-exceptions")
    digest = hashlib.sha256(
        (cpp + "|".join(flags) + f"|pgo={pgo}").encode()).hexdigest()[:16]
    cache = cache_dir or os.path.join(os.path.expanduser("~"), ".cache", "alsad")
    os.makedirs(cache, exist_ok=True)
    binary = os.path.join(cache, f"sad-{digest}")
    if os.path.exists(binary):
        return binary
    cpp_path = os.path.join(cache, f"sad-{digest}.cpp")
    with open(cpp_path, "w", encoding="utf-8") as fh:
        fh.write(cpp)

    def build(extra, out):
        result = subprocess.run([gxx, *flags, *extra, cpp_path, "-o", out],
                                capture_output=True, text=True)
        if result.returncode != 0:
            raise SadError(f"فشل تجميع C++:\n{result.stderr[:2000]}")

    if pgo:
        profile_dir = os.path.join(cache, f"pgo-{digest}")
        os.makedirs(profile_dir, exist_ok=True)
        instrumented = binary + "-instrumented"
        build([f"-fprofile-generate={profile_dir}"], instrumented)
        subprocess.run([instrumented], capture_output=True, text=True)
        build([f"-fprofile-use={profile_dir}", "-fprofile-correction"], binary)
        os.remove(instrumented)
    else:
        build([], binary)
    return binary


def run_native(source: str, out=None, memo: bool = True, pgo: bool = False) -> int:
    binary = compile_native(source, memo=memo, pgo=pgo)
    if out is None:
        return subprocess.run([binary]).returncode
    result = subprocess.run([binary], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        out(line)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result.returncode
