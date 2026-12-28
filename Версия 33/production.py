"""Run behind local Caddy. No changes to the standalone demo."""
import argparse
import os
import re
import smtplib
import ssl
from urllib.parse import urlsplit


def check(env, connect=False):
    domain=urlsplit(env.get('PUBLIC_URL','')).hostname or ''
    if (env.get('PUBLIC_URL')!='https://'+domain or len(domain)>253 or '.' not in domain
            or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',x) for x in domain.split('.'))):
        raise ValueError('PUBLIC_URL должен иметь вид https://site.ru')
    for key in ('SMTP_HOST','SMTP_FROM','SMTP_USER','SMTP_PASSWORD','TUSA_OPERATOR'):
        if not env.get(key,'').strip():
            raise ValueError('Заполните '+key)
    if not re.fullmatch(r'[^@\s]+@[^@\s]+',env['SMTP_FROM']):
        raise ValueError('Проверьте SMTP_FROM')
    if env.get('SMTP_PORT','465')!='465':
        raise ValueError('Используйте SMTP с прямым TLS на порту 465')
    if env.get('TUSA_LIVE')=='1':
        raise ValueError('Этот запуск предназначен для проверки без реальных платежей')
    if connect:
        with smtplib.SMTP_SSL(env['SMTP_HOST'],465,timeout=10,context=ssl.create_default_context()) as client:
            client.login(env['SMTP_USER'],env['SMTP_PASSWORD'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='Проверить настройки без запуска')
    parser.add_argument('--smtp',action='store_true',help='Проверить вход по TLS без отправки писем')
    args=parser.parse_args()
    try:
        check(os.environ,args.smtp)
    except ValueError as exc:
        parser.error(str(exc))
    except (OSError,smtplib.SMTPException):
        parser.error('Не удалось подключиться к SMTP по TLS или войти')
    print('Настройки проверены.'+(' Вход в SMTP выполнен.' if args.smtp else ''))
    if not args.check:
        from waitress import serve
        from server import create_app
        import vault
        app=create_app(dict(DEMO=False,ADMIN_2FA=True,SHOP=None,KEY=None))
        vault.schedule(app.config)
        serve(app,host='127.0.0.1',port=3000,trusted_proxy='127.0.0.1',
              trusted_proxy_headers={'x-forwarded-for','x-forwarded-proto'},
              max_request_body_size=6*1024*1024)
