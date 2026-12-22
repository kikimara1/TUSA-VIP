"""TUSA VIP v2. Times in the API are UTC milliseconds."""
import base64
import binascii
import io
import os
import re
import secrets
import sqlite3
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

import click
import requests
from flask import Flask, abort, g, request, send_from_directory, session
from PIL import Image, ImageOps
from werkzeug.security import check_password_hash, generate_password_hash

DAY = 86400000
GENRES = ['Техно', 'Фестивали', 'Хаус', 'На крыше', 'Знакомства', 'Концерты', 'Вечеринки','Квартирники','Настолки','Квизы','Кино']
ROOT = Path(__file__).parent.resolve()
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT, name TEXT, bio TEXT DEFAULT '',
 city TEXT DEFAULT '', avatar BLOB, cover INTEGER DEFAULT 0, color TEXT DEFAULT '#b5ff60',
 admin INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, version INTEGER DEFAULT 0,
 until INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users, title TEXT, genre TEXT,
 city TEXT, place TEXT, date INTEGER, cap INTEGER, description TEXT, art INTEGER,
 status TEXT DEFAULT 'pending', reason TEXT DEFAULT '', price INTEGER DEFAULT 0, demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS bookings(
 event INTEGER REFERENCES events, user INTEGER REFERENCES users, PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS likes(
 event INTEGER REFERENCES events, user INTEGER REFERENCES users, PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS orders(
 id TEXT PRIMARY KEY, user INTEGER REFERENCES users, amount INTEGER, created INTEGER,
 remote TEXT UNIQUE, url TEXT, status TEXT DEFAULT 'pending', paid_at INTEGER, event INTEGER REFERENCES events, code TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS attempts(ip TEXT, stamp INTEGER);
"""


def now():
    return int(time.time()*1000)


def db():
    if 'db' not in g:
        g.db = sqlite3.connect(g.app_db, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


def one(sql, args=()):
    return db().execute(sql, args).fetchone()


def rows(sql, args=()):
    return [dict(row) for row in db().execute(sql, args)]


def field(data, key, limit, required=True):
    value = data.get(key, '')
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        abort(400, 'Проверьте заполнение полей')
    return value.strip()


def number(data, key, low, high):
    n = data.get(key)
    if type(n) is not int or not low <= n <= high:
        abort(400, 'Недопустимое число или дата')
    return n


def credentials(data):
    email = field(data, 'email', 254).lower()
    password = data.get('password')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        abort(400, 'Проверьте email')
    if not isinstance(password, str) or not 10 <= len(password) <= 128:
        abort(400, 'Пароль должен содержать от 10 до 128 символов')
    return email, password


def avatar(raw):
    if not isinstance(raw, str):
        abort(400)
    try:
        data = base64.b64decode(raw, validate=True)
        with Image.open(io.BytesIO(data), formats=['PNG', 'JPEG', 'WEBP']) as photo:
            if photo.width * photo.height > 12000000:
                raise ValueError()
            out = io.BytesIO()
            ImageOps.fit(ImageOps.exif_transpose(photo).convert('RGB'), (320, 320)).save(
                out, 'WEBP', quality=89)
            return out.getvalue()
    except (binascii.Error, ValueError, OSError, Image.DecompressionBombError):
        abort(400, 'Выберите изображение JPG, PNG или WebP до 12 мегапикселей')


def seed():
    if one('SELECT 1 FROM events WHERE demo=1 AND date>?', (now(),)):
        return
    owner = db().execute("INSERT INTO users(name) VALUES('TUSA • Демо')").lastrowid
    for i, (name, place, city, desc) in enumerate([
        ('Purple Pulse', 'Клуб «Сфера»', 'Москва', 'Ночь мелодичного техно с живыми синтезаторами, лазерами и двумя танцполами. Дресс-код — фиолетовый или чёрный.'),
        ('Solar Fest', 'Парк «Волна»', 'Москва', 'Фестиваль под открытым небом. На закате играют электронные дуэты, после темноты — большое световое шоу.'),
        ('Vinyl Only', 'Бар «Частота»', 'Санкт-Петербург', 'Тёплый хаус на виниле. Захвати любимую пластинку для открытого сета.'),
        ('Выше крыш', 'Sky Loft', 'Москва', 'Провожаем солнце над городом под диско и фанк. На террасе есть пледы и горячий чай.'),
        ('Случайные связи', 'Лофт «Среда»', 'Казань', 'Музыкальное бинго и быстрые знакомства. Приходи один или с друзьями, команды собираем на месте.'),
        ('Громче слов', 'Клуб «Ток»', 'Санкт-Петербург', 'Три независимые гитарные группы представят новые песни. После концерта остаёмся на джем.')]):
        date = (now()//DAY+1+i)*DAY + [19,15,18,14,16,17][i]*3600000
        db().execute("""INSERT INTO events(owner,title,genre,city,place,date,cap,description,art,status,demo)
                      VALUES(?,?,?,?,?,?,?,?,?,'approved',1)""",
                     (owner, name, GENRES[i], city, place, date, [120,500,40,60,30,90][i], desc, i))
    db().execute("UPDATE events SET genre='Вечеринки',price=990 WHERE owner=? AND art=0",(owner,))
    for i,(title,place,price,art,desc) in enumerate([
        ('Акустика на кухне','Гостиная на Лесной',350,5,'Берите гитару и любимые песни. Играем по кругу.'),
        ('Ход за тобой','Клуб «Кубик»',0,4,'Знакомимся за партиями в Каркассон и Кодовые имена. Правила объясним.'),
        ('Квиз про нулевые','Бар «Кадр»',500,2,'Шесть раундов музыки и кино. Собираем команды на месте.'),
        ('Кино на крыше','Летняя веранда',650,3,'Короткометражки молодых режиссёров и обсуждение.')]):
        db().execute("""INSERT INTO events(owner,title,genre,city,place,date,cap,description,art,status,demo,price)
        VALUES(?,?,?,'Москва',?,?,?,?,?,'approved',1,?)""",(owner,title,GENRES[i+7],place,
        (now()//DAY+1+i)*DAY+16*3600000,16,desc,art,price))
    db().commit()


def gateway(cfg, method, path='', **kwargs):
    try:
        response = requests.request(method, 'https://api.yookassa.ru/v3/payments'+path,
                                    auth=(cfg['SHOP'], cfg['KEY']), timeout=10, **kwargs)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except (requests.RequestException, ValueError):
        abort(502, 'ЮKassa сейчас недоступна. Повторите проверку позже.')


def checkout(cfg, uid, eid=None):
    # Reuse an unfinished order and the same provider idempotence key on retries.
    db().execute('BEGIN IMMEDIATE')
    order = one("SELECT * FROM orders WHERE user=? AND status='pending' AND event IS ? ORDER BY created DESC", (uid,eid))
    amount = cfg['PRICE']
    if eid:
        event = one("SELECT * FROM events WHERE id=? AND status='approved' AND date>? AND demo=0",(eid,now()))
        if not event or event['owner']==uid or not event['price'] or one(
                'SELECT 1 FROM bookings WHERE event=? AND user=?',(eid,uid)):
            abort(409,'Покупка недоступна')
        amount = event['price']
        occupied = one("SELECT count(*) FROM orders WHERE event=? AND status IN ('pending','paid')",(eid,))[0]
        if not order and occupied >= event['cap']:
            abort(409,'Места закончились')
    if order and not order['remote'] and order['created'] < now()-DAY:
        abort(409,'Проверка старого заказа требует связи с поддержкой')
    if order and order['url']:
        db().commit()
        return {'url': order['url']}
    if not order:
        key = secrets.token_hex(16)
        db().execute('INSERT INTO orders(id,user,amount,created,event) VALUES(?,?,?,?,?)',
                     (key, uid, amount, now(),eid))
        order = one('SELECT * FROM orders WHERE id=?', (key,))
    db().commit()
    payload = dict(amount=dict(value=f"{order['amount']}.00", currency='RUB'),
                   capture=True, confirmation=dict(type='redirect', return_url=cfg['PUBLIC']+'/?payment='+str(eid or 0)),
                   description=f'TUSA VIP — билет на событие №{eid}' if eid else 'TUSA VIP — организатор на 30 дней', metadata={'order': order['id']})
    data = gateway(cfg, 'POST', headers={'Idempotence-Key': order['id']}, json=payload)
    url = data.get('confirmation', {}).get('confirmation_url', '')
    if data.get('test') is not cfg['TEST_SHOP']:
        abort(409, 'Проверьте режим магазина ЮKassa')
    if not re.fullmatch(r'[\w-]{1,80}', data.get('id', '')) or urlparse(url).scheme != 'https':
        abort(502, 'Платёжная ссылка недоступна')
    db().execute("UPDATE orders SET remote=?,url=? WHERE id=? AND status='pending' AND remote IS NULL",
                 (data['id'], url, order['id']))
    db().commit()
    return {'url': url}


def reconcile(cfg, order):
    if not order or not order['remote'] or order['status'] != 'pending':
        return
    data = gateway(cfg, 'GET', '/'+order['remote'])
    amount = data.get('amount', {})
    if not (data.get('id') == order['remote'] and data.get('metadata', {}).get('order') == order['id']
            and amount.get('currency') == 'RUB' and amount.get('value') == f"{order['amount']}.00"
            and data.get('test') is cfg['TEST_SHOP']):
        abort(409, 'Параметры платежа не совпали. Свяжитесь с организатором сайта.')
    if data.get('status') == 'canceled':
        db().execute("UPDATE orders SET status='canceled' WHERE id=? AND status='pending'", (order['id'],))
    elif data.get('status') == 'succeeded' and data.get('paid') is True:
        stamp = now()
        changed = db().execute("UPDATE orders SET status='paid',paid_at=? WHERE id=? AND status='pending'",
                               (stamp, order['id'])).rowcount
        if changed and order['event']:
            db().execute('INSERT INTO bookings VALUES(?,?)',(order['event'],order['user']))
            db().execute('UPDATE orders SET code=? WHERE id=?',(secrets.token_hex(8).upper(),order['id']))
        elif changed:
            db().execute('UPDATE users SET until=max(until,?)+? WHERE id=?', (stamp, 30*DAY, order['user']))
    db().commit()


def create_app(options=None):
    app = Flask(__name__, static_folder=None)
    directory = ROOT/'instance'
    directory.mkdir(mode=0o700, exist_ok=True)
    test_shop = os.getenv('YOOKASSA_TEST') == '1'
    keyfile = directory/('test-secret' if test_shop else 'secret')
    if not keyfile.exists():
        with keyfile.open('xb') as f:
            f.write(secrets.token_bytes(32))
    cfg = app.config
    cfg.update(SECRET_KEY=keyfile.read_bytes(), DATABASE=directory/('test.sqlite' if test_shop else 'site.sqlite'),
               MAX_CONTENT_LENGTH=5*1024*1024, SESSION_COOKIE_SAMESITE='Lax',
               SESSION_COOKIE_NAME='tusa_v3_test' if test_shop else 'tusa_v3', PERMANENT_SESSION_LIFETIME=timedelta(days=14),
               PUBLIC=os.getenv('PUBLIC_URL', '').rstrip('/'), SHOP=os.getenv('YOOKASSA_SHOP_ID'),
               KEY=os.getenv('YOOKASSA_SECRET_KEY'), TEST_SHOP=test_shop,
               PRICE=int(os.getenv('PRICE_RUB','499')), DEMO=os.getenv('TUSA_DEMO','1')=='1')
    cfg.update(options or {})
    if not 1 <= cfg['PRICE'] <= 100000:
        raise ValueError('PRICE_RUB')
    if cfg['PUBLIC']:
        parsed = urlparse(cfg['PUBLIC'])
        if parsed.scheme != 'https' or not parsed.hostname or parsed.path or parsed.query or parsed.fragment:
            raise ValueError('PUBLIC_URL must be an HTTPS origin')
    cfg['SESSION_COOKIE_SECURE'] = bool(cfg['PUBLIC'])
    payments = bool(cfg['SHOP'] and cfg['KEY'] and cfg['SESSION_COOKIE_SECURE'])

    @app.teardown_appcontext
    def close(_):
        conn = g.pop('db', None)
        if conn:
            conn.close()

    with app.app_context():
        g.app_db = cfg['DATABASE']
        db().executescript(SCHEMA)
        if cfg['DEMO']:
            seed()

    @app.before_request
    def setup():
        g.app_db = cfg['DATABASE']
        if request.method == 'POST' and request.path != '/payments/webhook':
            if not request.is_json or request.headers.get('X-Tusa') != '2':
                abort(403, 'Обновите страницу')
        g.user = one('SELECT * FROM users WHERE id=? AND version=? AND blocked=0',
                     (session.get('uid'), session.get('version')))

    @app.after_request
    def security(response):
        response.headers['Content-Security-Policy'] = ("default-src 'self'; img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Cache-Control'] = 'no-store' if request.path != '/posters.webp' else 'public,max-age=3600'
        return response

    from werkzeug.exceptions import HTTPException

    @app.errorhandler(HTTPException)
    def error(exc):
        return {'error': exc.description}, exc.code

    @app.get('/')
    def index():
        return send_from_directory(ROOT, 'index.html')

    @app.get('/app.js')
    def javascript():
        return send_from_directory(ROOT, 'app.js')

    @app.get('/posters.webp')
    def cover():
        return send_from_directory(ROOT, 'posters.webp')

    @app.get('/avatar/<int:uid>')
    def picture(uid):
        user = one('SELECT avatar FROM users WHERE id=? AND blocked=0', (uid,))
        if not user or not user['avatar']:
            abort(404)
        return app.response_class(user['avatar'], mimetype='image/webp')

    @app.get('/api')
    def state():
        me = g.user
        uid = me['id'] if me else 0
        admin = bool(me and me['admin'])
        result = dict(price=cfg['PRICE'], payments=payments, test=cfg['TEST_SHOP'], me=None,
                      events=rows("""SELECT e.*,u.name AS host,u.avatar IS NOT NULL AS photo,
                      u.bio,u.color,u.cover,
                      EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?) AS joined,
                      EXISTS(SELECT 1 FROM likes WHERE event=e.id AND user=?) AS liked,
                      (SELECT code FROM orders WHERE event=e.id AND user=? AND status='paid') AS ticket,
                      EXISTS(SELECT 1 FROM orders WHERE event=e.id AND user=? AND status='pending') AS waiting,
                      e.cap-(SELECT count(*) FROM bookings WHERE event=e.id)
                      -(SELECT count(*) FROM orders WHERE event=e.id AND status='pending') AS remaining
                      FROM events e JOIN users u ON e.owner=u.id WHERE
                      (e.demo=0 OR ?) AND ((e.status='approved' AND e.date>?) OR e.owner=? OR ?
                      OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?))
                      ORDER BY e.date""", (uid, uid, uid, uid, cfg['DEMO'], now(), uid, admin, uid)))
        if me:
            result['me'] = {k: me[k] for k in ('id','name','bio','city','email','admin','until','cover','color')}
            result['me']['photo'] = bool(me['avatar'])
            result['orders'] = rows('SELECT event,amount,created,status FROM orders WHERE user=? ORDER BY created DESC', (uid,))
        if admin:
            result['users'] = rows('SELECT id,name,email,until,blocked,admin FROM users WHERE email IS NOT NULL')
            result['sales'] = rows('SELECT user,amount,status,created FROM orders ORDER BY created DESC LIMIT 100')
        return result

    @app.get('/api/guests/<int:eid>')
    def guests(eid):
        if not g.user or not one('SELECT 1 FROM events WHERE id=? AND owner=?',(eid,g.user['id'])):
            abort(403)
        return {'guests': rows("""SELECT u.name,(SELECT code FROM orders WHERE event=b.event AND user=b.user AND status='paid') AS code FROM bookings b JOIN users u ON u.id=b.user
                               WHERE b.event=? ORDER BY u.name""",(eid,))}

    @app.post('/payments/webhook')
    def webhook():
        if not payments:
            abort(503)
        data = request.get_json()
        if not isinstance(data, dict) or not isinstance(data.get('object'), dict):
            abort(400)
        remote = field(data['object'], 'id', 80)
        reconcile(cfg, one('SELECT * FROM orders WHERE remote=?', (remote,)))
        return '', 200

    @app.post('/api/<action>')
    def change(action):
        d = request.get_json()
        if not isinstance(d, dict):
            abort(400)
        me = g.user
        if action in ('register', 'login'):
            email, password = credentials(d)
            db().execute('DELETE FROM attempts WHERE stamp<?', (now()-600000,))
            if one('SELECT count(*) FROM attempts WHERE ip=?', (request.remote_addr,))[0] >= 20:
                abort(429, 'Слишком много попыток. Попробуйте через 10 минут.')
            db().execute('INSERT INTO attempts VALUES(?,?)', (request.remote_addr,now()))
            db().commit()
            if action == 'register':
                if d.get('adult') is not True:
                    abort(400, 'Необходимо подтверждение 18+')
                try:
                    db().execute('INSERT INTO users(email,password,name) VALUES(?,?,?)',
                                 (email, generate_password_hash(password), field(d, 'name', 36)))
                    db().commit()
                except sqlite3.IntegrityError:
                    abort(409, 'Этот email уже зарегистрирован')
            user = one('SELECT * FROM users WHERE email=?', (email,))
            if not user or user['blocked'] or not check_password_hash(user['password'], password):
                abort(401, 'Проверьте данные для входа или доступ к аккаунту')
            session.clear()
            session.permanent = True
            session.update(uid=user['id'], version=user['version'])
            return {}
        if action == 'logout':
            session.clear()
            return {}
        if not me:
            abort(401, 'Войдите в аккаунт')
        uid = me['id']
        if action in ('approve', 'reject', 'block', 'unblock') and not me['admin']:
            abort(403)
        eid = number(d,'event',1,2**53) if 'event' in d else None
        if action == 'pay':
            if not payments:
                abort(503, 'Магазин пока не подключён')
            return checkout(cfg, uid,eid)
        if action == 'verify':
            if not payments:
                abort(503)
            reconcile(cfg, one("SELECT * FROM orders WHERE user=? AND status='pending' AND event IS ?", (uid,eid)))
            return {}
        if action == 'profile':
            color = field(d, 'color', 7)
            if not re.fullmatch('#[a-fA-F0-9]{6}', color):
                abort(400)
            pic = me['avatar']
            if 'avatar' in d:
                pic = avatar(d['avatar']) if d['avatar'] else None
            db().execute('UPDATE users SET name=?,city=?,bio=?,cover=?,color=?,avatar=? WHERE id=?',
                         (field(d,'name',36), field(d,'city',60,False), field(d,'bio',300,False),
                          number(d,'cover',0,5), color, pic, uid))
        elif action == 'password':
            if not isinstance(d.get('old'),str) or not check_password_hash(me['password'],d['old']):
                abort(403, 'Неверный текущий пароль')
            _, password = credentials(dict(email=me['email'], password=d.get('password')))
            db().execute('UPDATE users SET password=?,version=version+1 WHERE id=?',
                         (generate_password_hash(password), uid))
            session['version'] += 1
        elif action in ('create', 'resubmit'):
            if me['until'] <= now():
                abort(403, 'Создание доступно с активной подпиской')
            genre = field(d,'genre',32)
            if genre not in GENRES:
                abort(400)
            values = (field(d,'title',70),genre,field(d,'city',60),field(d,'place',100),
                      number(d,'date',now()+1000,now()+730*DAY),number(d,'cap',1,5000),
                      field(d,'description',1500),number(d,'art',0,5))
            values += (number(d,'price',0,100000) if 'price' in d else 0,)
            if action == 'create':
                db().execute("""INSERT INTO events(title,genre,city,place,date,cap,description,art,price,owner)
                             VALUES(?,?,?,?,?,?,?,?,?,?)""", (*values,uid))
            else:
                changed = db().execute("""UPDATE events SET title=?,genre=?,city=?,place=?,date=?,
                    cap=?,description=?,art=?,price=?,status='pending',reason=''
                    WHERE id=? AND owner=? AND status IN ('rejected','pending')""",
                    (*values,number(d,'id',1,2**53),uid)).rowcount
                if not changed:
                    abort(409,'Редактирование недоступно')
        elif action in ('block','unblock'):
            db().execute('BEGIN IMMEDIATE')
            target = number(d,'id',1,2**53)
            if not db().execute('UPDATE users SET blocked=?,version=version+1 WHERE id=? AND admin=0 AND email IS NOT NULL',
                                (action=='block',target)).rowcount:
                abort(403)
            if action == 'block':
                db().execute("UPDATE events SET status='canceled',reason='Организатор заблокирован' WHERE owner=? AND date>?",(target,now()))
                db().execute('DELETE FROM bookings WHERE user=? AND event IN (SELECT id FROM events WHERE price=0)',(target,))
        else:
            db().execute('BEGIN IMMEDIATE')
            eid = number(d,'id',1,2**53)
            e = one('SELECT * FROM events WHERE id=?',(eid,))
            if not e:
                abort(404)
            pair = (eid, uid)
            if action in ('approve','reject','cancel'):
                if not me['admin'] and not (action=='cancel' and e['owner']==uid):
                    abort(403)
                if e['status']=='canceled' or (action!='cancel' and e['status']!='pending') or e['date']<=now():
                    abort(409,'Статус события изменился')
                reason = field(d,'reason',200) if action=='reject' else ''
                db().execute('UPDATE events SET status=?,reason=? WHERE id=?',
                             ({'approve':'approved','reject':'rejected','cancel':'canceled'}[action], reason, eid))
            elif action in ('join','leave') and e['price'] and not e['demo']:
                abort(409,'Для платного события нужен билет')
            elif action == 'leave':
                db().execute('DELETE FROM bookings WHERE event=? AND user=?',pair)
            elif action == 'unlike':
                db().execute('DELETE FROM likes WHERE event=? AND user=?',pair)
            elif e['status']!='approved' or e['date']<=now():
                abort(409,'Событие недоступно')
            elif action == 'like':
                db().execute('INSERT OR IGNORE INTO likes VALUES(?,?)',pair)
            elif action == 'join':
                if e['owner']==uid or one('SELECT count(*) FROM bookings WHERE event=?',(eid,))[0]>=e['cap']:
                    abort(409,'Запись недоступна или места закончились')
                db().execute('INSERT OR IGNORE INTO bookings VALUES(?,?)',pair)
            else:
                abort(404)
        db().commit()
        return {}

    @app.cli.command('create-admin')
    @click.argument('email')
    @click.password_option()
    def admin(email, password):
        """Create a new admin using a separate, unused address."""
        g.app_db = cfg['DATABASE']
        email, password = credentials(dict(email=email,password=password))
        if one('SELECT 1 FROM users WHERE email=?',(email,)):
            raise click.ClickException('Этот email уже занят. Используйте отдельный адрес администратора.')
        db().execute('INSERT INTO users(email,password,name,admin) VALUES(?,?,?,1)',
                     (email,generate_password_hash(password),'Администратор'))
        db().commit()
        click.echo('Администратор создан')
    return app


if __name__ == '__main__':
    from waitress import serve
    serve(create_app(), host=os.getenv('HOST','127.0.0.1'), port=int(os.getenv('PORT','3000')),
          max_request_body_size=6*1024*1024)
