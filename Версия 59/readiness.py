"""Offline release checks. No application startup or access to a working database."""
import argparse
import os
from importlib.util import find_spec
from pathlib import Path

import legal
import production

ROOT = Path(__file__).resolve().parent


def files(root=ROOT):
    issues = []
    for package in ('flask','requests','PIL','waitress','authlib','pyotp','sqlcipher3'):
        if find_spec(package) is None:
            issues.append('Не установлен модуль ' + package)
    paths = ('server.py','index.html','app.js','offline.js','assets/studio.css','assets/jsQR.js',
             'assets/admission.js','assets/atlas.js','assets/leaflet.js','assets/qrcode.js',
             'assets/solar42.webp','assets/pulse42.webp','posters.webp','npd.py','settlement.py','TUSA-Neon-v59.html')
    for item in paths:
        path = root/item
        if not path.is_file() or not path.stat().st_size:
            issues.append('Нет файла или файл пуст — ' + item)
    if not issues:
        html = (root/paths[-1]).read_text(encoding='utf8')
        if 'const DEMO=' not in html or '<script src=' in html:
            issues.append('Проверьте автономный HTML.')
        for name in paths[2:4]:
            if (root/name).read_text(encoding='utf8') not in html:
                issues.append('HTML устарел. Пересоберите после изменения ' + name)
    return issues


def config(env, sales=False):
    issues = []
    # Reuse the HTTPS and mail validation for both modes. Stage disallows live payments.
    try:
        production.check(dict(env,TUSA_LIVE='0'), connect=False)
    except ValueError:
        issues.append('Проверьте домен HTTPS, реквизиты оператора и SMTP с TLS на порту 465.')
    if not sales and env.get('TUSA_LIVE')=='1':
        issues.append('Для стенда отключите реальные платежи.')
    if sales:
        if env.get('TUSA_LIVE')!='1':
            issues.append('Приём реальных платежей выключен.')
        try:
            issues.extend(legal.check(env)[1])
        except (ValueError,OSError,RuntimeError):
            issues.append('Проверьте каталог документов, реквизиты и редакцию.')
    for key,default,low,high in [('PRICE_RUB','499',1,100000),('PRO_PRICE_RUB','999',1,100000),
                                 ('TUSA_FEE_BPS','0',0,10000)]:
        try:
            if not low <= int(env.get(key,default)) <= high:
                raise ValueError
        except ValueError:
            issues.append('Недопустимое значение ' + key)
    return list(dict.fromkeys(issues))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stage',action='store_true',help='Проверить настройки тестового сервера')
    mode.add_argument('--sales',action='store_true',help='Проверить настройки реальных продаж')
    args = parser.parse_args()
    errors = files()
    if args.stage or args.sales:
        errors += config(os.environ,args.sales)
    for problem in errors:
        print('•',problem)
    if not errors:
        print('Локальные проверки пройдены. Внешние службы и юридические условия не проверялись.')
    raise SystemExit(int(bool(errors)))
