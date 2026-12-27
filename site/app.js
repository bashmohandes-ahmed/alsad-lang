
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

const sad_iter = (v) => {
  if (typeof v === "string" || Array.isArray(v)) return v;
  if (v && typeof v === "object") return Object.keys(v);
  throw new Error("لا يمكن المرور على هذه القيمة");
};

sad_b_اطبع("وعليكم السلام");
let التطبيق = sad_b_عنصر("app");
function اصنع(وسم, نص, اسم_الصنف) {
  let عنصر_جديد = sad_b_أنشئ_عنصر(وسم, نص);
  عنصر_جديد.className = اسم_الصنف;
  return عنصر_جديد;
}
function أضف(الأب, الابن) {
  sad_b_أضف_للصفحة(الابن, الأب);
  return الابن;
}
let التنقل = أضف(التطبيق, اصنع("nav", "", "nav"));
let الشعار = أضف(التنقل, اصنع("span", "", "logo"));
أضف(الشعار, sad_b_أيقونة("صاد", 26));
أضف(الشعار, اصنع("span", "لغة الصاد", ""));
let روابط = أضف(التنقل, اصنع("div", "", "nav-links"));
for (const رابط of sad_iter(["المميزات", "جرّب بنفسك", "الكود", "المكتبات"])) {
  let عنصر_رابط = أضف(روابط, اصنع("a", رابط, "nav-link"));
  عنصر_رابط.href = "#";
}
let زر_المظهر = أضف(التنقل, اصنع("button", "", "theme-btn"));
أضف(زر_المظهر, sad_b_أيقونة("قمر", 18));
أضف(زر_المظهر, اصنع("span", "الوضع الليلي", ""));
let ليلي = false;
function بد_ل_المظهر(حدث) {
  ليلي = (!sad_truthy(ليلي));
  if (sad_truthy(ليلي)) {
    التطبيق.className = "dark";
  } else {
    التطبيق.className = "";
  }
}
sad_b_عند(زر_المظهر, "click", بد_ل_المظهر);
let الواجهة = أضف(التطبيق, اصنع("header", "", "hero"));
let الشارة = أضف(الواجهة, اصنع("div", "", "hero-badge"));
أضف(الشارة, sad_b_أيقونة("صاد", 52));
أضف(الواجهة, اصنع("h2", "برمج بلغتك العربية", "hero-title"));
أضف(الواجهة, اصنع("p", "لغة الصاد: لغة برمجة عربية سهلة وقوية — ويب، تطبيقات، خوارزميات، ومترجم أصلي بسرعة تقارب C++، ومكتبات مكتوبة بالصاد نفسها.", "hero-sub"));
let أزرار = أضف(الواجهة, اصنع("div", "", "hero-actions"));
أضف(أزرار, اصنع("a", "ابدأ الآن", "btn btn-primary")).href = "https://github.com/bashmohandes-ahmed/alsad-lang";
أضف(أزرار, اصنع("a", "شاهد الكود", "btn btn-ghost")).href = "https://github.com/bashmohandes-ahmed/alsad-lang";
let الإحصائيات = أضف(الواجهة, اصنع("div", "", "stats"));
for (const إحصائية of sad_iter([["72", "مكتبة بالصاد"], ["5", "أوضاع تنفيذ"], ["٣٢×", "أسرع في القياس"], ["100%", "عربي"]])) {
  let بطاقة = أضف(الإحصائيات, اصنع("div", "", "stat"));
  أضف(بطاقة, اصنع("strong", sad_index(إحصائية, 0), "stat-num"));
  أضف(بطاقة, اصنع("span", sad_index(إحصائية, 1), "stat-label"));
}
let قسم_المميزات = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_المميزات, اصنع("h3", "لماذا لغة الصاد؟", "section-title"));
let شبكة = أضف(قسم_المميزات, اصنع("div", "", "grid"));
let المميزات = [["سهلة بالعربية", "كلمات مفتاحية عربية وأرقام عربية ورسائل خطأ بالعربية مع رقم السطر.", "c1", "كتاب"], ["سريعة جداً", "مترجم أصلي سريع مع تذكير تلقائي وتحويل الاستدعاء الذيلي إلى حلقة.", "c2", "برق"], ["ويب كامل", "واجهات وألوان وتفاعل وخادم ويب — كلها من كود صاد واحد.", "c3", "ويب"], ["مترجمها الخاص", "بايت‌كود وآلة افتراضية وملفات .sadbc قابلة للتوزيع والتحقق.", "c4", "شريحة"], ["أصناف ووراثة", "برمجة كائنية كاملة مع تعدد أشكال وأنواع معلنة وفاحص ثابت.", "c5", "مستخدم"], ["73 مكتبة", "هياكل بيانات وخوارزميات وعلوم ومال وألعاب وأيقونات — مكتوبة بلغة الصاد نفسها.", "c6", "مكتبة"]];
for (const ميزة of sad_iter(المميزات)) {
  let بطاقة = أضف(شبكة, اصنع("article", "", sad_add("card ", sad_index(ميزة, 2))));
  let حامل_الأيقونة = أضف(بطاقة, اصنع("div", "", "card-icon"));
  أضف(حامل_الأيقونة, sad_b_أيقونة(sad_index(ميزة, 3), 30));
  أضف(بطاقة, اصنع("h4", sad_index(ميزة, 0), "card-title"));
  أضف(بطاقة, اصنع("p", sad_index(ميزة, 1), "card-text"));
}
let قسم_التجربة = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_التجربة, اصنع("h3", "جرّب بنفسك — هذا القسم يعمل بكود صاد", "section-title"));
let لوحة = أضف(قسم_التجربة, اصنع("div", "", "panel"));
let العدد = 0;
let عرض_العدد = أضف(لوحة, اصنع("p", "العدد: 0", "counter"));
let صف_الأزرار = أضف(لوحة, اصنع("div", "", "row"));
let زر_زيادة = أضف(صف_الأزرار, اصنع("button", "زِد واحداً", "btn btn-primary"));
let زر_تصفير = أضف(صف_الأزرار, اصنع("button", "صفّر", "btn btn-ghost"));
function زد(حدث) {
  العدد = sad_add(العدد, 1);
  عرض_العدد.textContent = sad_add("العدد: ", العدد);
}
function صف_ر(حدث) {
  العدد = 0;
  عرض_العدد.textContent = "العدد: 0";
}
sad_b_عند(زر_زيادة, "click", زد);
sad_b_عند(زر_تصفير, "click", صف_ر);
function فيبوناتشي(ن) {
  if (sad_truthy((ن < 2))) {
    return ن;
  }
  return sad_add(فيبوناتشي((ن - 1)), فيبوناتشي((ن - 2)));
}
let صف_فيب = أضف(لوحة, اصنع("div", "", "row"));
let إدخال_فيب = أضف(صف_فيب, اصنع("input", "", "input"));
إدخال_فيب.placeholder = "اكتب رقماً مثل 15";
إدخال_فيب.type = "number";
let زر_فيب = أضف(صف_فيب, اصنع("button", "احسب فيبوناتشي", "btn btn-primary"));
let نتيجة_فيب = أضف(لوحة, اصنع("p", "", "result"));
function احسب(حدث) {
  let ن = sad_b_رقم(إدخال_فيب.value);
  if (sad_truthy((sad_truthy((ن < 0)) ? (ن < 0) : (ن > 30)))) {
    نتيجة_فيب.textContent = "اختر رقماً بين 0 و30";
  } else {
    نتيجة_فيب.textContent = sad_add(sad_add(sad_add("فيبوناتشي(", ن), ") = "), فيبوناتشي(ن));
  }
}
sad_b_عند(زر_فيب, "click", احسب);
let قسم_الكود = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_الكود, اصنع("h3", "الكود بهذه السهولة", "section-title"));
أضف(قسم_الكود, اصنع("pre", "السلام عليكم\nعرّف الاسم = \"أحمد\"\nاطبع(\"أهلاً بالعالم يا \" + الاسم)\n\nكرر i من 1 إلى 5 {\n    اطبع(i، i * i)\n}", "code"));
let قسم_الأيقونات = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_الأيقونات, اصنع("h3", "أيقونات مدمجة في اللغة — أيقونة(\"قلب\")", "section-title"));
let معرض = أضف(قسم_الأيقونات, اصنع("div", "", "icon-gallery"));
for (const اسم_أيقونة of sad_iter(["منزل", "بحث", "قلب", "نجمة", "برق", "كتاب", "كود", "ويب", "قمر", "شمس", "صح", "مستخدم", "ترس", "بريد", "موقع", "ساعة", "تقويم", "تحميل", "مشاركة", "قفل", "صورة", "موسيقى", "لعبة", "مال", "نبض", "مكتبة", "شريحة", "صاد"])) {
  let خلية = أضف(معرض, اصنع("div", "", "icon-cell"));
  أضف(خلية, sad_b_أيقونة(اسم_أيقونة, 30));
  أضف(خلية, اصنع("span", اسم_أيقونة, "icon-name"));
}
let قسم_المكتبات = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_المكتبات, اصنع("h3", "مكتبات مكتوبة بالصاد نفسها", "section-title"));
let وسوم = أضف(قسم_المكتبات, اصنع("div", "", "tags"));
for (const مكتبة of sad_iter(["هياكل_بيانات", "خوارزميات", "تعلم_آلة", "فيزياء", "مال", "ألعاب", "شبكات_عصبية", "عربية", "ألوان", "صفحات", "أيقونات"])) {
  أضف(وسوم, اصنع("span", مكتبة, "tag"));
}
let التذييل = أضف(التطبيق, اصنع("footer", "", "footer"));
أضف(التذييل, اصنع("p", "لغة الصاد © 2026 أحمد فرج — كل الحقوق محفوظة. هذا الموقع مكتوب ومولّد بلغة الصاد نفسها.", "footer-text"));
sad_b_اطبع("مرحباً بك في موقع لغة الصاد!");
