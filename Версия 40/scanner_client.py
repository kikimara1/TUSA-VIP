"""A small reference terminal for scanners that type a QR followed by Enter.

Never supply a token or a ticket on the command line. No redirects, no cookie jar,
no files, no request logging. Online validation only.
"""
import argparse
from getpass import getpass
import http.client
import json
import re
import secrets
from urllib.parse import urlsplit


MESSAGES = {
    'used':'Повторный вход. Билет уже использован.',
    'already_recorded':'Ранее записанная отметка. Сверьте проход вручную, не пропускайте второй раз.',
    'closed':'Окно входа закрыто.',
    'not_found':'На этом событии код не найден.',
    'restricted':'Вход по билету приостановлен. Обратитесь к организатору.',
    'key_conflict':'Конфликт запроса. Обратитесь к организатору.',
    'invalid':'Проверьте код или параметры сканера.',
    'rate_limited':'Много запросов. Повторите через минуту.',
    'unauthorized':'Нет доступа. Проверьте устройство, событие и срок ключа.',
    'https_required':'Нужно защищённое подключение.',
    'unknown':'Нет подтверждения сервера. Сверьте билет в списке гостей.',
}


class Scanner:
    def __init__(self, origin, event, token):
        site=urlsplit(origin)
        loopback=site.scheme=='http' and site.hostname in ('localhost','127.0.0.1','::1')
        if (not site.hostname or site.username is not None or site.path not in ('','/')
                or site.query or site.fragment or (not loopback and site.scheme!='https')):
            raise ValueError('Укажите HTTPS-адрес сервиса без пути, ключа и параметров.')
        if not 0<event<=2**53 or not re.fullmatch(r'tusa_[A-Za-z0-9_-]{43}',token):
            raise ValueError('Проверьте формат ключа и номер события.')
        self.conn_type=http.client.HTTPConnection if loopback else http.client.HTTPSConnection
        self.host=site.hostname
        self.port=site.port
        self.path=f'/api/v1/events/{event}/tickets/'
        self.auth='Bearer '+token

    def send(self, code, admit=False):
        code=code.strip().upper()
        if not re.fullmatch('[A-F0-9]{24}',code):
            return 'invalid'
        headers={'Authorization':self.auth,'Content-Type':'application/json'}
        if admit:
            # One id per physical attempt. The same id on the single transport retry.
            headers['Idempotency-Key']=secrets.token_urlsafe(24)
        mode='admit' if admit else 'check'
        for _ in range(2):
            conn=self.conn_type(self.host,self.port,timeout=5)
            try:
                conn.request('POST',self.path+mode,body=json.dumps({'code':code}),headers=headers)
                response=conn.getresponse()
                if response.headers.get_content_type()!='application/json':
                    return 'unknown'
                value=json.loads(response.read(4096))
                status=value.get('status') if isinstance(value,dict) else None
                if not isinstance(status,str):
                    return 'unknown'
                if response.status==200 and status==('admitted' if admit else 'valid'):
                    return status
                return status if status in MESSAGES else 'unknown'
            except (OSError,http.client.HTTPException):
                continue
            except ValueError:
                return 'unknown'
            finally:
                conn.close()
        return 'unknown'


def main():
    parser=argparse.ArgumentParser(description='Проверка TUSA · сканер с клавиатурным вводом')
    parser.add_argument('origin',help='Например https://tickets.example.org')
    parser.add_argument('event',type=int,help='Номер события')
    parser.add_argument('--admit',action='store_true',help='Предлагать отметить вход после проверки')
    args=parser.parse_args()
    try:
        try:
            scanner=Scanner(args.origin,args.event,getpass('Ключ сканера (ввод скрыт) · ').strip())
        except ValueError:
            parser.error('Проверьте адрес, номер события и ключ.')
        print('Событие №',args.event,'· проверка с подтверждением' if args.admit else '· только проверка')
        while True:
            code=getpass('Сканируйте QR. Пустая строка завершит работу · ').strip()
            if not code:
                return
            result=scanner.send(code)
            if result=='valid':
                print('Билет действителен. Вход ещё не отмечен.')
                if args.admit and input('Для отметки входа введите ДА и нажмите Enter · ').strip().casefold()=='да':
                    result=scanner.send(code,admit=True)
                else:
                    continue
            if result=='admitted':
                print('ВХОД РАЗРЕШЁН · 1 гость')
            else:
                print('СТОП · '+MESSAGES[result])
            if result in ('unauthorized','https_required'):
                return
    except (KeyboardInterrupt,EOFError):
        print('Сканер остановлен.')


if __name__=='__main__':
    main()
