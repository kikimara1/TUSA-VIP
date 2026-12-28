"""Ephemeral multi-device demo. Never reuse live keys, accounts or orders."""
import argparse
import ipaddress
import secrets
import socket
import tempfile
import webbrowser
from pathlib import Path
from threading import Timer

from waitress import serve
from server import create_app


def private_hosts():
    hosts = []
    try:
        addresses=socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)
    except socket.gaierror:
        addresses=[]
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if any(ip in ipaddress.ip_network(block) for block in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):
            hosts.append(str(ip))
    return sorted(set(hosts),key=lambda x:not x.startswith('192.168.'))


def make_preview(directory, urls):
    room = dict(pin=f'{secrets.randbelow(100_000_000):08d}', host=secrets.token_urlsafe(32), urls=urls)
    return create_app(dict(ROOM=room, DATABASE=Path(directory)/'room.sqlite',
        SECRET_KEY=secrets.token_bytes(32), SESSION_COOKIE_NAME='tusa_room_v29',
        ADMIN_2FA=False, PUBLIC='', TEST_SHOP=True, SHOP=None, KEY=None,
        DEMO=True, DM=False, RECEIPTS=False, OPERATOR='', VAT=0))


def main():
    parser = argparse.ArgumentParser(description='Тест TUSA на устройствах одной доверенной сети')
    parser.add_argument('--port', type=int, default=3000)
    parser.add_argument('--open', action='store_true',help='Открыть панель ведущего на этом компьютере')
    parser.add_argument('--local', action='store_true',help='Ограничить доступ этим компьютером')
    parser.add_argument('--address',type=ipaddress.IPv4Address,help='IPv4 компьютера в домашней сети для QR-кода')
    args=parser.parse_args()
    if args.address and (args.local or not args.address.is_private or args.address.is_loopback or args.address.is_unspecified):
        parser.error('Для QR-кода укажите локальный IPv4 компьютера без --local')
    if not 1024<=args.port<=65535:
        parser.error('Укажите порт от 1024 до 65535')
    with tempfile.TemporaryDirectory(prefix='tusa-room-') as tmp:
        urls=[] if args.local else [f'http://{ip}:{args.port}/' for ip in private_hosts()]
        if args.address:
            urls=[f'http://{args.address}:{args.port}/']
        app=make_preview(tmp,urls)
        room=app.config['ROOM']
        host_url=f"http://127.0.0.1:{args.port}/#host={room['host']}"
        print('TUSA 32-local — временный тест без платежей. Только вымышленные данные.')
        print('Ведущий (не пересылайте эту ссылку):',host_url)
        if urls:
            print('Гости:',', '.join(urls))
        elif args.local:
            print('Локальный вход:',f'http://127.0.0.1:{args.port}/')
        else:
            print('Адрес Wi-Fi не определён. Укажите адрес компьютера через --address при запуске.')
        print('Код для гостей:',room['pin'],flush=True)
        if args.open:
            Timer(1,webbrowser.open,args=[host_url]).start()
        serve(app,host='127.0.0.1' if args.local else '0.0.0.0',port=args.port,
              max_request_body_size=6*1024*1024)


if __name__=='__main__':
    main()
