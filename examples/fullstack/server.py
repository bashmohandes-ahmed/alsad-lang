"""خادم Fullstack للغة الصاد: API مهام + واجهة app.sad مترجمة إلى JS.

التشغيل من جذر المشروع:
    python3 examples/fullstack/server.py
ثم افتح http://127.0.0.1:8000
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from alsad.server import WebServer
from alsad.web import generate_html

HERE = os.path.dirname(os.path.abspath(__file__))
tasks = ["تعلم لغة الصاد", "بناء أول تطبيق ويب"]


def home(request):
    with open(os.path.join(HERE, "app.sad"), encoding="utf-8") as fh:
        return generate_html(fh.read(), title="مهامي — لغة الصاد", base_dir=HERE)


def list_tasks(request):
    title = request.query.get("title")
    if title:
        tasks.append(title)
    return {"tasks": tasks}


if __name__ == "__main__":
    server = WebServer(port=8000)
    server.route("/", home)
    server.route("/api/tasks", list_tasks)
    server.serve()
