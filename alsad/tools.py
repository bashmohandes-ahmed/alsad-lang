"""أدوات لغة الصاد: منسّق، محلّل، مدير حزم، ومصحّح أخطاء أساسي."""
from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import asdict, dataclass

MANIFEST = "صاد.json"


def _split_comment(line: str) -> tuple[str, str]:
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote and line[i - 1] != "\\":
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            return line[:i].rstrip(), line[i:].rstrip()
    return line.rstrip(), ""


def _space_operators(code: str) -> str:
    parts = re.split(r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')', code)
    for i, part in enumerate(parts):
        if i % 2:
            continue
        part = re.sub(r"\s*(==|!=|<=|>=|\+=|-=|\*=|/=|\*\*)\s*", r" \1 ", part)
        part = re.sub(r"(?<![<>=!+\-*/%])\s*=\s*(?!=)", " = ", part)
        part = re.sub(r"\s*([+\-*/%<>])\s*", r" \1 ", part)
        part = re.sub(r"\s*،\s*", "، ", part)
        part = re.sub(r"\(\s+", "(", part)
        part = re.sub(r"\s+\)", ")", part)
        part = re.sub(r"[ \t]{2,}", " ", part)
        parts[i] = part
    return "".join(parts).strip()


def format_source(source: str, indent: str = "    ") -> str:
    """تنسيق محافظ: مسافة بادئة حسب الأقواس ومسافات حول العوامل، دون تغيير النصوص."""
    out: list[str] = []
    level = 0
    blank = False
    for raw in source.replace("\t", indent).splitlines():
        code, comment = _split_comment(raw)
        code = _space_operators(code.strip())
        if not code and not comment:
            if out and not blank:
                out.append("")
            blank = True
            continue
        blank = False
        if code.startswith("}"):
            level = max(0, level - 1)
        text = code + (("  " + comment) if code and comment else comment)
        out.append(indent * level + text)
        opens = code.count("{") - code.count("}")
        if opens > 0:
            level += opens
        elif opens < 0 and not code.startswith("}"):
            level = max(0, level + opens)
    while out and not out[-1]:
        out.pop()
    return "\n".join(out) + "\n"


@dataclass
class LintIssue:
    line: int
    code: str
    message: str
    severity: str = "تحذير"

    def __str__(self) -> str:
        return f"سطر {self.line}: [{self.code}] {self.message}"


def lint_source(source: str) -> list[LintIssue]:
    issues: list[LintIssue] = []
    lines = source.splitlines()
    defined: dict[str, int] = {}
    used: set[str] = set(re.findall(r"[^\W\d_][\w]*", source, flags=re.UNICODE))
    for number, line in enumerate(lines, 1):
        if line != line.rstrip():
            issues.append(LintIssue(number, "مسافة-زائدة", "مسافات في نهاية السطر"))
        if "\t" in line:
            issues.append(LintIssue(number, "جدولة", "استخدم مسافات بدل علامة الجدولة"))
        if len(line) > 100:
            issues.append(LintIssue(number, "سطر-طويل", "السطر أطول من 100 حرف"))
        if re.search(r"\b(TODO|FIXME)\b|مهمة-لاحقة", line):
            issues.append(LintIssue(number, "مهمة", "توجد مهمة غير منجزة", "معلومة"))
        match = re.search(r"(?:عرّف|ثابت)\s+([^\W\d_][\w]*)", line, flags=re.UNICODE)
        if match:
            defined[match.group(1)] = number
    for name, number in defined.items():
        if list(re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)", source)).__len__() < 2:
            issues.append(LintIssue(number, "غير-مستخدم", f"المتغير {name} معرّف وغير مستخدم"))
    if lines and "السلام عليكم" not in lines[0]:
        issues.append(LintIssue(1, "تحية", "ابدأ الملف بـ«السلام عليكم»", "معلومة"))
    return sorted(issues, key=lambda x: (x.line, x.code))


def lint_file(path: str) -> list[LintIssue]:
    with open(path, encoding="utf-8") as fh:
        return lint_source(fh.read())


def _manifest_path(root: str) -> str:
    return os.path.join(root, MANIFEST)


def init_package(root: str = ".", name: str | None = None, version: str = "0.1.0") -> dict:
    os.makedirs(root, exist_ok=True)
    path = _manifest_path(root)
    if os.path.exists(path):
        raise FileExistsError(f"يوجد ملف {MANIFEST} بالفعل")
    data = {"الاسم": name or os.path.basename(os.path.abspath(root)), "الإصدار": version,
            "المدخل": "main.sad", "الاعتماديات": {}}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    main = os.path.join(root, "main.sad")
    if not os.path.exists(main):
        with open(main, "w", encoding="utf-8") as fh:
            fh.write('السلام عليكم\nاطبع("مرحباً من لغة الصاد!")\n')
    return data


def read_manifest(root: str = ".") -> dict:
    with open(_manifest_path(root), encoding="utf-8") as fh:
        return json.load(fh)


def add_dependency(root: str, name: str, source: str) -> dict:
    data = read_manifest(root)
    data.setdefault("الاعتماديات", {})[name] = source
    with open(_manifest_path(root), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return data


def install_dependencies(root: str = ".") -> list[str]:
    """تثبيت الاعتماديات المحلية فقط؛ لا شبكة ولا مفاتيح."""
    data = read_manifest(root)
    dest = os.path.join(root, "مكتبات_المشروع")
    os.makedirs(dest, exist_ok=True)
    installed = []
    for name, source in data.get("الاعتماديات", {}).items():
        src = source if os.path.isabs(source) else os.path.join(root, source)
        if os.path.isdir(src):
            target = os.path.join(dest, name)
            if os.path.abspath(src) != os.path.abspath(target):
                shutil.copytree(src, target, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("__pycache__", ".git"))
            installed.append(name)
        elif os.path.isfile(src):
            target = os.path.join(dest, name if name.endswith(".sad") else name + ".sad")
            shutil.copy2(src, target)
            installed.append(name)
        else:
            raise FileNotFoundError(f"الاعتمادية {name} غير موجودة محلياً: {source}")
    with open(os.path.join(dest, "المثبتة.json"), "w", encoding="utf-8") as fh:
        json.dump(installed, fh, ensure_ascii=False, indent=2)
    return installed


class SadDebugger:
    """مصحّح أساسي: نقاط توقف، تتبع أسطر، ولقطة متغيرات عامة."""

    def __init__(self, breakpoints=(), max_steps: int = 100000):
        self.breakpoints = set(breakpoints)
        self.max_steps = max_steps
        self.trace: list[dict] = []
        self.hits: list[int] = []
        self.output: list[str] = []

    def run(self, source: str, base_dir: str | None = None) -> dict:
        from .core import Interpreter
        interp = Interpreter(out=self.output.append, base_dir=base_dir)
        original = interp.exec_stmt

        def traced(stmt, env):
            line = stmt[1]
            if len(self.trace) >= self.max_steps:
                raise RuntimeError("تجاوز المصحّح حد الخطوات")
            self.trace.append({"line": line, "kind": stmt[0]})
            if line in self.breakpoints:
                self.hits.append(line)
            return original(stmt, env)

        interp.exec_stmt = traced
        interp.run(source)
        variables = {k: v for k, v in interp.globals.values.items() if not callable(v)}
        return {"trace": self.trace, "breakpoint_hits": self.hits,
                "output": self.output, "variables": variables}


def debug_source(source: str, breakpoints=()) -> dict:
    return SadDebugger(breakpoints).run(source)
