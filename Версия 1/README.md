# TUSA VIP — демоверсия

Откройте скачанный TUSA.html в браузере для автономного просмотра. События сохраняются локально.

Для общей афиши запустите сервер из этой папки с Python 3.12 в Linux или macOS.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

Откройте http://localhost:3000. Сервер слушает все сетевые интерфейсы. Используйте только в доверенной сети. Записи привязаны к сессии браузера, данные SQLite хранятся в instance/. Платежей и модерации нет.
