
// ===== مكتبة تشغيل لغة الصاد (JavaScript) =====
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
const sad_b_احذف = (lst, i) => lst.splice(i < 0 ? i + lst.length : i, 1)[0];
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
const sad_b_عنصر = (id) => document.getElementById(id);
const sad_b_أنشئ_عنصر = (tag, text) => { const el = document.createElement(tag);
  if (text !== undefined) el.textContent = sad_display(text); return el; };
const sad_b_انشئ_عنصر = sad_b_أنشئ_عنصر;
const sad_b_أضف_للصفحة = (el, parent) => {
  (parent || document.getElementById("app") || document.body).appendChild(el); return el; };
const sad_b_عند = (el, event, fn) => { el.addEventListener(event, fn); return el; };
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
أضف(التنقل, اصنع("span", "ص  لغة الصاد", "logo"));
let روابط = أضف(التنقل, اصنع("div", "", "nav-links"));
for (const رابط of sad_iter(["المميزات", "جرّب بنفسك", "الكود", "المكتبات"])) {
  let عنصر_رابط = أضف(روابط, اصنع("a", رابط, "nav-link"));
  عنصر_رابط.href = "#";
}
let زر_المظهر = أضف(التنقل, اصنع("button", "الوضع الليلي", "theme-btn"));
let ليلي = false;
function بد_ل_المظهر(حدث) {
  ليلي = (!sad_truthy(ليلي));
  if (sad_truthy(ليلي)) {
    التطبيق.className = "dark";
    زر_المظهر.textContent = "الوضع النهاري";
  } else {
    التطبيق.className = "";
    زر_المظهر.textContent = "الوضع الليلي";
  }
}
sad_b_عند(زر_المظهر, "click", بد_ل_المظهر);
let الواجهة = أضف(التطبيق, اصنع("header", "", "hero"));
أضف(الواجهة, اصنع("div", "ص", "hero-badge"));
أضف(الواجهة, اصنع("h2", "برمج بلغتك العربية", "hero-title"));
أضف(الواجهة, اصنع("p", "لغة الصاد: لغة برمجة عربية سهلة وقوية — ويب، تطبيقات، خوارزميات، ومترجم أصلي بسرعة تقارب C++، ومكتبات مكتوبة بالصاد نفسها.", "hero-sub"));
let أزرار = أضف(الواجهة, اصنع("div", "", "hero-actions"));
أضف(أزرار, اصنع("a", "ابدأ الآن", "btn btn-primary")).href = "https://github.com/bashmohandes-ahmed/alsad-lang";
أضف(أزرار, اصنع("a", "شاهد الكود", "btn btn-ghost")).href = "https://github.com/bashmohandes-ahmed/alsad-lang";
let الإحصائيات = أضف(الواجهة, اصنع("div", "", "stats"));
for (const إحصائية of sad_iter([["71", "مكتبة بالصاد"], ["5", "أوضاع تنفيذ"], ["32×", "أسرع من Python"], ["100%", "عربي"]])) {
  let بطاقة = أضف(الإحصائيات, اصنع("div", "", "stat"));
  أضف(بطاقة, اصنع("strong", sad_index(إحصائية, 0), "stat-num"));
  أضف(بطاقة, اصنع("span", sad_index(إحصائية, 1), "stat-label"));
}
let قسم_المميزات = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_المميزات, اصنع("h3", "لماذا لغة الصاد؟", "section-title"));
let شبكة = أضف(قسم_المميزات, اصنع("div", "", "grid"));
let المميزات = [["سهلة بالعربية", "كلمات مفتاحية عربية وأرقام عربية ورسائل خطأ بالعربية مع رقم السطر.", "c1"], ["سريعة جداً", "مترجم أصلي إلى C++ مع تذكير تلقائي وتحويل الاستدعاء الذيلي إلى حلقة.", "c2"], ["ويب كامل", "واجهات HTML وCSS وتفاعل JavaScript وخادم ويب — كلها من كود صاد واحد.", "c3"], ["مترجمها الخاص", "بايت‌كود وآلة افتراضية وملفات .sadbc قابلة للتوزيع والتحقق.", "c4"], ["أصناف ووراثة", "برمجة كائنية كاملة مع تعدد أشكال وأنواع معلنة وفاحص ثابت.", "c5"], ["71 مكتبة", "هياكل بيانات وخوارزميات وعلوم ومال وألعاب — مكتوبة بلغة الصاد نفسها.", "c6"]];
for (const ميزة of sad_iter(المميزات)) {
  let بطاقة = أضف(شبكة, اصنع("article", "", sad_add("card ", sad_index(ميزة, 2))));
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
let قسم_المكتبات = أضف(التطبيق, اصنع("section", "", "section"));
أضف(قسم_المكتبات, اصنع("h3", "مكتبات مكتوبة بالصاد نفسها", "section-title"));
let وسوم = أضف(قسم_المكتبات, اصنع("div", "", "tags"));
for (const مكتبة of sad_iter(["هياكل_بيانات", "خوارزميات", "تعلم_آلة", "فيزياء", "مال", "ألعاب", "شبكات_عصبية", "عربية", "ألوان", "صفحات"])) {
  أضف(وسوم, اصنع("span", مكتبة, "tag"));
}
let التذييل = أضف(التطبيق, اصنع("footer", "", "footer"));
أضف(التذييل, اصنع("p", "لغة الصاد © 2026 أحمد فرج — كل الحقوق محفوظة. هذا الموقع مكتوب ومولّد بلغة الصاد نفسها.", "footer-text"));
sad_b_اطبع("مرحباً بك في موقع لغة الصاد!");
