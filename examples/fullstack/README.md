# مثال Fullstack — لغة الصاد

واجهة مكتوبة بلغة الصاد (`app.sad`) تُترجم إلى JavaScript وتعمل في
المتصفح، وخادم Python بلا مكتبات خارجية (`server.py`) يقدّم API JSON.

```bash
python3 examples/fullstack/server.py
# افتح http://127.0.0.1:8000
```

- `GET /` — الصفحة المولّدة من `app.sad`
- `GET /api/tasks` — قائمة المهام JSON
- `GET /api/tasks?title=مهمة` — إضافة مهمة (مثال مبسّط)
