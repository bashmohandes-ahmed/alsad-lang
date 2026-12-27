"""الويب في لغة الصاد: الصاد ← JavaScript، وتوليد HTML/CSS.

- ``transpile_js(source)``: يحوّل برنامج صاد إلى JavaScript حديث (ES2022)
  يعمل في المتصفح وNode، مع مكتبة تشغيل عربية (اطبع، طول، رياضيات...).
- ``generate_html(source, title, css)``: صفحة HTML كاملة (RTL، عربية)
  فيها كود الصاد مترجماً إلى JavaScript داخل ``<script type="module">``.
- ``element(tag, children, **attrs)``: بناء HTML من Python مع تهريب آمن.
- دوال DOM من داخل الصاد: ``عنصر("app")``، ``أنشئ_عنصر("button")``،
  ``أضف_للصفحة(زر)``، ``عند(زر، "click"، دالتي)``، وخصائص ``نص``/``قيمة``.
"""
from __future__ import annotations

import html
import json
import os

from .core import Parser, SadError, find_sad_module, sad_module_exports, tokenize

JS_KEYWORDS = {
    "break", "case", "catch", "class", "const", "continue", "debugger",
    "default", "delete", "do", "else", "export", "extends", "false",
    "finally", "for", "function", "if", "import", "in", "instanceof",
    "new", "null", "return", "super", "switch", "this", "throw", "true",
    "try", "typeof", "var", "void", "while", "with", "yield", "let",
    "static", "await", "async", "of",
}

BUILTINS = {
    "اطبع", "طول", "نص", "رقم", "نوع", "أضف", "أدخل", "ادخل", "مفاتيح", "قيم",
    "يحتوي", "كبير", "صغير", "قسم", "اجمع", "استبدل", "يبدأ_ب", "ينتهي_ب",
    "جذر", "مطلق", "تقريب", "أرضية", "سقف", "جيب", "جيب_تمام", "ظل",
    "لوغاريتم", "عشوائي", "رتب", "اعكس", "مجموع", "أكبر", "أصغر", "مدى",
    "تأكد", "قالب", "طبق", "صفّي", "صفي", "اختزل", "متوسط", "وسيط", "احذف",
    "أدخل_عند", "نسخ", "فريد", "كلها", "بعضها", "عدّ", "موضع", "قص",
    "عكس_نص", "نام", "الآن", "اقرأ_ملف", "اكتب_ملف", "أضف_لملف",
    # ويب/DOM
    "عنصر", "أنشئ_عنصر", "انشئ_عنصر", "أضف_للصفحة", "عند", "جلب", "جلب_جيبسون", "أيقونة",
}

STDLIB_NAMES = {
    "رياضيات", "نصوص", "قوائم", "وقت", "تاريخ", "عشوائيات", "إحصاء",
    "نمط", "تشفير", "نظام", "جيبسون", "json", "ويب", "ملفات",
}

# خصائص DOM بأسماء عربية
DOM_ATTRS = {"نص": "textContent", "قيمة": "value", "صنف": "className",
             "معرف": "id", "رابط": "href", "مصدر": "src", "عنوان": "title",
             "تلميح": "placeholder", "نوع_الإدخال": "type"}

RUNTIME = r"""
// ===== ناتج مولّد تلقائياً من مصدر لغة الصاد — لا تحرّره يدوياً =====
const sad_display = (v) => {
  if (v === true) return "صحيح";
  if (v === false) return "خطأ";
  if (v === null || v === undefined) return "فارغ";
  if (Array.isArray(v)) return "[" + v.map(x => typeof x === "string" ? '"' + x + '"' : sad_display(x)).join("، ") + "]";
  if (typeof v === "object") {
    if (typeof HTMLElement !== "undefined" && v instanceof HTMLElement) return "<" + v.tagName.toLowerCase() + ">";
    const name = v.constructor && v.constructor.name;
    if (name && name !== "Object") return "<" + name + ">";
    return "{" + Object.entries(v).map(([k, x]) => '"' + k + '": ' + sad_display(x)).join("، ") + "}";
  }
  if (typeof v === "number" && Number.isInteger(v)) return String(v);
  return String(v);
};
const sad_truthy = (v) => !(v === false || v === null || v === undefined || v === 0 || v === "" ||
  (Array.isArray(v) && v.length === 0) ||
  (typeof v === "object" && v !== null && !(typeof HTMLElement !== "undefined" && v instanceof HTMLElement) &&
   Object.getPrototypeOf(v) === Object.prototype && Object.keys(v).length === 0));
const sad_add = (a, b) => {
  if (typeof a === "string" || typeof b === "string") return sad_display(a) + sad_display(b);
  if (Array.isArray(a) && Array.isArray(b)) return a.concat(b);
  return a + b;
};
const sad_mod = (a, b) => ((a % b) + b) % b;
const sad_index = (obj, i) => {
  if ((Array.isArray(obj) || typeof obj === "string") && typeof i === "number" && i < 0) i += obj.length;
  return obj[i];
};
const sad_set_index = (obj, i, v) => {
  if (Array.isArray(obj) && typeof i === "number" && i < 0) i += obj.length;
  obj[i] = v; return v;
};
const sad_type = (v) => v === null || v === undefined ? "فارغ"
  : typeof v === "boolean" ? "منطقي" : typeof v === "number" ? "رقم"
  : typeof v === "string" ? "نص" : Array.isArray(v) ? "قائمة"
  : typeof v === "function" ? "دالة"
  : (v.constructor && v.constructor.name !== "Object") ? v.constructor.name : "قاموس";
const sad_check = (v, type, line, name) => {
  const ok = type === "أي" ? true
    : type === "رقم" ? typeof v === "number"
    : type === "عدد" ? Number.isInteger(v)
    : type === "عشري" ? typeof v === "number" && !Number.isInteger(v)
    : type === "نص" ? typeof v === "string"
    : type === "منطقي" ? typeof v === "boolean"
    : type === "قائمة" ? Array.isArray(v)
    : type === "قاموس" ? (typeof v === "object" && v !== null && !Array.isArray(v))
    : type === "فارغ" ? (v === null || v === undefined)
    : sad_type(v) === type;
  if (!ok) throw new Error(`خطأ في السطر ${line}: نوع ${name} يجب أن يكون ${type}، لكنه ${sad_type(v)}`);
  return v;
};
const sad_b_اطبع = (...a) => {
  const text = a.map(sad_display).join(" ");
  if (typeof document !== "undefined" && document.getElementById("sad-output")) {
    const pre = document.getElementById("sad-output");
    pre.textContent += text + "\n";
  }
  console.log(text);
};
const sad_b_طول = (x) => x.length ?? Object.keys(x).length;
const sad_b_نص = sad_display;
const sad_b_رقم = (x) => { const s = String(x).replace(/[٠-٩]/g, d => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
  return s.includes(".") ? parseFloat(s) : parseInt(s, 10); };
const sad_b_نوع = sad_type;
const sad_b_أضف = (lst, x) => { lst.push(x); };
const sad_b_أدخل = (prompt = "") => typeof window !== "undefined" && window.prompt
  ? (window.prompt(String(prompt)) ?? "") : "";
const sad_b_ادخل = sad_b_أدخل;
const sad_b_مفاتيح = (d) => Object.keys(d);
const sad_b_قيم = (d) => Object.values(d);
const sad_b_يحتوي = (c, x) => Array.isArray(c) || typeof c === "string" ? c.includes(x) : x in c;
const sad_b_كبير = (s) => String(s).toUpperCase();
const sad_b_صغير = (s) => String(s).toLowerCase();
const sad_b_قسم = (s, sep) => sep === undefined ? String(s).split(/\s+/).filter(Boolean) : String(s).split(sep);
const sad_b_اجمع = (sep, lst) => lst.map(sad_display).join(String(sep));
const sad_b_استبدل = (s, a, b) => String(s).split(String(a)).join(String(b));
const sad_b_يبدأ_ب = (s, p) => String(s).startsWith(String(p));
const sad_b_ينتهي_ب = (s, p) => String(s).endsWith(String(p));
const sad_b_جذر = Math.sqrt, sad_b_مطلق = Math.abs, sad_b_تقريب = Math.round;
const sad_b_أرضية = Math.floor, sad_b_سقف = Math.ceil;
const sad_b_جيب = Math.sin, sad_b_جيب_تمام = Math.cos, sad_b_ظل = Math.tan;
const sad_b_لوغاريتم = Math.log, sad_b_عشوائي = Math.random;
const sad_b_رتب = (lst) => [...lst].sort((a, b) => a < b ? -1 : a > b ? 1 : 0);
const sad_b_اعكس = (lst) => [...lst].reverse();
const sad_b_مجموع = (lst) => lst.reduce((a, b) => a + b, 0);
const sad_b_أكبر = (lst) => Math.max(...lst);
const sad_b_أصغر = (lst) => Math.min(...lst);
const sad_b_مدى = (a, b) => { const [s, e] = b === undefined ? [0, a] : [a, b];
  return Array.from({length: Math.max(0, e - s)}, (_, i) => s + i); };
const sad_b_تأكد = (cond, message = "فشل التأكد") => { if (!sad_truthy(cond)) throw new Error(String(message)); return true; };
const sad_b_قالب = (tpl, data) => String(tpl).replace(/\{(\w+)\}/g, (_, k) => sad_display(data[k] ?? ""));
const sad_b_طبق = (fn, lst) => lst.map(fn);
const sad_b_صفّي = (fn, lst) => lst.filter(x => sad_truthy(fn(x)));
const sad_b_صفي = sad_b_صفّي;
const sad_b_اختزل = (fn, lst, start) => start === undefined ? lst.reduce(fn) : lst.reduce(fn, start);
const sad_b_متوسط = (lst) => sad_b_مجموع(lst) / lst.length;
const sad_b_وسيط = (lst) => { const s = sad_b_رتب(lst), m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const sad_b_احذف = (c, i) => { if (Array.isArray(c)) return c.splice(i < 0 ? i + c.length : i, 1)[0]; const v = c[i]; delete c[i]; return v; };
const sad_b_أدخل_عند = (lst, i, x) => { lst.splice(i, 0, x); };
const sad_b_نسخ = (x) => Array.isArray(x) ? [...x] : {...x};
const sad_b_فريد = (lst) => [...new Set(lst)];
const sad_b_كلها = (lst) => lst.every(sad_truthy);
const sad_b_بعضها = (lst) => lst.some(sad_truthy);
const sad_b_عدّ = (lst, x) => lst.filter(y => y === x).length;
const sad_b_موضع = (lst, x) => lst.indexOf(x);
const sad_b_قص = (s) => String(s).trim();
const sad_b_عكس_نص = (s) => [...String(s)].reverse().join("");
const sad_b_نام = (s) => new Promise(r => setTimeout(r, s * 1000));
const sad_b_الآن = () => Date.now() / 1000;
const sad_node_fs = () => {
  if (typeof process !== "undefined" && process.versions && process.versions.node) {
    return process.getBuiltinModule ? process.getBuiltinModule("fs") : null;
  }
  return null;
};
const sad_b_اقرأ_ملف = (path) => { const fs = sad_node_fs();
  if (!fs) throw new Error("قراءة الملفات متاحة في Node فقط");
  return fs.readFileSync(path, "utf-8"); };
const sad_b_اكتب_ملف = (path, text) => { const fs = sad_node_fs();
  if (!fs) throw new Error("كتابة الملفات متاحة في Node فقط");
  fs.writeFileSync(path, String(text), "utf-8"); };
const sad_b_أضف_لملف = (path, text) => { const fs = sad_node_fs();
  if (!fs) throw new Error("كتابة الملفات متاحة في Node فقط");
  fs.appendFileSync(path, String(text), "utf-8"); };
// DOM / ويب
const sad_b_عنصر = (id) => document.getElementById(id === "التطبيق" ? "app" : id);
const sad_tags = {"ترويسة":"header","تذييل":"footer","قسم":"section","جانبي":"aside","رئيسي":"main","تنقل":"nav","صندوق":"div","نص_مضمّن":"span","زر":"button","إدخال":"input","عنوان":"h2","عنوان٣":"h3","عنوان٤":"h4","فقرة":"p","بطاقة":"article","قوي":"strong","مشطوب":"s"};
const sad_b_أنشئ_عنصر = (tag, text) => { const el = document.createElement(sad_tags[tag] || tag);
  if (text !== undefined) el.textContent = sad_display(text); return el; };
const sad_b_انشئ_عنصر = sad_b_أنشئ_عنصر;
const sad_b_أضف_للصفحة = (el, parent) => {
  (parent || document.getElementById("app") || document.body).appendChild(el); return el; };
const sad_b_عند = (el, event, fn) => { el.addEventListener({"نقر":"click","كتابة":"input","تغيير":"change"}[event] || event, fn); return el; };
// أيقونات SVG مدمجة: أيقونة("قلب"، 28) ← عنصر جاهز للإضافة للصفحة
const sad_icons = {"منزل": "<path d=\"M3 11 12 3l9 8\"/><path d=\"M5 10v10h14V10\"/><path d=\"M10 20v-6h4v6\"/>", "بحث": "<circle cx=\"11\" cy=\"11\" r=\"7\"/><path d=\"m21 21-4.3-4.3\"/>", "قلب": "<path d=\"M12 20s-7-4.5-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.5-9 9-9 9Z\"/>", "نجمة": "<path d=\"m12 3 2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8l-5.4 2.9 1.1-6.1L3.2 9.4l6.1-.8Z\"/>", "برق": "<path d=\"M13 2 4 14h6l-1 8 9-12h-6Z\"/>", "كتاب": "<path d=\"M4 4a2 2 0 0 1 2-2h14v18H6a2 2 0 0 0-2 2Z\"/><path d=\"M4 20a2 2 0 0 1 2-2h14\"/>", "كود": "<path d=\"m8 7-5 5 5 5\"/><path d=\"m16 7 5 5-5 5\"/>", "ويب": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M3 12h18\"/><path d=\"M12 3a15 15 0 0 1 0 18 15 15 0 0 1 0-18Z\"/>", "قمر": "<path d=\"M20 14A8 8 0 1 1 10 4a6.5 6.5 0 0 0 10 10Z\"/>", "شمس": "<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M2 12h2M20 12h2M4.5 4.5l1.5 1.5M18 18l1.5 1.5M19.5 4.5 18 6M6 18l-1.5 1.5\"/>", "زائد": "<path d=\"M12 5v14M5 12h14\"/>", "صح": "<path d=\"m4 12.5 5 5L20 6.5\"/>", "سهم": "<path d=\"M19 12H5\"/><path d=\"m11 6-6 6 6 6\"/>", "مستخدم": "<circle cx=\"12\" cy=\"8\" r=\"4\"/><path d=\"M4 21a8 8 0 0 1 16 0\"/>", "ترس": "<circle cx=\"12\" cy=\"12\" r=\"3\"/><path d=\"M12 2v3M12 19v3M2 12h3M19 12h3M4.5 4.5l2 2M17.5 17.5l2 2M19.5 4.5l-2 2M6.5 17.5l-2 2\"/>", "بريد": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"m3 7 9 6 9-6\"/>", "موقع": "<path d=\"M12 21s-7-5.5-7-11a7 7 0 0 1 14 0c0 5.5-7 11-7 11Z\"/><circle cx=\"12\" cy=\"10\" r=\"2.5\"/>", "ساعة": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/>", "تقويم": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M3 10h18M8 3v4M16 3v4\"/>", "تحميل": "<path d=\"M12 3v12\"/><path d=\"m7 11 5 5 5-5\"/><path d=\"M4 21h16\"/>", "مشاركة": "<circle cx=\"6\" cy=\"12\" r=\"2.5\"/><circle cx=\"18\" cy=\"6\" r=\"2.5\"/><circle cx=\"18\" cy=\"18\" r=\"2.5\"/><path d=\"m8.2 10.8 7.6-3.6M8.2 13.2l7.6 3.6\"/>", "قفل": "<rect x=\"5\" y=\"11\" width=\"14\" height=\"10\" rx=\"2\"/><path d=\"M8 11V8a4 4 0 0 1 8 0v3\"/>", "صورة": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"16\" rx=\"2\"/><circle cx=\"9\" cy=\"10\" r=\"2\"/><path d=\"m4 19 5-5 3 3 3-3 5 5\"/>", "موسيقى": "<path d=\"M9 18V5l10-2v13\"/><circle cx=\"6.5\" cy=\"18\" r=\"2.5\"/><circle cx=\"16.5\" cy=\"16\" r=\"2.5\"/>", "لعبة": "<rect x=\"2\" y=\"7\" width=\"20\" height=\"11\" rx=\"5\"/><path d=\"M7 11v4M5 13h4\"/><circle cx=\"16\" cy=\"11.5\" r=\".6\"/><circle cx=\"18.5\" cy=\"14\" r=\".6\"/>", "مال": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 6v12M15 8.5c-.7-1-4.5-1.2-4.5 1 0 2.8 5 1.4 5 4 0 2.2-3.8 2-4.7.8\"/>", "نبض": "<path d=\"M3 12h4l2-6 4 12 2-6h6\"/>", "مكتبة": "<path d=\"M4 20V6a2 2 0 0 1 2-2h3v16Z\"/><path d=\"M11 20V4h4v16Z\"/><path d=\"m17 5 4 1-4 14-3-1Z\"/>", "شريحة": "<rect x=\"7\" y=\"7\" width=\"10\" height=\"10\" rx=\"2\"/><path d=\"M10 2v3M14 2v3M10 19v3M14 19v3M2 10h3M2 14h3M19 10h3M19 14h3\"/>", "صاد": "<path d=\"M5 17c4 2 10 2 14-1\"/><path d=\"M7 13c1-4 4-7 8-7 3 0 5 2 4 5-.8 2.5-4 3-7 2\"/>"};
const sad_b_أيقونة = (name, size = 24, color = "currentColor") => {
  const inner = sad_icons[name];
  if (!inner) throw new Error("أيقونة غير معروفة: " + name);
  const span = document.createElement("span");
  span.className = "sad-icon";
  span.setAttribute("aria-hidden", "true");
  span.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="${Number(size)}" height="${Number(size)}" viewBox="0 0 24 24" fill="none" stroke="${String(color).replace(/"/g, "")}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${inner}</svg>`;
  return span;
};
const sad_b_جلب = async (url) => { const r = await fetch(url); return await r.text(); };
const sad_b_جلب_جيبسون = async (url) => { const r = await fetch(url); return await r.json(); };
// المكتبة القياسية
const sad_std_رياضيات = {جذر: Math.sqrt, مطلق: Math.abs, تقريب: Math.round,
  أرضية: Math.floor, سقف: Math.ceil, جيب: Math.sin, جيب_تمام: Math.cos,
  ظل: Math.tan, لوغاريتم: Math.log, ط: Math.PI, هـ: Math.E,
  قاسم_مشترك: (a, b) => { a = Math.abs(a); b = Math.abs(b);
    while (b) { [a, b] = [b, a % b]; } return a; },
  عاملي: (n) => { let r = 1; for (let i = 2; i <= n; i++) r *= i; return r; }};
const sad_std_نصوص = {كبير: sad_b_كبير, صغير: sad_b_صغير, قسم: sad_b_قسم,
  اجمع: sad_b_اجمع, استبدل: sad_b_استبدل, قص: sad_b_قص, عكس: sad_b_عكس_نص,
  يبدأ_ب: sad_b_يبدأ_ب, ينتهي_ب: sad_b_ينتهي_ب};
const sad_std_قوائم = {رتب: sad_b_رتب, اعكس: sad_b_اعكس, مجموع: sad_b_مجموع,
  أكبر: sad_b_أكبر, أصغر: sad_b_أصغر, فريد: sad_b_فريد};
const sad_std_وقت = {الآن: sad_b_الآن, نام: sad_b_نام};
const sad_std_تاريخ = {اليوم: () => new Date().toISOString().slice(0, 10),
  الآن: () => new Date().toISOString().slice(0, 19)};
const sad_std_عشوائيات = {رقم: Math.random,
  عدد: (a, b) => a + Math.floor(Math.random() * (b - a + 1)),
  اختيار: (lst) => lst[Math.floor(Math.random() * lst.length)],
  خلط: (lst) => { const a = [...lst];
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]]; } return a; }};
const sad_std_إحصاء = {متوسط: sad_b_متوسط, وسيط: sad_b_وسيط, مجموع: sad_b_مجموع,
  انحراف: (lst) => { const m = sad_b_متوسط(lst);
    return Math.sqrt(sad_b_مجموع(lst.map(x => (x - m) ** 2)) / lst.length); }};
const sad_std_نمط = {بحث: (p, s) => { const m = String(s).match(new RegExp(p)); return m ? m[0] : null; },
  كل: (p, s) => String(s).match(new RegExp(p, "g")) || [],
  استبدل: (p, r, s) => String(s).replace(new RegExp(p, "g"), r),
  يطابق: (p, s) => new RegExp("^(?:" + p + ")$").test(String(s))};
const sad_std_تشفير = {
  ترميز64: (s) => btoa(unescape(encodeURIComponent(String(s)))),
  فك64: (s) => decodeURIComponent(escape(atob(String(s))))};
const sad_std_نظام = {بيئة: (name, d = null) =>
    (typeof process !== "undefined" && process.env && process.env[name]) ?? d,
  منصة: () => typeof navigator !== "undefined" ? navigator.platform : "node"};
const sad_std_جيبسون = {حلل: (s) => JSON.parse(s), نص: (o) => JSON.stringify(o)};
const sad_std_json = sad_std_جيبسون;
const sad_std_ويب = {اجلب: sad_b_جلب};
const sad_std_ملفات = {اقرأ: sad_b_اقرأ_ملف, اكتب: sad_b_اكتب_ملف, أضف: sad_b_أضف_لملف};
// ===== نهاية مكتبة التشغيل =====
"""


def sanitize(name: str) -> str:
    if name == "هذا":
        return "this"
    out = "".join(ch if (ch.isalnum() or ch in "_$") else "_" for ch in name)
    if not out or out[0].isdigit() or out in JS_KEYWORDS:
        out = "sad_" + out
    return out


class JsTranspiler:
    def __init__(self, base_dir=None):
        self.lines: list[str] = []
        self.base_dir = base_dir or os.getcwd()
        self._imported: set[str] = set()
        self.scopes: list[set[str]] = [set()]
        self.user_names: set[str] = set()
        self.module_classes: set[tuple[str, str]] = set()
        self.ret_types: list = []
        self.has_await = False

    def transpile(self, source: str) -> str:
        body = Parser(tokenize(source)).parse()
        self.class_names = {s[2] for s in body if s[0] == "class"}
        for stmt in body:
            if stmt[0] in ("func", "class"):
                self.user_names.add(stmt[2])
        self.block(body, 0)
        code = "\n".join(self.lines) + "\n"
        if self.has_await:
            code = "(async () => {\n" + code + "})();\n"
        return RUNTIME + "\n" + code

    def emit(self, indent, text):
        self.lines.append("  " * indent + text)

    def block(self, statements, indent):
        for stmt in statements:
            self.stmt(stmt, indent)

    def _is_local(self, name):
        return any(name in scope for scope in self.scopes)

    def stmt(self, stmt, indent):
        kind = stmt[0]
        if kind == "import":
            target = stmt[2]
            if target in STDLIB_NAMES:
                self.scopes[-1].add(target)
                self.emit(indent, f"const {sanitize(target)} = sad_std_{target};")
                return
            sad_path = find_sad_module(target, self.base_dir)
            if sad_path is not None:
                if sad_path in self._imported:
                    return
                self._imported.add(sad_path)
                with open(sad_path, encoding="utf-8") as fh:
                    body = Parser(tokenize(fh.read())).parse()
                for sub in body:
                    if sub[0] in ("func", "class"):
                        self.user_names.add(sub[2])
                    if sub[0] == "class":
                        self.class_names.add(sub[2])
                        self.module_classes.add((target, sub[2]))
                exports = sad_module_exports(body)
                self.scopes[-1].add(target)
                self.emit(indent, f"const {sanitize(target)} = (() => {{")
                saved = self.base_dir
                self.base_dir = os.path.dirname(sad_path)
                self.scopes.append(set())
                self.block(body, indent + 1)
                self.scopes.pop()
                self.base_dir = saved
                pairs = ", ".join(f"{sanitize(n)}: {sanitize(n)}" for n in exports)
                self.emit(indent + 1, f"return {{{pairs}}};")
                self.emit(indent, "})();")
                return
            path = target if os.path.isabs(target) else os.path.join(self.base_dir, target)
            if not os.path.exists(path) and not path.endswith(".sad"):
                path += ".sad"
            real = os.path.realpath(path)
            if real in self._imported:
                return
            self._imported.add(real)
            with open(real, encoding="utf-8") as fh:
                sub_body = Parser(tokenize(fh.read())).parse()
            for sub in sub_body:
                if sub[0] in ("func", "class"):
                    self.user_names.add(sub[2])
                if sub[0] == "class":
                    self.class_names.add(sub[2])
            saved = self.base_dir
            self.base_dir = os.path.dirname(real)
            self.block(sub_body, indent)
            self.base_dir = saved
        elif kind == "let":
            value = self.expr(stmt[3])
            if stmt[4]:
                value = f"sad_check({value}, {json.dumps(stmt[4], ensure_ascii=False)}, {stmt[1]}, {json.dumps(stmt[2], ensure_ascii=False)})"
            decl = "const" if stmt[5] else "let"
            self.scopes[-1].add(stmt[2])
            self.emit(indent, f"{decl} {sanitize(stmt[2])} = {value};")
        elif kind == "class":
            base = f" extends {sanitize(stmt[3])}" if stmt[3] else ""
            self.emit(indent, f"class {sanitize(stmt[2])}{base} {{")
            for method in stmt[4]:
                self.method(method, indent + 1, has_base=bool(stmt[3]))
            self.emit(indent, "}")
        elif kind == "greeting":
            reply = "وعليكم السلام ورحمة الله وبركاته" if stmt[2] else "وعليكم السلام"
            self.emit(indent, f"sad_b_اطبع({reply!r});".replace("'", '"'))
        elif kind == "throw":
            self.emit(indent, f"throw new Error(sad_display({self.expr(stmt[2])}));")
        elif kind == "assign":
            target = stmt[2]
            if target[0] == "index":
                self.emit(indent, f"sad_set_index({self.expr(target[2])}, {self.expr(target[3])}, {self.expr(stmt[3])});")
            else:
                self.emit(indent, f"{self.expr(target)} = {self.expr(stmt[3])};")
        elif kind == "expr":
            self.emit(indent, f"{self.expr(stmt[2])};")
        elif kind == "if":
            self.emit(indent, f"if (sad_truthy({self.expr(stmt[2])})) {{")
            self.scopes.append(set()); self.block(stmt[3], indent + 1); self.scopes.pop()
            if stmt[4]:
                self.emit(indent, "} else {")
                self.scopes.append(set()); self.block(stmt[4], indent + 1); self.scopes.pop()
            self.emit(indent, "}")
        elif kind == "while":
            self.emit(indent, f"while (sad_truthy({self.expr(stmt[2])})) {{")
            self.scopes.append(set()); self.block(stmt[3], indent + 1); self.scopes.pop()
            self.emit(indent, "}")
        elif kind == "for":
            var = sanitize(stmt[2])
            self.emit(indent, "{")
            self.emit(indent + 1, f"const _بداية = {self.expr(stmt[3])}, _نهاية = {self.expr(stmt[4])}, _خطوة = {self.expr(stmt[5])};")
            self.emit(indent + 1, f"for (let {var} = _بداية; _خطوة > 0 ? {var} <= _نهاية : {var} >= _نهاية; {var} += _خطوة) {{")
            self.scopes.append({stmt[2]}); self.block(stmt[6], indent + 2); self.scopes.pop()
            self.emit(indent + 1, "}")
            self.emit(indent, "}")
        elif kind == "foreach":
            var = sanitize(stmt[2])
            self.emit(indent, f"for (const {var} of sad_iter({self.expr(stmt[3])})) {{")
            self.scopes.append({stmt[2]}); self.block(stmt[4], indent + 1); self.scopes.pop()
            self.emit(indent, "}")
        elif kind == "try":
            self.emit(indent, "try {")
            self.scopes.append(set()); self.block(stmt[2], indent + 1); self.scopes.pop()
            if stmt[4]:
                self.emit(indent, "} catch (_خطأ_داخلي) {")
                self.scopes.append({stmt[3]})
                self.emit(indent + 1, f"let {sanitize(stmt[3])} = _خطأ_داخلي instanceof Error ? _خطأ_داخلي.message : _خطأ_داخلي;")
                self.block(stmt[4], indent + 1)
                self.scopes.pop()
            if stmt[5]:
                self.emit(indent, "} finally {")
                self.scopes.append(set()); self.block(stmt[5], indent + 1); self.scopes.pop()
            self.emit(indent, "}")
        elif kind == "func":
            self.function(stmt, indent)
        elif kind == "return":
            value = self.expr(stmt[2]) if stmt[2] else "null"
            ret = self.ret_types[-1] if self.ret_types else None
            if ret:
                value = f"sad_check({value}, {json.dumps(ret, ensure_ascii=False)}, {stmt[1]}, 'النتيجة')"
            self.emit(indent, f"return {value};")
        elif kind in ("break", "continue"):
            self.emit(indent, f"{kind};")
        else:
            raise SadError(f"غير مدعوم في JavaScript: {kind}", stmt[1])

    def function(self, stmt, indent, name=None, params=None, is_method=False, has_base=False):
        params = stmt[3] if params is None else params
        param_names = [p for p, _ in params if p != "هذا"]
        prefix = "async " if stmt[6] else ""
        if is_method:
            header = f"{prefix}{sanitize(name)}({', '.join(sanitize(p) for p in param_names)}) {{"
        else:
            header = f"{prefix}function {sanitize(name or stmt[2])}({', '.join(sanitize(p) for p in param_names)}) {{"
        self.emit(indent, header)
        self.scopes.append(set(param_names))
        if is_method and name == "constructor" and has_base:
            self.emit(indent + 1, "super(...arguments);")
        for pname, ptype in params:
            if ptype and pname != "هذا":
                self.emit(indent + 1, f"sad_check({sanitize(pname)}, {json.dumps(ptype, ensure_ascii=False)}, {stmt[1]}, {json.dumps(pname, ensure_ascii=False)});")
        self.ret_types.append(stmt[5])
        self.block(stmt[4], indent + 1)
        self.ret_types.pop()
        self.scopes.pop()
        self.emit(indent, "}")

    def method(self, stmt, indent, has_base=False):
        name = "constructor" if stmt[2] in ("إنشاء", "انشاء") else stmt[2]
        self.function(stmt, indent, name=name, is_method=True, has_base=has_base)

    def expr(self, expr) -> str:
        kind = expr[0]
        if kind == "lit":
            v = expr[2]
            if v is True:
                return "true"
            if v is False:
                return "false"
            if v is None:
                return "null"
            return json.dumps(v, ensure_ascii=False)
        if kind == "var":
            name = expr[2]
            if name == "هذا":
                return "this"
            if name == "ط" and not self._is_local(name):
                return "Math.PI"
            if name in BUILTINS and name not in self.user_names and not self._is_local(name):
                return f"sad_b_{name}"
            return sanitize(name)
        if kind == "attr":
            attr = DOM_ATTRS.get(expr[3], expr[3])
            return f"{self.expr(expr[2])}.{sanitize(attr) if attr not in DOM_ATTRS.values() else attr}"
        if kind == "await":
            self.has_await = True
            return f"(await {self.expr(expr[2])})"
        if kind == "list":
            return "[" + ", ".join(self.expr(x) for x in expr[2]) + "]"
        if kind == "dict":
            pairs = ", ".join(
                f"{self.expr(k) if k[0] != 'lit' or not isinstance(k[2], str) else json.dumps(k[2], ensure_ascii=False)}: {self.expr(v)}"
                if k[0] == "lit" and isinstance(k[2], str)
                else f"[{self.expr(k)}]: {self.expr(v)}"
                for k, v in expr[2])
            return "({" + pairs + "})"
        if kind == "not":
            return f"(!sad_truthy({self.expr(expr[2])}))"
        if kind == "neg":
            return f"(-{self.expr(expr[2])})"
        if kind == "and":
            left = self.expr(expr[2])
            return f"(sad_truthy({left}) ? {self.expr(expr[3])} : {left})"
        if kind == "or":
            left = self.expr(expr[2])
            return f"(sad_truthy({left}) ? {left} : {self.expr(expr[3])})"
        if kind == "index":
            return f"sad_index({self.expr(expr[2])}, {self.expr(expr[3])})"
        if kind == "call":
            callee = expr[2]
            args = ", ".join(self.expr(a) for a in expr[3])
            if callee[0] == "attr" and callee[2][0] == "var" and \
                    (callee[2][2], callee[3]) in getattr(self, "module_classes", set()):
                return f"new {self.expr(callee)}({args})"
            if callee[0] == "var" and callee[2] in self.user_names:
                # صنف؟ نميّز: الأصناف تُستدعى بـ new في JS
                if callee[2] in getattr(self, "class_names", set()):
                    return f"new {sanitize(callee[2])}({args})"
            return f"{self.expr(callee)}({args})"
        if kind == "bin":
            op = expr[2]
            left, right = self.expr(expr[3]), self.expr(expr[4])
            if op == "+":
                return f"sad_add({left}, {right})"
            if op == "%":
                return f"sad_mod({left}, {right})"
            if op == "==":
                return f"({left} === {right})"
            if op == "!=":
                return f"({left} !== {right})"
            return f"({left} {op} {right})"
        raise SadError(f"تعبير غير مدعوم في JavaScript: {kind}", expr[1])


# sad_iter يُضاف للمكتبة: قواميس تُمرَّر بمفاتيحها مثل Python
RUNTIME += """
const sad_iter = (v) => {
  if (typeof v === "string" || Array.isArray(v)) return v;
  if (v && typeof v === "object") return Object.keys(v);
  throw new Error("لا يمكن المرور على هذه القيمة");
};
"""


def transpile_js(source: str, base_dir=None) -> str:
    """يحوّل كود الصاد إلى JavaScript كامل مع مكتبة التشغيل."""
    return JsTranspiler(base_dir=base_dir).transpile(source)


DEFAULT_CSS = """
:root { color-scheme: light dark; }
body { font-family: system-ui, "Segoe UI", Tahoma, Arial, sans-serif;
  margin: 0; padding: 2rem 1rem; line-height: 1.8; }
main { max-width: 760px; margin: 0 auto; }
h1 { font-size: 2rem; }
button { font: inherit; padding: .5rem 1.25rem; border-radius: .5rem;
  border: 1px solid #8886; cursor: pointer; }
input, textarea, select { font: inherit; padding: .5rem; border-radius: .5rem;
  border: 1px solid #8886; }
#sad-output { background: #8881; padding: 1rem; border-radius: .5rem;
  white-space: pre-wrap; direction: rtl; }
.card { border: 1px solid #8884; border-radius: .75rem; padding: 1rem;
  margin: .75rem 0; }
""".strip()


def generate_html(source: str, title: str = "لغة الصاد", css: str | None = None,
                  base_dir=None, body_html: str = "", favicon: str = "favicon.svg") -> str:
    """صفحة HTML عربية RTL كاملة تشغّل كود الصاد في المتصفح."""
    js = transpile_js(source, base_dir=base_dir)
    style = DEFAULT_CSS if css is None else css
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" type="image/svg+xml" href="{html.escape(favicon, quote=True)}">
<style>
{style}
</style>
</head>
<body>
<main>
<h1>{html.escape(title)}</h1>
<div id="app"></div>
{body_html}
<pre id="sad-output"></pre>
</main>
<script type="module">
{js}
</script>
</body>
</html>
"""


class Raw(str):
    """HTML موثوق يُدرج كما هو داخل element (بدون تهريب)."""


def element(tag: str, *children, **attrs) -> Raw:
    """بناء عنصر HTML من Python مع تهريب النصوص والخصائص.

    النصوص العادية تُهرَّب دائماً؛ العناصر المتداخلة من element نفسها
    (Raw) تُدرج كما هي.
    """
    attr_text = "".join(
        f' {name.rstrip("_")}="{html.escape(str(value), quote=True)}"'
        for name, value in attrs.items() if value is not None)
    inner = "".join(
        str(child) if isinstance(child, Raw) else html.escape(str(child))
        for child in children)
    if tag in ("br", "hr", "img", "input", "meta", "link"):
        return Raw(f"<{tag}{attr_text}>")
    return Raw(f"<{tag}{attr_text}>{inner}</{tag}>")
