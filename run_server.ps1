# Запуск Django с UTF-8 — кириллица (Белые, Черные и т.д.) отображается без кракозябр
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
chcp 65001 | Out-Null
& .\.venv\Scripts\python.exe manage.py runserver @args
