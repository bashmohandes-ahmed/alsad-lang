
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
let التطبيق = sad_b_عنصر("التطبيق");
let المنتجات = [({"معرف": 1, "اسم": "سماعات لاسلكية برو", "قسم": "إلكترونيات", "سعر": 1299, "قديم": 1899, "تقييم": 4.8, "رمز": "🎧", "وصف": "عزل ضوضاء وبطارية 40 ساعة"}), ({"معرف": 2, "اسم": "ساعة ذكية رياضية", "قسم": "إلكترونيات", "سعر": 2199, "قديم": 2999, "تقييم": 4.7, "رمز": "⌚", "وصف": "قياس نبض ونوم ومقاومة ماء"}), ({"معرف": 3, "اسم": "حقيبة ظهر عصرية", "قسم": "أزياء", "سعر": 649, "قديم": 899, "تقييم": 4.6, "رمز": "🎒", "وصف": "جيب لابتوب وخامة مقاومة للماء"}), ({"معرف": 4, "اسم": "حذاء جري خفيف", "قسم": "أزياء", "سعر": 999, "قديم": 1499, "تقييم": 4.9, "رمز": "👟", "وصف": "نعل مريح للجري اليومي"}), ({"معرف": 5, "اسم": "ماكينة قهوة منزلية", "قسم": "المنزل", "سعر": 3499, "قديم": 4499, "تقييم": 4.8, "رمز": "☕", "وصف": "إسبريسو وكابتشينو في دقيقة"}), ({"معرف": 6, "اسم": "مصباح مكتب ذكي", "قسم": "المنزل", "سعر": 399, "قديم": 599, "تقييم": 4.5, "رمز": "💡", "وصف": "إضاءة قابلة للتعديل وشحن سريع"}), ({"معرف": 7, "اسم": "كتاب تعلم البرمجة بالعربية", "قسم": "كتب", "سعر": 249, "قديم": 349, "تقييم": 5.0, "رمز": "📚", "وصف": "من الصفر حتى بناء المشاريع"}), ({"معرف": 8, "اسم": "لوحة مفاتيح ميكانيكية", "قسم": "إلكترونيات", "سعر": 1599, "قديم": 2099, "تقييم": 4.7, "رمز": "⌨️", "وصف": "مفاتيح سريعة وإضاءة ملونة"}), ({"معرف": 9, "اسم": "كرسي مكتب مريح", "قسم": "المنزل", "سعر": 4999, "قديم": 6999, "تقييم": 4.6, "رمز": "🪑", "وصف": "دعم ظهر قابل للتعديل"}), ({"معرف": 10, "اسم": "نظارة شمسية كلاسيك", "قسم": "أزياء", "سعر": 449, "قديم": 699, "تقييم": 4.4, "رمز": "🕶️", "وصف": "حماية كاملة من الشمس"}), ({"معرف": 11, "اسم": "رواية مغامرات عربية", "قسم": "كتب", "سعر": 179, "قديم": 249, "تقييم": 4.9, "رمز": "📖", "وصف": "قصة مشوقة من أول صفحة"}), ({"معرف": 12, "اسم": "خلاط مطبخ قوي", "قسم": "المنزل", "سعر": 1899, "قديم": 2599, "تقييم": 4.7, "رمز": "🥤", "وصف": "محرك قوي ووعاء زجاجي"})];
let السلة = ({});
let المفضلة = ({});
let القسم_الحالي = "الكل";
let كلمة_البحث = "";
let خصم = 0;
function اصنع(وسم, نص, اسم_الصنف) {
  let جديد = sad_b_أنشئ_عنصر(وسم, نص);
  جديد.className = اسم_الصنف;
  return جديد;
}
function أضف(الأب, الابن) {
  sad_b_أضف_للصفحة(الابن, الأب);
  return الابن;
}
function منتج_بالمعرف(معرف) {
  for (const منتج of sad_iter(المنتجات)) {
    if (sad_truthy((sad_index(منتج, "معرف") === معرف))) {
      return منتج;
    }
  }
  return null;
}
function عدد_السلة() {
  let مجموع_العدد = 0;
  for (const معرف of sad_iter(sad_b_مفاتيح(السلة))) {
    مجموع_العدد = sad_add(مجموع_العدد, sad_index(السلة, معرف));
  }
  return مجموع_العدد;
}
function إجمالي_السلة() {
  let الإجمالي = 0;
  for (const معرف of sad_iter(sad_b_مفاتيح(السلة))) {
    الإجمالي = sad_add(الإجمالي, (sad_index(منتج_بالمعرف(sad_b_رقم(معرف)), "سعر") * sad_index(السلة, معرف)));
  }
  return الإجمالي;
}
let الترويسة = أضف(التطبيق, اصنع("ترويسة", "", "ترويسة"));
let الشعار = أضف(الترويسة, اصنع("صندوق", "", "شعار"));
أضف(الشعار, sad_b_أيقونة("صاد", 30));
أضف(الشعار, اصنع("نص_مضمّن", "سوق الصاد", ""));
let صندوق_البحث = أضف(الترويسة, اصنع("صندوق", "", "بحث"));
let إدخال_البحث = أضف(صندوق_البحث, اصنع("كتابة", "", "حقل-بحث"));
إدخال_البحث.placeholder = "ابحث عن منتج...";
let زر_البحث = أضف(صندوق_البحث, اصنع("زر", "بحث", "زر-بحث"));
let زر_السلة = أضف(الترويسة, اصنع("زر", "🛒 السلة (0)", "زر-سلة"));
let شريط = أضف(التطبيق, اصنع("صندوق", "شحن مجاني للطلبات فوق 500 جنيه • خصم 10% بكود صاد١٠ • دفع عند الاستلام", "شريط"));
let أقسام = أضف(التطبيق, اصنع("تنقل", "", "أقسام"));
let المحتوى = أضف(التطبيق, اصنع("رئيسي", "", "تخطيط"));
let قسم_المنتجات = أضف(المحتوى, اصنع("قسم", "", "منتجات"));
أضف(قسم_المنتجات, اصنع("عنوان", "تسوق أفضل المنتجات", "عنوان-قسم"));
let شبكة = أضف(قسم_المنتجات, اصنع("صندوق", "", "شبكة"));
let رسالة = أضف(قسم_المنتجات, اصنع("فقرة", "", "رسالة"));
let لوحة_السلة = أضف(المحتوى, اصنع("جانبي", "", "سلة"));
أضف(لوحة_السلة, اصنع("عنوان٣", "سلة التسوق", "عنوان-سلة"));
let عناصر_السلة = أضف(لوحة_السلة, اصنع("صندوق", "", "عناصر-سلة"));
let ملخص = أضف(لوحة_السلة, اصنع("صندوق", "", "ملخص"));
let إدخال_الكود = أضف(لوحة_السلة, اصنع("كتابة", "", "كتابة"));
إدخال_الكود.placeholder = "كود الخصم";
let زر_الكود = أضف(لوحة_السلة, اصنع("زر", "تطبيق الكود", "زر-خفيف"));
أضف(لوحة_السلة, اصنع("عنوان٤", "إتمام الشراء", "عنوان-شراء"));
let إدخال_الاسم = أضف(لوحة_السلة, اصنع("كتابة", "", "كتابة"));
إدخال_الاسم.placeholder = "الاسم بالكامل";
let إدخال_الهاتف = أضف(لوحة_السلة, اصنع("كتابة", "", "كتابة"));
إدخال_الهاتف.placeholder = "رقم الهاتف";
let إدخال_العنوان = أضف(لوحة_السلة, اصنع("كتابة", "", "كتابة"));
إدخال_العنوان.placeholder = "العنوان";
let زر_الطلب = أضف(لوحة_السلة, اصنع("زر", "تأكيد الطلب — دفع عند الاستلام", "زر-أساسي"));
let نتيجة_الطلب = أضف(لوحة_السلة, اصنع("فقرة", "", "نتيجة-طلب"));
function حد_ث_السلة() {
  زر_السلة.textContent = sad_add(sad_add("🛒 السلة (", عدد_السلة()), ")");
  عناصر_السلة.textContent = "";
  if (sad_truthy((عدد_السلة() === 0))) {
    أضف(عناصر_السلة, اصنع("فقرة", "سلتك فارغة، ابدأ التسوق!", "فارغ"));
  }
  for (const معرف_نصي of sad_iter(sad_b_مفاتيح(السلة))) {
    let منتج = منتج_بالمعرف(sad_b_رقم(معرف_نصي));
    let صف = أضف(عناصر_السلة, اصنع("صندوق", "", "صف-سلة"));
    أضف(صف, اصنع("نص_مضمّن", sad_add(sad_add(sad_add(sad_add(sad_index(منتج, "رمز"), " "), sad_index(منتج, "اسم")), " × "), sad_index(السلة, معرف_نصي)), "اسم-سلة"));
    أضف(صف, اصنع("قوي", sad_add(sad_b_نص((sad_index(منتج, "سعر") * sad_index(السلة, معرف_نصي))), " ج"), ""));
    let زر_حذف = أضف(صف, اصنع("زر", "حذف", "حذف"));
    function احذف_العنصر(حدث) {
      sad_b_احذف(السلة, معرف_نصي);
      حد_ث_السلة();
    }
    sad_b_عند(زر_حذف, "نقر", احذف_العنصر);
  }
  let الإجمالي = إجمالي_السلة();
  let قيمة_الخصم = sad_b_تقريب((الإجمالي * خصم));
  let الشحن = 0;
  if (sad_truthy((sad_truthy((الإجمالي > 0)) ? (الإجمالي < 500) : (الإجمالي > 0)))) {
    الشحن = 50;
  }
  ملخص.textContent = sad_add(sad_add(sad_add(sad_add(sad_add(sad_add(sad_add(sad_add("المجموع: ", الإجمالي), " ج | الخصم: "), قيمة_الخصم), " ج | الشحن: "), الشحن), " ج | الإجمالي: "), sad_add((الإجمالي - قيمة_الخصم), الشحن)), " ج");
}
function اعرض_المنتجات() {
  شبكة.textContent = "";
  let ظهر = 0;
  for (const منتج of sad_iter(المنتجات)) {
    let يطابق_القسم = (sad_truthy((القسم_الحالي === "الكل")) ? (القسم_الحالي === "الكل") : (sad_index(منتج, "قسم") === القسم_الحالي));
    let يطابق_البحث = (sad_truthy((sad_truthy((كلمة_البحث === "")) ? (كلمة_البحث === "") : sad_b_يحتوي(sad_index(منتج, "اسم"), كلمة_البحث))) ? (sad_truthy((كلمة_البحث === "")) ? (كلمة_البحث === "") : sad_b_يحتوي(sad_index(منتج, "اسم"), كلمة_البحث)) : sad_b_يحتوي(sad_index(منتج, "وصف"), كلمة_البحث));
    if (sad_truthy((sad_truthy(يطابق_القسم) ? يطابق_البحث : يطابق_القسم))) {
      ظهر = sad_add(ظهر, 1);
      let بطاقة = أضف(شبكة, اصنع("بطاقة", "", "بطاقة"));
      أضف(بطاقة, اصنع("صندوق", sad_index(منتج, "رمز"), "رمز"));
      أضف(بطاقة, اصنع("نص_مضمّن", sad_index(منتج, "قسم"), "وسم"));
      أضف(بطاقة, اصنع("عنوان٣", sad_index(منتج, "اسم"), "اسم"));
      أضف(بطاقة, اصنع("فقرة", sad_index(منتج, "وصف"), "وصف"));
      أضف(بطاقة, اصنع("فقرة", sad_add("⭐ ", sad_index(منتج, "تقييم")), "تقييم"));
      let صف_السعر = أضف(بطاقة, اصنع("صندوق", "", "صف-سعر"));
      أضف(صف_السعر, اصنع("قوي", sad_add(sad_b_نص(sad_index(منتج, "سعر")), " جنيه"), "سعر"));
      أضف(صف_السعر, اصنع("مشطوب", sad_add(sad_b_نص(sad_index(منتج, "قديم")), " جنيه"), "قديم"));
      let زر_إضافة = أضف(بطاقة, اصنع("زر", "أضف إلى السلة", "زر-أساسي"));
      let زر_قلب = أضف(بطاقة, اصنع("زر", "♡ المفضلة", "زر-خفيف"));
      let معرف_المنتج = sad_index(منتج, "معرف");
      function أضف_للسلة(حدث) {
        let مفتاح = sad_b_نص(معرف_المنتج);
        if (sad_truthy(sad_b_يحتوي(السلة, مفتاح))) {
          sad_set_index(السلة, مفتاح, sad_add(sad_index(السلة, مفتاح), 1));
        } else {
          sad_set_index(السلة, مفتاح, 1);
        }
        رسالة.textContent = "تمت إضافة المنتج إلى السلة ✅";
        حد_ث_السلة();
      }
      function بد_ل_المفضلة(حدث) {
        let مفتاح = sad_b_نص(معرف_المنتج);
        if (sad_truthy(sad_b_يحتوي(المفضلة, مفتاح))) {
          sad_b_احذف(المفضلة, مفتاح);
          زر_قلب.textContent = "♡ المفضلة";
        } else {
          sad_set_index(المفضلة, مفتاح, true);
          زر_قلب.textContent = "♥ في المفضلة";
        }
      }
      sad_b_عند(زر_إضافة, "نقر", أضف_للسلة);
      sad_b_عند(زر_قلب, "نقر", بد_ل_المفضلة);
    }
  }
  if (sad_truthy((ظهر === 0))) {
    رسالة.textContent = "لا توجد منتجات مطابقة لبحثك";
  }
}
for (const قسم of sad_iter(["الكل", "إلكترونيات", "أزياء", "المنزل", "كتب"])) {
  let زر_قسم = أضف(أقسام, اصنع("زر", قسم, "قسم-زر"));
  let اسم_القسم = قسم;
  function اختر_القسم(حدث) {
    القسم_الحالي = اسم_القسم;
    اعرض_المنتجات();
  }
  sad_b_عند(زر_قسم, "نقر", اختر_القسم);
}
function ابحث(حدث) {
  كلمة_البحث = sad_b_قص(إدخال_البحث.value);
  اعرض_المنتجات();
}
sad_b_عند(زر_البحث, "نقر", ابحث);
sad_b_عند(إدخال_البحث, "كتابة", ابحث);
function طب_ق_الكود(حدث) {
  if (sad_truthy((sad_b_قص(إدخال_الكود.value) === "صاد١٠"))) {
    خصم = 0.1;
    نتيجة_الطلب.textContent = "تم تطبيق خصم 10% 🎉";
  } else {
    خصم = 0;
    نتيجة_الطلب.textContent = "كود الخصم غير صحيح";
  }
  حد_ث_السلة();
}
sad_b_عند(زر_الكود, "نقر", طب_ق_الكود);
function أك_د_الطلب(حدث) {
  if (sad_truthy((عدد_السلة() === 0))) {
    نتيجة_الطلب.textContent = "أضف منتجاً إلى السلة أولاً";
  } else {
    if (sad_truthy((sad_truthy((sad_truthy((sad_b_قص(إدخال_الاسم.value) === "")) ? (sad_b_قص(إدخال_الاسم.value) === "") : (sad_b_قص(إدخال_الهاتف.value) === ""))) ? (sad_truthy((sad_b_قص(إدخال_الاسم.value) === "")) ? (sad_b_قص(إدخال_الاسم.value) === "") : (sad_b_قص(إدخال_الهاتف.value) === "")) : (sad_b_قص(إدخال_العنوان.value) === "")))) {
      نتيجة_الطلب.textContent = "املأ الاسم والهاتف والعنوان";
    } else {
      let رقم_الطلب = sad_b_تقريب(sad_add((sad_b_عشوائي() * 900000), 100000));
      نتيجة_الطلب.textContent = sad_add(sad_add(sad_add(sad_add("تم استلام طلبك يا ", إدخال_الاسم.value), "! رقم الطلب: صاد-"), رقم_الطلب), " — الدفع عند الاستلام 🚚");
      السلة = ({});
      خصم = 0;
      حد_ث_السلة();
    }
  }
}
sad_b_عند(زر_الطلب, "نقر", أك_د_الطلب);
let التذييل = أضف(التطبيق, اصنع("تذييل", "سوق الصاد © 2026 أحمد فرج — متجر تجريبي مكتوب ومولّد بلغة الصاد نفسها. لا يتم خصم أي مبلغ حقيقي.", "تذييل"));
اعرض_المنتجات();
حد_ث_السلة();
sad_b_اطبع("مرحباً بك في سوق الصاد!");
