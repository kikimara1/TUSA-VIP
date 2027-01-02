"""TUSA VIP v60. Times in the API are UTC milliseconds."""
import attendance
import npd
import legal
import gate
import finance
import settlement
import operations
import recipient as binding_service
import hmac
import json
from flask import redirect
import pyotp
import base64, smtplib, ssl
from email.message import EmailMessage
import binascii
import io
import os
import re
import secrets
import sqlcipher3 as sqlite3
import vault
from flask import current_app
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
LEGAL_REV = legal.REVISION
SCHEMA = """
CREATE TABLE IF NOT EXISTS npd_status(
 user INTEGER PRIMARY KEY,consent INTEGER NOT NULL,revision TEXT NOT NULL,
 checked INTEGER DEFAULT 0,day TEXT DEFAULT '',state TEXT DEFAULT 'new',source TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS mods(user INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS tariffs(id INTEGER PRIMARY KEY,price INTEGER,pro INTEGER,bps INTEGER);
CREATE TABLE IF NOT EXISTS budgets(user INTEGER,year INTEGER,cost INTEGER,outside INTEGER,business INTEGER,PRIMARY KEY(user,year));
CREATE TABLE IF NOT EXISTS checks(user INTEGER PRIMARY KEY,company TEXT,inn TEXT,registry TEXT,status TEXT,reason TEXT,stamp INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS checked_inn ON checks(inn) WHERE status='approved';
CREATE TABLE IF NOT EXISTS venue_review(event INTEGER PRIMARY KEY,capacity INTEGER,flags TEXT,accepted INTEGER,reviewer INTEGER);
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY,user INTEGER,topic TEXT,event INTEGER,closed INTEGER DEFAULT 0,updated INTEGER);
CREATE TABLE IF NOT EXISTS support_replies(id INTEGER PRIMARY KEY,thread INTEGER,staff INTEGER,body TEXT,stamp INTEGER);
CREATE INDEX IF NOT EXISTS reply_thread ON support_replies(thread,id);
CREATE TABLE IF NOT EXISTS discover(user INTEGER PRIMARY KEY,stamp INTEGER);
CREATE TABLE IF NOT EXISTS friends(lo INTEGER,hi INTEGER,sender INTEGER,accepted INTEGER DEFAULT 0,PRIMARY KEY(lo,hi));
CREATE TABLE IF NOT EXISTS invites(sender INTEGER,target INTEGER,event INTEGER,PRIMARY KEY(sender,target,event));
CREATE TABLE IF NOT EXISTS letters(id INTEGER PRIMARY KEY,sender INTEGER,target INTEGER,body TEXT,stamp INTEGER);
CREATE INDEX IF NOT EXISTS letter_pair ON letters(sender,target,id);
CREATE TABLE IF NOT EXISTS venue_changes(event INTEGER PRIMARY KEY,capacity INTEGER,accepted INTEGER);
CREATE TABLE IF NOT EXISTS sale_terms(sale TEXT PRIMARY KEY REFERENCES orders(id), revision TEXT,stamp INTEGER);
CREATE TABLE IF NOT EXISTS acceptances(
 user INTEGER REFERENCES users(id),revision TEXT,kind TEXT,stamp INTEGER,
 PRIMARY KEY(user,revision,kind));
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY,stamp INTEGER NOT NULL,actor INTEGER,action TEXT NOT NULL,subject INTEGER);
CREATE INDEX IF NOT EXISTS audit_stamp ON audit(stamp);


CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT, name TEXT, bio TEXT DEFAULT '',
 city TEXT DEFAULT '', avatar BLOB, cover INTEGER DEFAULT 0, color TEXT DEFAULT '#b5ff60',
 admin INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, version INTEGER DEFAULT 0,
 until INTEGER DEFAULT 0, pro INTEGER DEFAULT 0, verified INTEGER DEFAULT 0,
 trusted INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0, interests TEXT DEFAULT '', music TEXT DEFAULT '',
 avatar_ok INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS factors(user INTEGER PRIMARY KEY,secret TEXT,backup TEXT,tick INTEGER,failures INTEGER DEFAULT 0,pause INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS enrollment(user INTEGER PRIMARY KEY,secret TEXT,expires INTEGER,device TEXT);
CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY,user INTEGER,token TEXT UNIQUE,label TEXT,stamp INTEGER,revision INTEGER,closed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS ignored(user INTEGER,target INTEGER,PRIMARY KEY(user,target));
CREATE TABLE IF NOT EXISTS stories(event INTEGER PRIMARY KEY,body TEXT, approved INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS posters(event INTEGER PRIMARY KEY,image BLOB);
CREATE TABLE IF NOT EXISTS release_times(event INTEGER PRIMARY KEY,stamp INTEGER);
CREATE TABLE IF NOT EXISTS slides(event INTEGER,slot INTEGER,image BLOB,PRIMARY KEY(event,slot));
CREATE TABLE IF NOT EXISTS programs(event INTEGER PRIMARY KEY,info TEXT);
CREATE TABLE IF NOT EXISTS preferences(user INTEGER PRIMARY KEY,frame TEXT,styles TEXT);
CREATE TABLE IF NOT EXISTS presence(event INTEGER,user INTEGER,stamp INTEGER,quiet INTEGER DEFAULT 0,
 locked INTEGER DEFAULT 0,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS muted_reminders(user INTEGER PRIMARY KEY REFERENCES users(id));
CREATE TABLE IF NOT EXISTS reminders(user INTEGER,event INTEGER,start INTEGER,kind TEXT,
 PRIMARY KEY(user,event,start,kind));
CREATE TABLE IF NOT EXISTS handles(user INTEGER PRIMARY KEY,handle TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS replies(message INTEGER PRIMARY KEY REFERENCES chat ON DELETE CASCADE,parent INTEGER REFERENCES chat ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT,event INTEGER,user INTEGER,body TEXT,stamp INTEGER,pinned INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS messages ON chat(event,id);
CREATE TABLE IF NOT EXISTS seen(event INTEGER,user INTEGER,last INTEGER,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS approval(event INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS applicants(event INTEGER,user INTEGER,status TEXT,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS revisions(event INTEGER PRIMARY KEY,title TEXT,description TEXT,place TEXT,date INTEGER);
CREATE TABLE IF NOT EXISTS extras(message INTEGER PRIMARY KEY REFERENCES chat ON DELETE CASCADE,image BLOB,poll TEXT);
CREATE TABLE IF NOT EXISTS responses(message INTEGER REFERENCES chat ON DELETE CASCADE,user INTEGER,kind TEXT,value INTEGER,PRIMARY KEY(message,user,kind));
CREATE TABLE IF NOT EXISTS telegram(sub TEXT PRIMARY KEY,user INTEGER UNIQUE);
CREATE TABLE IF NOT EXISTS backgrounds(user INTEGER PRIMARY KEY,image BLOB);
CREATE TABLE IF NOT EXISTS helpers(event INTEGER,user INTEGER,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS views(event INTEGER,user INTEGER,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS gifts(event INTEGER,sender INTEGER,recipient INTEGER,pass TEXT,PRIMARY KEY(event,sender));
CREATE TABLE IF NOT EXISTS payers(id TEXT PRIMARY KEY,user INTEGER);
CREATE TABLE IF NOT EXISTS community(id INTEGER PRIMARY KEY,event INTEGER,user INTEGER,body TEXT,image BLOB,approved INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS demo_prices(pass TEXT PRIMARY KEY,tier TEXT,amount INTEGER);
CREATE TABLE IF NOT EXISTS submissions(user INTEGER, token TEXT, event INTEGER, PRIMARY KEY(user,token));
CREATE TABLE IF NOT EXISTS report_log(
 id INTEGER PRIMARY KEY AUTOINCREMENT,report INTEGER REFERENCES reports(id) ON DELETE CASCADE,
 actor INTEGER,stamp INTEGER NOT NULL,decision TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS report_trace ON report_log(report,id);
CREATE TABLE IF NOT EXISTS subscription_state(
 user INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL, canceled INTEGER NOT NULL CHECK(canceled IN (0,1)));
CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,event INTEGER,user INTEGER,reason TEXT,closed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS mailcodes(user INTEGER, purpose TEXT, token TEXT, expiry INTEGER, PRIMARY KEY(user,purpose));
CREATE TABLE IF NOT EXISTS follows(user INTEGER,owner INTEGER,PRIMARY KEY(user,owner));
CREATE TABLE IF NOT EXISTS ratings(event INTEGER,user INTEGER,stars INTEGER,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users, title TEXT, genre TEXT,
 city TEXT, place TEXT, date INTEGER, cap INTEGER, description TEXT, art INTEGER,
 status TEXT DEFAULT 'pending', reason TEXT DEFAULT '', lat REAL, lng REAL, private INTEGER DEFAULT 0, promo TEXT DEFAULT '', vip INTEGER DEFAULT 0, early INTEGER DEFAULT 0, promoted INTEGER DEFAULT 0, price INTEGER DEFAULT 0, demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS bookings(
 pass TEXT UNIQUE, used INTEGER DEFAULT 0, company INTEGER DEFAULT 0, event INTEGER REFERENCES events, user INTEGER REFERENCES users, PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS likes(
 event INTEGER REFERENCES events, user INTEGER REFERENCES users, PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS orders(
 id TEXT PRIMARY KEY, user INTEGER REFERENCES users, amount INTEGER, created INTEGER,
 remote TEXT UNIQUE, url TEXT, status TEXT DEFAULT 'pending', paid_at INTEGER, event INTEGER REFERENCES events, code TEXT UNIQUE,tier TEXT DEFAULT 'Standard', refund INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS discounts(
 sale TEXT PRIMARY KEY REFERENCES orders(id) ON DELETE CASCADE,
 promo TEXT NOT NULL, saving INTEGER NOT NULL CHECK(saving>=0));
CREATE TABLE IF NOT EXISTS queue(event INTEGER,user INTEGER,PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY,user INTEGER,event INTEGER,body TEXT,
 stamp INTEGER DEFAULT (unixepoch()*1000),seen INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS inbox ON alerts(user,id);
CREATE TRIGGER IF NOT EXISTS issued AFTER INSERT ON bookings BEGIN
 DELETE FROM queue WHERE user=new.user AND event=new.event;
 INSERT INTO alerts(user,event,body) VALUES(new.user,new.event,'Билет получен · открыт чат');
END;
CREATE TRIGGER IF NOT EXISTS freed AFTER DELETE ON bookings BEGIN
 INSERT INTO alerts(user,event,body) SELECT q.user,q.event,'Освободилось место' FROM queue q JOIN events e ON e.id=q.event WHERE q.event=old.event AND e.status='approved' AND e.date>unixepoch()*1000;
END;
CREATE TRIGGER IF NOT EXISTS released AFTER UPDATE OF status ON orders WHEN old.status='pending' AND new.status='canceled' BEGIN
 INSERT INTO alerts(user,event,body) SELECT q.user,q.event,'Освободилось место' FROM queue q JOIN events e ON e.id=q.event WHERE q.event=new.event AND e.status='approved' AND e.date>unixepoch()*1000;
END;
DROP TRIGGER IF EXISTS decision;
CREATE TRIGGER decision AFTER UPDATE OF status ON events WHEN new.status!=old.status BEGIN
 INSERT INTO alerts(user,event,body) VALUES(new.owner,new.id,CASE new.status WHEN 'scheduled' THEN 'Публикация запланирована' WHEN 'approved' THEN 'Событие опубликовано' WHEN 'rejected' THEN 'Заявка отклонена' WHEN 'canceled' THEN 'Событие отменено' ELSE 'Заявка на проверке' END);
 INSERT INTO alerts(user,event,body) SELECT user,new.id,'Событие отменено' FROM
 (SELECT user FROM bookings WHERE event=new.id UNION SELECT user FROM queue WHERE event=new.id) WHERE new.status='canceled';
 DELETE FROM queue WHERE event=new.id AND new.status='canceled';
END;
CREATE TRIGGER IF NOT EXISTS move_demo_price AFTER UPDATE OF pass ON bookings BEGIN
 UPDATE demo_prices SET pass=new.pass WHERE pass=old.pass;
END;
CREATE TRIGGER IF NOT EXISTS remove_demo_price AFTER DELETE ON bookings BEGIN
 DELETE FROM demo_prices WHERE pass=old.pass;
END;
CREATE TRIGGER IF NOT EXISTS clear_transfer AFTER DELETE ON bookings BEGIN
 DELETE FROM gifts WHERE event=old.event AND sender=old.user;
END;
CREATE TABLE IF NOT EXISTS attempts(ip TEXT, stamp INTEGER);
CREATE INDEX IF NOT EXISTS attempts_by_time ON attempts(stamp);
CREATE INDEX IF NOT EXISTS attempts_by_ip ON attempts(ip,stamp);
CREATE INDEX IF NOT EXISTS ticket_history ON bookings(user,event);
CREATE INDEX IF NOT EXISTS scans_by_event ON bookings(event,used);
CREATE INDEX IF NOT EXISTS sales_by_event ON orders(event,status,user);
CREATE INDEX IF NOT EXISTS events_by_start ON events(status,date);
"""


def now():
    return int(time.time()*1000)


def db():
    if 'db' not in g:
        g.db = vault.connect(g.app_db, current_app.config['DB_KEY'])
    return g.db


def subscription(user):
    row=one('SELECT revision,canceled FROM subscription_state WHERE user=?',(user['id'],))
    return dict(planRevision=row['revision'] if row else 0,
                planCanceled=bool(row and row['canceled'] and user['until']>now()))


def set_subscription(uid,canceled):
    db().execute("""INSERT INTO subscription_state(user,revision,canceled) VALUES(?,1,?)
        ON CONFLICT(user) DO UPDATE SET revision=revision+1,canceled=excluded.canceled""",
        (uid,int(canceled)))


def audit(actor, action, subject=None):
    db().execute('INSERT INTO audit(stamp,actor,action,subject) VALUES(?,?,?,?)',
                 (now(),actor,action,subject if type(subject) is int and 0<subject<=2**53 else None))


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


def valid_inn(value):
    if not value.isascii() or not value.isdigit() or len(set(value))==1:
        return False
    digits=list(map(int,value))
    def checksum(weights):
        return sum(a*b for a,b in zip(weights,digits))%11%10
    if len(digits)==10:
        return checksum([2,4,10,3,5,9,4,6,8])==digits[9]
    return (len(digits)==12 and checksum([7,2,4,10,3,5,9,4,6,8])==digits[10]
            and checksum([3,7,2,4,10,3,5,9,4,6,8])==digits[11])

def credentials(data):
    email = field(data, 'email', 254).lower()
    password = data.get('password')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        abort(400, 'Проверьте email')
    if not isinstance(password, str) or not password.strip() or not 10 <= len(password) <= 128:
        abort(400, 'Пароль должен содержать от 10 до 128 символов')
    return email, password


def avatar(raw,size=(320,320)):
    if not isinstance(raw, str):
        abort(400)
    try:
        data = base64.b64decode(raw, validate=True)
        with Image.open(io.BytesIO(data), formats=['PNG', 'JPEG', 'WEBP']) as photo:
            if photo.width * photo.height > 12000000:
                raise ValueError()
            out = io.BytesIO()
            ImageOps.fit(ImageOps.exif_transpose(photo).convert('RGB'), size).save(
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
    for item in rows("SELECT id,city FROM events WHERE owner=?",(owner,)):
        lat,lng={'Москва':(55.755,37.617),'Казань':(55.795,49.12),'Санкт-Петербург':(59.936,30.325)}[item['city']]
        i=item['id']
        db().execute("UPDATE events SET lat=?,lng=?,vip=price*2,early=CAST(price*0.8 AS INT),promo='PULSE' WHERE id=?",
                     (lat+(i%5-2)*.012,lng+(i%3-1)*.025,i))
    db().commit()


def gateway(cfg, method, path='', resource='payments', **kwargs):
    try:
        response = requests.request(method, 'https://api.yookassa.ru/v3/'+resource+path,
                                    auth=(cfg['SHOP'], cfg['KEY']), timeout=10, **kwargs)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except (requests.RequestException, ValueError):
        abort(502, 'ЮKassa сейчас недоступна. Повторите проверку позже.')


def npd_ready(owner):
    row=one("""SELECT n.state,n.day FROM checks c LEFT JOIN npd_status n ON n.user=c.user
               WHERE c.user=? AND c.registry='НПД'""",(owner,))
    return not row or (row['state']=='yes' and row['day']==npd.day(now()))


def check_npd(actor, admin, data, manual):
    target=number(data,'id',1,2**53)
    if (target!=actor and not admin) or (manual and (not admin or actor==target)):
        abort(403)
    db().execute('BEGIN IMMEDIATE')
    row=one("""SELECT c.inn,n.* FROM checks c JOIN npd_status n ON n.user=c.user
               WHERE c.user=? AND c.registry='НПД' AND c.status IN ('pending','approved')""",(target,))
    if not row:abort(409,'Нет действующей заявки на НПД')
    stamp=now()
    today=npd.day(stamp)
    if data.get('consentStamp')!=row['consent']:abort(409,'Обновите заявку')
    if row['day']==today and row['state']=='yes':
        return dict(status='yes')
    if manual:
        if data.get('checked') is not True or row['state']!='unknown' or row['day']!=today:
            abort(409,'Ручная сверка доступна после сбоя сервиса за сегодня')
        status='yes'
    else:
        if stamp-row['checked']<60000:abort(429,'Повторите через минуту')
        key='npd-'+str(target)
        db().execute('DELETE FROM attempts WHERE ip=? AND stamp<?',(key,stamp-3600000))
        if one('SELECT count(*) FROM attempts WHERE ip=?',(key,))[0]>=6:
            abort(429,'Лимит проверок за час исчерпан')
        db().execute('INSERT INTO attempts(ip,stamp) VALUES(?,?)',(key,stamp))
        db().execute("UPDATE npd_status SET checked=?,state='waiting',day=?,source='api' WHERE user=?",
                     (stamp,today,target))
        db().commit()
        status=npd.lookup(row['inn'],today)
        db().execute('BEGIN IMMEDIATE')
    changed=db().execute("""UPDATE npd_status SET checked=?,day=?,state=?,source=?
        WHERE user=? AND consent=? AND checked=? AND EXISTS(
          SELECT 1 FROM checks WHERE user=? AND inn=? AND status IN ('pending','approved'))""",
        (stamp,today,status,'manual' if manual else 'api',target,row['consent'],
         row['checked'] if manual else stamp,target,row['inn'])).rowcount
    if not changed:abort(409,'Заявка изменилась. Обновите профиль.')
    audit(actor,'npdManual' if manual else 'npdCheck',target)
    db().commit()
    return dict(status=status)


def verified_seller(owner):
    row=one("""SELECT c.company,c.inn,c.registry,s.address,s.contact,s.hours FROM checks c
        JOIN seller_details s ON s.user=c.user JOIN users u ON u.id=c.user
        WHERE c.user=? AND c.status='approved' AND u.trusted AND NOT u.blocked""",(owner,))
    return dict(row) if row else None


def prices(cfg):
    p=one('SELECT price,pro,bps FROM tariffs WHERE id=1')
    return tuple(p) if p else (cfg['PRICE'],cfg['PRO_PRICE'],cfg['FEE_BPS'])


def checkout(cfg, uid, eid=None, options=None):
    # Reuse an unfinished order and the same provider idempotence key on retries.
    db().execute('BEGIN IMMEDIATE')
    order = one("SELECT * FROM orders WHERE user=? AND status='pending' AND event IS ? ORDER BY created DESC", (uid,eid))
    options = options or {}
    tier = field(options,'tier',20,False) or ('Standard' if eid else 'VIP')
    if not eid and tier=='PRO' and not cfg['PROMOTION'] and not order:
        abort(409,'Продвижение временно недоступно')
    if not eid and tier not in ('VIP','PRO'):
        abort(400)
    vip_price,pro_price,bps=prices(cfg)
    amount=pro_price if tier=='PRO' else vip_price
    if not order and not eid and options.get('expectedPrice',amount)!=amount:
        abort(409,'Тариф изменился. Обновите страницу перед оплатой.')
    if eid:
        event = one("SELECT * FROM events WHERE id=? AND status='approved' AND date>? AND demo=0",(eid,now()))
        if not event or event['owner']==uid or not event['price'] or one(
                'SELECT 1 FROM bookings WHERE event=? AND user=?',(eid,uid)):
            abort(409,'Покупка недоступна')
        amount = {'Standard':event['price'],'VIP':event['vip'],'Early Bird':event['early']}.get(tier)
        if not order:
            if not amount or (tier=='Early Bird' and event['date']<=now()+DAY):
                abort(409,'Тариф недоступен')
            base=amount
            promo=field(options,'promo',32,False).upper()
            if promo:
                if promo!=event['promo']:
                    abort(400,'Промокод не подходит')
                amount=max(1,amount*90//100)
            if one("SELECT 1 FROM orders WHERE event=? AND user=? AND status='refunded'",(eid,uid)):
                abort(409,'По событию уже выполнен возврат')
        occupied = one("SELECT count(*) FROM orders WHERE event=? AND status IN ('pending','paid')",(eid,))[0]
        if not order and occupied >= event['cap']:
            abort(409,'Места закончились')
    if order and 'tier' in options and tier!=order['tier']:
        abort(409,'Уже есть заказ на другой тариф. Проверьте статус предыдущего платежа.')
    if order and eid and 'promo' in options:
        recorded=one('SELECT promo FROM discounts WHERE sale=?',(order['id'],))
        intended = amount
        promo = field(options,'promo',32,False).upper()
        if recorded and promo!=recorded['promo']:
            abort(409,'Заказ уже создан с другим промокодом')
        if not recorded and promo and promo != event['promo']:
            abort(400,'Промокод не подходит')
        if promo and amount:
            intended = max(1, amount*90//100)
        if intended != order['amount']:
            abort(409,'Сумма открытого заказа отличается. Проверьте предыдущий платёж.')
    if order and not order['remote'] and order['created'] < now()-DAY:
        abort(409,'Проверка старого заказа требует связи с поддержкой')
    if cfg['LIVE']:
        seller=verified_seller(event['owner']) if eid else dict(company=cfg['OPERATOR'],contact=cfg['CONTACT'])
        if eid and not npd_ready(event['owner']):
            abort(409,'Организатору нужно обновить статус НПД. Продажи приостановлены.')
        if not seller:
            abort(409,'Реквизиты продавца ещё не проверены')
        if options.get('saleRevision')!=cfg['LEGAL_REV']:
            abort(400,'Проверьте актуальные условия покупки')
        if order:
            terms=one('SELECT revision,seller FROM sale_disclosures WHERE sale=?',(order['id'],))
            if not terms or terms['revision']!=cfg['LEGAL_REV'] or json.loads(terms['seller'])!=seller:
                abort(409,'Условия изменились. Проверьте прежний платёж и обратитесь в поддержку.')
    if order and order['url']:
        db().commit()
        return {'url': order['url']}
    if not order:
        key = secrets.token_hex(16)
        db().execute('INSERT INTO orders(id,user,amount,created,event,tier) VALUES(?,?,?,?,?,?)',
                     (key, uid, amount, now(),eid,tier))
        if cfg['RECEIPTS']:
            db().execute('INSERT INTO fiscal(sale,mail,vat) SELECT ?,email,? FROM users WHERE id=?',(key,cfg['VAT'],uid))
        if cfg['LIVE']:
            db().execute('INSERT INTO sale_terms VALUES(?,?,?)',(key,cfg['LEGAL_REV'],now()))
            db().execute('INSERT INTO sale_disclosures VALUES(?,?,?)',(key,cfg['LEGAL_REV'],json.dumps(seller,ensure_ascii=False)))
        if eid:
            if promo:
                db().execute('INSERT INTO discounts VALUES(?,?,?)',(key,promo,base-amount))
            db().execute('INSERT INTO rates(sale,bps) VALUES(?,?)',(key,bps))
        order = one('SELECT * FROM orders WHERE id=?', (key,))
    db().commit()
    tier=order['tier']
    payload = dict(amount=dict(value=f"{order['amount']}.00", currency='RUB'),
                   capture=True, confirmation=dict(type='redirect', return_url=cfg['PUBLIC']+'/?payment='+str(eid or 0)+'&order='+order['id']),
                   description=f'TUSA VIP — билет на событие №{eid}' if eid else f'TUSA {tier} — организатор на 30 дней', metadata={'order': order['id']})
    finance.attach_receipt(db(),order,payload)
    data = gateway(cfg, 'POST', headers={'Idempotence-Key': order['id']}, json=payload)
    confirmation = data.get('confirmation')
    url = confirmation.get('confirmation_url') if isinstance(confirmation,dict) else None
    if data.get('test') is not cfg['TEST_SHOP']:
        abort(409, 'Проверьте режим магазина ЮKassa')
    if not isinstance(data.get('id'),str) or not re.fullmatch(r'[\w-]{1,80}',data['id']):
        abort(502,'Нет номера платежа. Повторите попытку.')
    if data.get('status') in ('succeeded','canceled'):
        db().execute('UPDATE orders SET remote=? WHERE id=? AND remote IS NULL',(data['id'],order['id']))
        db().commit()
        reconcile(cfg,one('SELECT * FROM orders WHERE id=?',(order['id'],)))
        return {'url':payload['confirmation']['return_url']}
    if not isinstance(url,str) or not re.match(r'^https://[a-zA-Z0-9.-]+/',url):
        abort(502, 'Платёжная ссылка недоступна')
    changed = db().execute("UPDATE orders SET remote=?,url=? WHERE id=? AND status='pending' AND remote IS NULL",
                           (data['id'], url, order['id'])).rowcount
    db().commit()
    if not changed:
        # A concurrent retry or an earlier webhook already resolved this order.
        current=one('SELECT status,url FROM orders WHERE id=?',(order['id'],))
        if current['status']!='pending' or not current['url']:
            return {'url':payload['confirmation']['return_url']}
        return {'url':current['url']}
    return {'url': url}


def reconcile(cfg, order, candidate=None):
    if not order or order['status'] != 'pending':
        return
    remote = order['remote'] or candidate
    if not remote:
        return
    data = gateway(cfg, 'GET', '/'+remote)
    if not isinstance(data.get('amount'),dict) or not isinstance(data.get('metadata'),dict):
        abort(502,'Не удалось подтвердить платёж. Повторите проверку позже.')
    amount = data['amount']
    if not (data.get('id') == remote and data.get('metadata', {}).get('order') == order['id']
            and amount.get('currency') == 'RUB' and amount.get('value') == f"{order['amount']}.00"
            and data.get('test') is cfg['TEST_SHOP']):
        abort(409, 'Параметры платежа не совпали. Свяжитесь с организатором сайта.')
    if not order['remote']:
        # A timeout can leave the local order without a provider ID. Only bind
        # it after a verified final response, in the same transaction as issuance.
        if data.get('status')!='canceled' and not (data.get('status')=='succeeded' and data.get('paid') is True):
            abort(503,'ЮKassa ещё не подтвердила итоговый статус платежа')
        changed=db().execute("""UPDATE orders SET remote=? WHERE id=? AND status='pending'
                                AND (remote IS NULL OR remote=?)""",(remote,order['id'],remote)).rowcount
        if not changed:
            if not one('SELECT 1 FROM orders WHERE id=? AND remote=?',(order['id'],remote)):
                abort(409,'Заказ уже связан с другим платежом')
            return
    if data.get('status') == 'canceled':
        db().execute("UPDATE orders SET status='canceled' WHERE id=? AND status='pending'", (order['id'],))
    elif data.get('status') == 'succeeded' and data.get('paid') is True:
        stamp = now()
        db().execute('UPDATE fiscal SET payment=? WHERE sale=?',(data.get('receipt_registration','pending'),order['id']))
        changed = db().execute("UPDATE orders SET status='paid',paid_at=? WHERE id=? AND status='pending'",
                               (stamp, order['id'])).rowcount
        if changed and order['event']:
            event=one('SELECT status FROM events WHERE id=?',(order['event'],))
            if event['status']=='canceled':
                db().execute('UPDATE orders SET refund=1 WHERE id=?',(order['id'],))
                db().execute("INSERT INTO alerts(user,event,body) VALUES(?,?,'Событие отменено. Заявка на возврат создана.')",
                             (order['user'],order['event']))
                db().commit()
                return
            code=secrets.token_hex(12).upper()
            db().execute('INSERT INTO bookings(event,user,pass) VALUES(?,?,?)',(order['event'],order['user'],code))
            db().execute('UPDATE orders SET code=? WHERE id=?',(code,order['id']))
        elif changed:
            set_subscription(order['user'],False)
            db().execute('UPDATE users SET until=max(until,?)+? WHERE id=?', (stamp, 30*DAY, order['user']))
            if order['tier']=='PRO':
                db().execute('UPDATE users SET pro=max(pro,?)+? WHERE id=?',(stamp,30*DAY,order['user']))
    db().commit()


def create_app(options=None):
    app = Flask(__name__, static_folder=None)
    room=(options or {}).get('ROOM')
    directory = Path(options['DATABASE']).parent if room else ROOT/'instance'
    directory.mkdir(mode=0o700, exist_ok=True)
    test_shop = os.getenv('YOOKASSA_TEST') == '1'
    keyfile = directory/('test-secret' if test_shop else 'secret')
    if not keyfile.exists():
        with os.fdopen(os.open(keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
            f.write(secrets.token_bytes(32))
    cfg = app.config
    cfg.update(SECRET_KEY=keyfile.read_bytes(), DATABASE=directory/('test.sqlite' if test_shop else 'site.sqlite'),
               MAX_CONTENT_LENGTH=5*1024*1024, SESSION_COOKIE_SAMESITE='Lax',
               SESSION_COOKIE_NAME='tusa_v6_test' if test_shop else 'tusa_v6', PERMANENT_SESSION_LIFETIME=timedelta(days=14),
               PUBLIC=os.getenv('PUBLIC_URL', '').rstrip('/'), SHOP=os.getenv('YOOKASSA_SHOP_ID'),
               KEY=os.getenv('YOOKASSA_SECRET_KEY'), TEST_SHOP=test_shop,
               PRO_PRICE=int(os.getenv('PRO_PRICE_RUB','999')),
               DM=os.getenv('TUSA_DM')=='1',RECEIPTS=os.getenv('TUSA_RECEIPTS')=='1',VAT=int(os.getenv('TUSA_VAT_CODE','0')),
               FEE_BPS=int(os.getenv('TUSA_FEE_BPS','0')),
               PRICE=int(os.getenv('PRICE_RUB','499')), DEMO=os.getenv('TUSA_DEMO','1')=='1')
    cfg.update(options or {})
    if room and (not cfg['TEST_SHOP'] or not cfg['DEMO'] or cfg['SHOP'] or cfg['KEY'] or cfg['PUBLIC']):
        raise ValueError('Совместное демо требует изолированной тестовой конфигурации')
    custom_db=bool(options and 'DATABASE' in options)
    database=Path(cfg['DATABASE'])
    if database.exists():
        with database.open('rb') as f:
            if f.read(16)==b'SQLite format 3\0':
                raise RuntimeError('Открытая база SQLite. Выполните перенос через vault.py migrate в отдельный файл.')
    keyfile_db=database.with_suffix('.test.key') if custom_db else vault.key_path(cfg['TEST_SHOP'])
    if not custom_db and keyfile_db.is_relative_to(ROOT.parent):
        raise RuntimeError('Вынесите ключ шифрования за пределы репозитория')
    cfg['DB_KEY']=vault.key_for(keyfile_db,create=not database.exists())
    cfg.setdefault('STREET_MAPS',not cfg['PUBLIC'] or os.getenv('TUSA_STREET_MAPS')=='1')
    cfg.setdefault('OPERATOR',os.getenv('TUSA_OPERATOR','').strip())
    cfg.setdefault('ADMIN_2FA', bool(cfg['PUBLIC']) or os.getenv('HOST','127.0.0.1') not in ('127.0.0.1','localhost','::1'))
    cfg['LIVE']=bool(os.getenv('TUSA_LIVE')=='1' and not cfg['TEST_SHOP'])
    if cfg['RECEIPTS'] and cfg['VAT'] not in range(1,13): raise ValueError('TUSA_VAT_CODE')
    if not 0 <= cfg['FEE_BPS'] <= 10000:
        raise ValueError('TUSA_FEE_BPS')
    if not 1 <= cfg['PRO_PRICE'] <= 100000:
        raise ValueError('PRO_PRICE_RUB')
    if not 1 <= cfg['PRICE'] <= 100000:
        raise ValueError('PRICE_RUB')
    if cfg['PUBLIC']:
        parsed = urlparse(cfg['PUBLIC'])
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None or parsed.path or parsed.query or parsed.fragment:
            raise ValueError('PUBLIC_URL must be an HTTPS origin')
    documents=legal.from_env(os.environ,cfg['PUBLIC'],cfg['OPERATOR'])
    revision=cfg['LEGAL_REV']=documents['revision']
    cfg['CONTACT']=documents['contact']
    # Unlabelled paid ranking must not be offered on a public service.
    cfg['PROMOTION']=not cfg['PUBLIC'] or cfg['TEST_SHOP']
    cfg['SESSION_COOKIE_SECURE'] = bool(cfg['PUBLIC'])
    mail=bool(not room and os.getenv('SMTP_HOST') and os.getenv('SMTP_FROM'))
    payments = bool(cfg['SHOP'] and cfg['KEY'] and cfg['SESSION_COOKIE_SECURE'] and
                    (cfg['TEST_SHOP'] or (cfg['LIVE'] and mail and cfg['OPERATOR'] and not cfg['DEMO'])))

    # Keep reconciliation and refunds available if new sales must be suspended.
    new_sales=payments and (cfg['TEST_SHOP'] or (documents['approved'] and cfg['RECEIPTS']
                and cfg['ADMIN_2FA'] and os.getenv('SMTP_USER') and os.getenv('SMTP_PASSWORD')))
    new_sales=bool(new_sales)

    @app.teardown_appcontext
    def close(_):
        conn = g.pop('db', None)
        if conn:
            conn.close()

    with app.app_context():
        g.app_db = cfg['DATABASE']
        if any(col[1]=='thread' for col in db().execute('PRAGMA table_info(replies)')):
            db().execute('ALTER TABLE replies RENAME TO support_replies')
        db().executescript(SCHEMA+finance.SCHEMA+gate.SCHEMA+attendance.SCHEMA+legal.SCHEMA)
        if not any(col[1]=='source' for col in db().execute('PRAGMA table_info(reports)')):
            db().execute("ALTER TABLE reports ADD COLUMN source TEXT NOT NULL DEFAULT 'event'")
            db().execute("UPDATE reports SET source='chat' WHERE reason GLOB 'Чат №[0-9]* · автор №[0-9]* · *'")
            db().commit()
        db().executescript(settlement.SCHEMA+binding_service.SCHEMA)
        if documents['approved']:
            db().execute('INSERT OR IGNORE INTO legal_versions VALUES(?,?,?)',
                         (revision,now(),json.dumps(documents,ensure_ascii=False)))
            db().commit()
        gate.prune(db(),now())
        if cfg['DEMO']:
            seed()

    dummy_hash=generate_password_hash(secrets.token_urlsafe(32))

    gate.install(app,db,lambda:now(),audit)
    attendance.install(app,db,lambda:now(),revision)
    legal.install(app,documents)

    @app.before_request
    def setup():
        g.app_db = cfg['DATABASE']
        if request.endpoint=='receive_scan':
            g.user=None
            return
        if request.method == 'POST' and request.path != '/payments/webhook':
            if request.headers.get('Sec-Fetch-Site')=='cross-site':
                abort(403)
            if cfg['PUBLIC'] and request.headers.get('Origin') not in (None,cfg['PUBLIC']):
                abort(403)
            if not request.is_json or request.headers.get('X-Tusa') != '2':
                abort(403, 'Обновите страницу')
        if session.get('uid') is None:
            g.user=None
        else:
            g.user = one('SELECT * FROM users WHERE id=? AND version=? AND blocked=0',
                     (session.get('uid'), session.get('version')))

        if g.user:
            device=one('SELECT stamp FROM devices WHERE user=? AND token=? AND closed=0 AND revision=?',
                       (g.user['id'],session.get('device'),session['version']))
            if (not device or device['stamp']<now()-14*DAY or
                    (cfg['ADMIN_2FA'] and g.user['admin'] and not session.get('second_ok'))):
                g.user=None
                session.clear()

        if request.method=='GET' and request.endpoint in ('legal_page','legal_text'):
            return
        if room and not g.user:
            if request.path in ('/','/venues'):
                return send_from_directory(ROOT,'room.html')
            if not (request.path in ('/room.js','/api/enterRoom','/posters.webp') or request.path.startswith('/assets/')):
                abort(401,'Войдите в тестовую комнату')

    def start_login(user):
        session.clear()
        if one('SELECT 1 FROM factors WHERE user=?',(user['id'],)):
            session.update(challenge=user['id'],revision=user['version'],deadline=now()+300000)
            return {'challenge':True}
        if user['admin'] and cfg['ADMIN_2FA']:
            abort(403,'Настройте второй шаг для администратора с консоли сервера.')
        return issue_device(user)

    def issue_device(user, second_ok=False):
        device=secrets.token_urlsafe(32)
        uid=user['id']
        previous=one('SELECT id FROM devices WHERE user=?',(uid,))
        if previous:
            db().execute("INSERT INTO alerts(user,event,body) VALUES(?,0,'Безопасность · новый вход в аккаунт')",(uid,))
        audit(uid,'login2' if second_ok else 'login')
        db().execute('DELETE FROM audit WHERE stamp<?',(now()-90*DAY,))
        db().execute('DELETE FROM devices WHERE stamp<?',(now()-90*DAY,))
        db().execute('DELETE FROM enrollment WHERE expires<?',(now(),))
        db().execute('DELETE FROM mailcodes WHERE expiry<?',(now(),))
        agent=request.user_agent.string
        os_name=next((x for x in ('Android','iPhone','iPad','Windows','Macintosh','Linux') if x in agent),'Устройство')
        browser=next((name for token,name in [('Edg/','Edge'),('Firefox/','Firefox'),('Chrome/','Chrome'),('Safari/','Safari')] if token in agent),'Браузер')
        db().execute('INSERT INTO devices(user,token,label,stamp,revision) VALUES(?,?,?,?,?)',
                     (user['id'],device,browser+' · '+os_name,now(),user['version']))
        db().commit()
        session.clear()
        session.permanent=True
        session.update(uid=user['id'],version=user['version'],device=device,second_ok=second_ok)
        return {}

    def rotate(uid):
        db().execute('UPDATE users SET version=version+1 WHERE id=?',(uid,))
        session['version']+=1
        db().execute('UPDATE devices SET revision=? WHERE token=?',(session['version'],session['device']))

    @app.after_request
    def security(response):
        tiles=" https://tile.openstreetmap.org" if cfg['STREET_MAPS'] else ""
        response.headers['Content-Security-Policy'] = ("default-src 'self'; img-src 'self' data: blob:"+tiles+"; media-src 'self' blob:; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        response.headers['X-Frame-Options']='DENY'
        response.headers['Cross-Origin-Resource-Policy']='same-origin'
        response.headers['Cross-Origin-Opener-Policy']='same-origin-allow-popups'
        response.headers['X-Permitted-Cross-Domain-Policies']='none'
        response.headers['Permissions-Policy']='camera=(self), geolocation=(self), microphone=()'
        if cfg['PUBLIC']:
            response.headers['Strict-Transport-Security']='max-age=31536000'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Cache-Control'] = 'no-store' if request.path != '/posters.webp' else 'public,max-age=3600'
        return response

    from werkzeug.exceptions import HTTPException

    @app.errorhandler(HTTPException)
    def error(exc):
        if request.method=='GET' and request.accept_mimetypes.best=='text/html' and exc.code in (403,404):
            title='Страница не найдена' if exc.code==404 else 'Доступ ограничен'
            return f'''<!doctype html><html lang="ru"><meta charset="utf-8">
              <meta name="viewport" content="width=device-width, initial-scale=1">
              <title>{title} · TUSA VIP</title><style>
              body{{background:radial-gradient(ellipse at top left,#30224b,#0d0e14 65%);min-height:100vh;
              display:grid;place-items:center;margin:0;color:white;font:18px Arial;text-align:center}}
              b{{color:#c0ff52;font-size:58px}}a{{display:inline-block;background:#c0ff52;
              padding:14px 22px;color:#101115;text-decoration:none;border-radius:32px}}
              </style><main><b>{exc.code}</b><h1>{title}</h1><a href="/">Открыть афишу</a></main></html>''',exc.code
        return {'error': exc.description}, exc.code

    telegram=bool(cfg['PUBLIC'] and os.getenv('TELEGRAM_CLIENT_ID') and os.getenv('TELEGRAM_CLIENT_SECRET'))
    if telegram:
        from authlib.integrations.flask_client import OAuth
        client=OAuth(app).register('telegram',client_id=os.environ['TELEGRAM_CLIENT_ID'],
            client_secret=os.environ['TELEGRAM_CLIENT_SECRET'],
            server_metadata_url='https://oauth.telegram.org/.well-known/openid-configuration',
            client_kwargs={'scope':'openid profile','code_challenge_method':'S256'})

        @app.get('/telegram')
        def start_telegram():
            session['link_uid']=g.user['id'] if g.user else None
            return client.authorize_redirect(cfg['PUBLIC']+'/telegram/callback')

        @app.get('/telegram/callback')
        def finish_telegram():
            token=client.authorize_access_token()
            sub=token['userinfo']['sub']
            target=session.pop('link_uid',None)
            if target:
                if not g.user or target!=g.user['id']: abort(403)
                try:
                    db().execute('INSERT INTO telegram VALUES(?,?)',(sub,target))
                    db().commit()
                except sqlite3.IntegrityError:
                    abort(409,'Telegram уже привязан')
            else:
                user=one('SELECT u.* FROM users u JOIN telegram t ON t.user=u.id WHERE t.sub=? AND NOT u.blocked',(sub,))
                if not user: abort(403,'Сначала привяжите Telegram в личном кабинете')
                if start_login(user).get('challenge'): return redirect('/?second=1')
            return redirect('/')

    @app.get('/manifest.webmanifest')
    @app.get('/sw.js')
    def install():
        return send_from_directory(ROOT,request.path[1:])

    @app.get('/')
    @app.get('/venues')
    def index():
        return send_from_directory(ROOT, 'index.html')

    @app.get('/assets/<path:name>')
    def assets(name):
        return send_from_directory(ROOT/'assets',name)

    @app.get('/room.js')
    def room_script():
        if not room: abort(404)
        return send_from_directory(ROOT,'room.js')

    @app.get('/app.js')
    def javascript():
        return send_from_directory(ROOT, 'app.js')

    @app.get('/posters.webp')
    def cover():
        return send_from_directory(ROOT, 'posters.webp')

    def publication(uid):
        # A missing receipt (also when upgrading from a legacy version) never authorizes publication.
        last=one('SELECT revision,mask FROM public_choices WHERE user=? ORDER BY id DESC LIMIT 1',(uid,))
        return last['mask'] if last and last['revision']==revision else 0

    def set_publication(uid,mask):
        stamp=now()
        db().execute('INSERT INTO public_choices(user,revision,stamp,mask) VALUES(?,?,?,?)',
                     (uid,revision,stamp,mask))
        db().execute('UPDATE users SET hidden=? WHERE id=?',(not mask,uid))
        db().execute('INSERT OR REPLACE INTO acceptances VALUES(?,?,?,?)',
                     (uid,revision,'publish' if mask else 'hide',stamp))

    @app.get('/avatar/<int:uid>')
    def picture(uid):
        if uid>2**53:abort(404)
        user = one('SELECT avatar,avatar_ok,hidden FROM users WHERE id=? AND blocked=0',(uid,))
        if not user or not user['avatar']:abort(404)
        if not (g.user and (g.user['admin'] or g.user['id']==uid)):
            if not user['avatar_ok']:abort(404)
            if user['hidden'] or not publication(uid)&legal.PROFILE_FIELDS['photo']:
                if not g.user:abort(404)
                viewer=g.user['id']
                if not one("""SELECT 1 FROM discover d JOIN discover v ON v.user=?
                        WHERE d.user=? AND NOT EXISTS(SELECT 1 FROM ignored
                        WHERE (user=? AND target=?) OR (user=? AND target=?))""",
                        (viewer,uid,uid,viewer,viewer,uid)):abort(404)
        return app.response_class(user['avatar'], mimetype='image/webp')

    @app.get('/slide/<int:eid>/<int:slot>')
    def slide(eid,slot):
        row=one('SELECT image,status,owner FROM slides JOIN events ON event=id WHERE id=? AND slot=?',(eid,slot))
        if not row or (row['status']!='approved' and not (g.user and (g.user['admin'] or g.user['id']==row['owner']))):
            abort(404)
        return app.response_class(row['image'],mimetype='image/webp')

    @app.get('/poster/<int:eid>')
    def poster(eid):
        row=one("SELECT image,status,owner FROM posters JOIN events ON event=id WHERE id=?",(eid,))
        if not row or (row['status']!='approved' and not (g.user and (g.user['admin'] or g.user['id']==row['owner']))):
            abort(404)
        return app.response_class(row['image'],mimetype='image/webp')

    @app.get('/media/<int:mid>')
    def media(mid):
        if not g.user: abort(401)
        uid=g.user['id']
        row=one('''SELECT x.image FROM extras x JOIN chat c ON c.id=x.message JOIN events e ON e.id=c.event
        JOIN users author ON author.id=c.user
        WHERE c.id=? AND e.status='approved' AND NOT author.blocked
        AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user)
        AND (e.owner=? OR ? OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?))''',
        (mid,uid,uid,g.user['admin'],uid))
        if not row or not row[0]: abort(404)
        return app.response_class(row[0],mimetype='image/webp')

    @app.route('/chat/<int:eid>',methods=['GET','POST'])
    def chat(eid):
        if not g.user:
            abort(401)
        uid=g.user['id']
        db().execute('BEGIN IMMEDIATE')
        event=one('SELECT * FROM events WHERE id=?',(eid,))
        if not event or event['status']!='approved':
            abort(403)
        mod=event['owner']==uid or g.user['admin']
        if not mod and not one('SELECT 1 FROM bookings WHERE event=? AND user=?',(eid,uid)):
            abort(403,'Для доступа нужен билет')
        db().execute('''INSERT INTO presence(event,user,stamp) VALUES(?,?,?)
            ON CONFLICT(event,user) DO UPDATE SET stamp=excluded.stamp''',(eid,uid,now()))
        access=one('SELECT * FROM presence WHERE event=? AND user=?',(eid,uid))
        archived=now()>event['date']+7*DAY
        if request.method=='POST':
            data=request.get_json()
            if not isinstance(data,dict):
                abort(400)
            op=data.get('op')
            if op=='announce':
                if event['owner']!=uid or event['date']<=now(): abort(403)
                body=field(data,'body',500)
                db().execute('UPDATE chat SET pinned=0 WHERE event=?',(eid,))
                db().execute('INSERT INTO chat(event,user,body,stamp,pinned) VALUES(?,?,?,?,1)',(eid,uid,body,now()))
                db().execute("INSERT INTO alerts(user,event,body) SELECT user,event,'Объявление организатора · откройте чат' FROM bookings WHERE event=?",(eid,))
            elif op=='quiet':
                db().execute('UPDATE presence SET quiet=? WHERE event=? AND user=?',
                             (int(data.get('value') is True),eid,uid))
            elif op in ('silence','flag'):
                mid=number(data,'id',1,2**53)
                msg=one('SELECT * FROM chat WHERE id=? AND event=?',(mid,eid))
                if not msg or msg['user']==uid: abort(400)
                if op=='flag':
                    reason=field(data,'reason',180)
                    text=f"Чат №{mid} · автор №{msg['user']} · {reason} · {msg['body'][:250]}"
                    db().execute("INSERT INTO reports(event,user,reason,source) VALUES(?,?,?,'chat')",(eid,uid,text))
                else:
                    if not mod or msg['user']==event['owner'] or one('SELECT admin FROM users WHERE id=?',(msg['user'],))[0]:
                        abort(403)
                    until=now()+DAY if data.get('value') is True else 0
                    db().execute('''INSERT INTO presence(event,user,stamp,locked) VALUES(?,?,0,?)
                        ON CONFLICT(event,user) DO UPDATE SET locked=excluded.locked''',(eid,msg['user'],until))
            elif not mod and one('SELECT count(*) FROM chat WHERE user=? AND stamp>?',(uid,now()-10000))[0]>=8:
                abort(429,'Слишком много сообщений. Подождите 10 секунд.')
            elif access['locked']>now() and not mod:
                abort(403,'Отправка сообщений временно ограничена')
            elif data.get('op') in ('delete','pin','unpin'):
                if not mod: abort(403)
                mid=number(data,'id',1,2**53)
                if not one('SELECT 1 FROM chat WHERE event=? AND id=?',(eid,mid)): abort(404)
                if data['op']=='unpin':
                    db().execute('UPDATE chat SET pinned=0 WHERE event=? AND id=?',(eid,mid))
                elif data['op']=='delete':
                    db().execute('DELETE FROM chat WHERE event=? AND id=?',(eid,mid))
                else:
                    db().execute('UPDATE chat SET pinned=(id=?) WHERE event=?',(mid,eid))
            elif archived:
                abort(409,'Чат в архиве')
            elif data.get('op') in ('reaction','vote'):
                mid=number(data,'id',1,2**53)
                item=one('SELECT poll FROM chat LEFT JOIN extras ON id=message WHERE id=? AND event=?',(mid,eid))
                if not item: abort(404)
                kind=data['op']
                count=3 if kind=='reaction' else len(json.loads(item['poll'] or '[]'))
                value=number(data,'value',0,count-1)
                args=(mid,uid,kind,value)
                if not db().execute('DELETE FROM responses WHERE message=? AND user=? AND kind=? AND value=?',args).rowcount:
                    db().execute('INSERT OR REPLACE INTO responses VALUES(?,?,?,?)',args)
            else:
                mid=db().execute('INSERT INTO chat(event,user,body,stamp) VALUES(?,?,?,?)',(eid,uid,field(data,'body',800),now())).lastrowid
                handles=set(re.findall(r'(?<![\w@])@([a-z][a-z0-9_]{2,23})\b',data['body'].lower()))
                for handle in sorted(handles)[:10]:
                    db().execute('''INSERT INTO alerts(user,event,body)
                        SELECT u.id,?,'Вас упомянули в чате' FROM users u JOIN handles h ON h.user=u.id
                        WHERE h.handle=? AND u.id!=? AND NOT u.hidden AND NOT u.blocked
                        AND (u.id=? OR EXISTS(SELECT 1 FROM bookings WHERE event=? AND user=u.id))
                        AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=u.id AND target=?) AND NOT EXISTS(SELECT 1 FROM presence WHERE event=? AND user=u.id AND quiet)''',
                        (eid,handle,uid,event['owner'],eid,uid,eid))
                if data.get('reply'):
                    parent=number(data,'reply',1,2**53)
                    if not one('SELECT 1 FROM chat WHERE id=? AND event=? AND id<?',(parent,eid,mid)):
                        abort(400,'Сообщение уже недоступно')
                    db().execute('INSERT INTO replies VALUES(?,?)',(mid,parent))
                poll=data.get('poll',[])
                if not isinstance(poll,list) or (poll and not 2<=len(poll)<=6) or any(not isinstance(x,str) or not 1<=len(x.strip())<=60 for x in poll): abort(400,'Нужно 2–6 вариантов до 60 символов')
                pic=avatar(data['image'],(800,600)) if data.get('image') else None
                if pic or poll:
                    db().execute('INSERT INTO extras VALUES(?,?,?)',(mid,pic,json.dumps(poll)))
        items=rows("""SELECT c.id,u.name,c.body,u.admin AS staff,c.user AS author,
            (SELECT locked FROM presence WHERE event=c.event AND user=c.user) AS locked,
            (SELECT substr(p.body,1,100) FROM replies r JOIN chat p ON p.id=r.parent JOIN users author ON author.id=p.user WHERE r.message=c.id AND NOT author.blocked AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=p.user)) AS quote,c.stamp,c.pinned,c.user=? AS mine FROM chat c
            JOIN users u ON u.id=c.user WHERE c.event=? AND NOT u.blocked AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user) ORDER BY pinned DESC,c.id DESC LIMIT 100""",(uid,uid,eid,uid))
        parents={r['message']:r['parent'] for r in rows(
            'SELECT message,parent FROM replies WHERE message IN ('+','.join('?' for _ in items)+')',
            tuple(m['id'] for m in items))} if items else {}
        for m in items:
            if m['quote']: m['reply']=parents.get(m['id'])
            extra=one('SELECT image IS NOT NULL,poll FROM extras WHERE message=?',(m['id'],))
            if extra: m.update(image=bool(extra[0]),poll=json.loads(extra[1]))
            m['counts']=rows('SELECT kind,value,count(*) AS n,max(user=?) AS mine FROM responses WHERE message=? GROUP BY kind,value',(uid,m['id']))
        db().execute('INSERT INTO seen VALUES(?,?,?) ON CONFLICT(event,user) DO UPDATE SET last=max(last,excluded.last)',(eid,uid,max((m['id'] for m in items),default=0)))
        db().commit()
        online=one('''SELECT count(*) FROM presence p JOIN users u ON u.id=p.user
            WHERE event=? AND stamp>? AND NOT u.blocked AND (u.id=? OR u.admin OR EXISTS
            (SELECT 1 FROM bookings WHERE event=p.event AND user=p.user))''',(eid,now()-25000,event['owner']))[0]
        quiet=one('SELECT quiet FROM presence WHERE event=? AND user=?',(eid,uid))[0]
        return dict(items=items,mod=bool(mod),archived=archived,online=online,quiet=bool(quiet),
                    locked=access['locked'] if not mod else 0)

    @app.post('/chat/<int:eid>/search')
    def chat_search(eid):
        """Search one bounded slice of visible chat history without changing presence/read status."""
        if not g.user: abort(401)
        uid=g.user['id']
        data=request.get_json()
        if not isinstance(data,dict): abort(400)
        query=field(data,'query',80).casefold().replace('ё','е')
        if len(query)<2: abort(400,'Введите минимум два символа')
        before=number(data,'before',1,2**53) if 'before' in data else 2**53
        db().execute('BEGIN')
        event=one('SELECT owner,status FROM events WHERE id=?',(eid,))
        if not event or event['status']!='approved': abort(403)
        if event['owner']!=uid and not g.user['admin'] and not one(
                'SELECT 1 FROM bookings WHERE event=? AND user=?',(eid,uid)):
            abort(403,'Для доступа нужен билет')
        # Bounded by 400 visible messages per call. Continue from the oldest inspected ID.
        batch=rows('''SELECT c.id,u.name,c.body,c.stamp,
            (SELECT substr(p.body,1,100) FROM replies r JOIN chat p ON p.id=r.parent
             JOIN users author ON author.id=p.user WHERE r.message=c.id AND NOT author.blocked
             AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=p.user)) AS quote,
            x.poll FROM chat c JOIN users u ON u.id=c.user LEFT JOIN extras x ON x.message=c.id
            WHERE c.event=? AND c.id<? AND NOT u.blocked
            AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user)
            ORDER BY c.id DESC LIMIT 401''',(uid,eid,before,uid))
        matches=[]
        seen=0
        for item in batch[:400]:
            seen+=1
            item['poll']=json.loads(item['poll'] or '[]')
            haystack=' '.join((item['name'],item['body'],item['quote'] or '',*item['poll'])).casefold().replace('ё','е')
            if query in haystack: matches.append(item)
            if len(matches)==30: break
        next_before=batch[seen-1]['id'] if seen and seen<len(batch) else None
        return dict(items=matches,nextBefore=next_before,searched=seen)

    @app.get('/background')
    def background():
        if not g.user: abort(401)
        row=one('SELECT image FROM backgrounds WHERE user=?',(g.user['id'],))
        if not row: abort(404)
        return app.response_class(row[0],mimetype='image/webp')

    @app.get('/gallery/<int:pid>')
    def gallery(pid):
        uid=g.user['id'] if g.user else 0
        if uid and one('SELECT 1 FROM mods WHERE user=?',(uid,)):
            img=one('SELECT image FROM community WHERE id=? AND NOT approved AND user!=?',(pid,uid))
            if img and img[0]:return app.response_class(img[0],mimetype='image/webp')
        row=one("""SELECT c.image,c.approved FROM community c JOIN events e ON e.id=c.event JOIN users u ON u.id=c.user
            WHERE c.id=? AND NOT u.blocked AND (e.status='approved' OR ?)
            AND (NOT e.private OR ? OR e.owner=? OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?))""",
            (pid,bool(g.user and g.user['admin']),bool(g.user and g.user['admin']),uid,uid))
        if not row or not row[0] or not (row[1] or g.user and g.user['admin']): abort(404)
        return app.response_class(row[0],mimetype='image/webp')

    @app.get('/api')
    def state():
        gate.prune(db(),now())
        if one("SELECT 1 FROM events JOIN release_times ON id=event WHERE status='scheduled' AND stamp<=?",(now(),)):
            db().execute("UPDATE events SET status='approved' WHERE status='scheduled' AND id IN (SELECT event FROM release_times WHERE stamp<=?)",(now(),))
            db().commit()
        me = g.user
        uid = me['id'] if me else 0
        admin = bool(me and me['admin'])
        muted=bool(uid and one('SELECT 1 FROM muted_reminders WHERE user=?',(uid,)))
        if uid:
            stamp=now()
            due=rows('''SELECT e.id,e.date FROM events e JOIN bookings b ON b.event=e.id
                WHERE b.user=? AND e.status='approved' AND e.date>? AND e.date<=?''',(uid,stamp,stamp+DAY))
            surveys={row['event']:row['finish'] for row in settlement.surveys(db(),uid,stamp)}
            notices=[] if muted else [(eid,end,settlement.PROMPT) for eid,end in surveys.items()]
            for event in ([] if muted else due):
                hours=2 if event['date']-stamp<=DAY//12 else 24
                notices.append((event['id'],event['date'],f'До начала осталось не больше {hours} ч'))
            plan=subscription(me)
            if not plan['planCanceled'] and stamp<me['until']<=stamp+3*DAY:
                notices.append((0,me['until'],'Подписка закончится в ближайшие 3 дня'))
            for target,start,body in notices:
                if db().execute('INSERT OR IGNORE INTO reminders VALUES(?,?,?,?)',(uid,target,start,body)).rowcount:
                    db().execute('INSERT INTO alerts(user,event,body) VALUES(?,?,?)',(uid,target,body))
            if notices: db().commit()
        vip_price,pro_price,bps=prices(cfg)
        result = dict(room=bool(room),streetMaps=cfg['STREET_MAPS'],legalRevision=revision,operator=cfg['OPERATOR'],promotion=cfg['PROMOTION'],live=cfg['LIVE'],mutedReminders=muted,telegram=telegram,mail=mail,price=vip_price,proPrice=pro_price,feeBps=bps, payments=new_sales, test=cfg['TEST_SHOP'], me=None,
                      events=rows("""SELECT e.*,clock.hours AS duration,clock.finish AS endsAt,EXISTS(SELECT 1 FROM posters WHERE event=e.id) AS poster,u.name AS host,(SELECT handle FROM handles WHERE user=u.id) AS handle,u.hidden,u.trusted,
                      CASE WHEN EXISTS(SELECT 1 FROM subscription_state s WHERE s.user=u.id AND s.canceled)
                           THEN 0 ELSE u.pro END AS pro,
                      (u.avatar IS NOT NULL AND u.avatar_ok=1) AS photo,
                      (SELECT round(avg(r.stars),1) FROM ratings r JOIN events ev ON ev.id=r.event WHERE ev.owner=e.owner) AS rating,
                      (SELECT count(*) FROM bookings WHERE event=e.id AND company>0) AS companions,
                      u.bio,u.color,u.cover,
                      EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?) AS joined,
                      EXISTS(SELECT 1 FROM likes WHERE event=e.id AND user=?) AS liked,
                      (SELECT pass FROM bookings WHERE event=e.id AND user=?) AS ticket,
                      EXISTS(SELECT 1 FROM orders WHERE event=e.id AND user=? AND status='pending') AS waiting,
                      e.cap-(SELECT count(*) FROM bookings WHERE event=e.id)
                      -(SELECT count(*) FROM orders WHERE event=e.id AND status='pending') AS remaining
                      FROM events e JOIN users u ON e.owner=u.id JOIN show_clock clock ON clock.id=e.id WHERE
                      (e.demo=0 OR ?) AND ((e.status='approved' AND e.date>?) OR e.owner=? OR ?
                      OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?)
                      OR (e.status='approved' AND e.date>=? AND EXISTS(SELECT 1 FROM helpers WHERE event=e.id AND user=?)))
                      ORDER BY e.date""", (uid, uid, uid, uid, cfg['DEMO'], now(), uid, admin, uid,now()-DAY,uid)))
        author="""CASE WHEN NOT u.hidden AND
          (SELECT revision=? AND mask&1 FROM public_choices WHERE user=u.id ORDER BY id DESC LIMIT 1)
          THEN u.name ELSE 'Гость' END AS name"""
        result['recaps']=rows(f'''SELECT c.id,c.body,e.title,{author},c.image IS NOT NULL AS photo
          FROM community c JOIN events e ON e.id=c.event JOIN users u ON u.id=c.user
          WHERE c.approved AND NOT u.blocked AND e.status='approved' AND e.date<=?
          AND NOT e.private AND (e.demo=0 OR ?) ORDER BY c.id DESC LIMIT 12''',(revision,now(),cfg['DEMO']))
        result['stories']=rows("""SELECT e.id,e.title,e.art,e.date,s.body,s.approved FROM stories s
          JOIN events e ON e.id=s.event JOIN users u ON e.owner=u.id WHERE e.status='approved'
          AND u.blocked=0 AND (s.approved=1 OR ?) AND
          (NOT e.private OR ? OR e.owner=? OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?))
          ORDER BY e.date DESC LIMIT 50""",(admin,admin,uid,uid))
        reputation={}
        for e in result['events']:
            if uid and e['id'] in surveys:e['surveyDue']=True
            key=(e['id'],uid)
            if e['owner'] not in reputation:
                stats=dict(one('''SELECT count(*) AS finished,coalesce(sum(e.status='canceled'),0) AS canceled
                    FROM events e JOIN show_clock c ON e.id=c.id WHERE e.owner=? AND NOT e.private AND NOT e.demo
                    AND (e.status='canceled' OR (e.status='approved' AND c.finish<=?))''',(e['owner'],now())))
                score=one('''SELECT count(DISTINCT r.user),avg(r.stars) FROM ratings r JOIN events ev ON ev.id=r.event
                    JOIN bookings b ON b.event=r.event AND b.user=r.user JOIN users v ON v.id=r.user
                    JOIN show_clock c ON c.id=r.event WHERE ev.owner=? AND ev.status='approved' AND NOT ev.private
                    AND NOT ev.demo AND b.used>0 AND NOT v.blocked AND c.finish<=?''',(e['owner'],now()))
                stats.update(voters=score[0],score=round(score[1],1) if score[1] else None,
                    reliable=bool(e['trusted'] and stats['finished']-stats['canceled']>=5 and score[0]>=10 and score[1]>=4.5
                    and stats['canceled']*10<=stats['finished']))
                reputation[e['owner']]=stats
            e['hostStats']=reputation[e['owner']]
            e['rating']=e['hostStats']['score']
            e['slideCount']=one('SELECT count(*) FROM slides WHERE event=?',(e['id'],))[0]
            if uid==e['owner'] or admin:
                review=one('SELECT capacity,flags,reviewer FROM venue_review WHERE event=?',(e['id'],))
                if review: e.update(dict(review))
                release=one('SELECT stamp FROM release_times WHERE event=?',(e['id'],))
                if release: e['releaseAt']=release[0]
            program=one('SELECT info FROM programs WHERE event=?',(e['id'],))
            if program: e.update(json.loads(program[0]))
            e['quiet']=bool(one('SELECT 1 FROM presence WHERE event=? AND user=? AND quiet',key))
            e['helper']=bool(e['status']=='approved' and e['date']>=now()-DAY and one('SELECT 1 FROM helpers WHERE event=? AND user=?',key))
            e['incoming']=[r['sender'] for r in rows('SELECT sender FROM gifts WHERE event=? AND recipient=?',key)]
            e['sent']=bool(one('SELECT 1 FROM gifts WHERE event=? AND sender=?',key))
            e['posts']=rows(f"""SELECT c.id,c.body,c.image IS NOT NULL AS photo,
                {author} FROM community c JOIN users u ON u.id=c.user
                WHERE c.event=? AND c.approved AND NOT u.blocked ORDER BY c.id DESC""",(revision,e['id'])) if (
                    not e['private'] or admin or e['owner']==uid or e['joined']) else []
            if e['owner']==uid or admin:
                e['helpers']=rows('SELECT u.id,u.name FROM helpers h JOIN users u ON u.id=h.user WHERE h.event=?',(e['id'],))
                e['views']=one('SELECT count(*) FROM views WHERE event=?',(e['id'],))[0]
                e['tickets']=one('SELECT count(*) FROM bookings WHERE event=?',(e['id'],))[0]
            e['approval']=bool(one('SELECT 1 FROM approval WHERE event=?',(e['id'],)))
            application=one('SELECT status FROM applicants WHERE event=? AND user=?',key)
            e['application']=application[0] if application else None
            if admin or uid==e['owner']:
                e['revision']=next(iter(rows('SELECT r.*,v.capacity FROM revisions r LEFT JOIN venue_changes v ON v.event=r.event WHERE r.event=?',(e['id'],))),None)
                e['requests']=rows("SELECT a.user,u.name FROM applicants a JOIN users u ON a.user=u.id WHERE a.event=? AND a.status='pending'",(e['id'],))
            e['queued']=bool(uid and one('SELECT 1 FROM queue WHERE event=? AND user=?',key))
            if e['status']=='approved' and (e['joined'] or e['owner']==uid):
                e['unread']=one('SELECT count(*) FROM chat c JOIN users author ON author.id=c.user WHERE NOT author.blocked AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user) AND c.event=? AND c.user!=? AND c.id>coalesce((SELECT last FROM seen WHERE event=? AND user=?),0)',(uid,e['id'],uid,e['id'],uid))[0]
            if e['owner']!=uid and not admin:
                e.pop('promo')
                if e['private'] and not ((e['joined'] or e['helper']) and e['status']=='approved'):
                    e.update(place='Адрес после получения билета',lat=None,lng=None)
            public=0 if e.pop('hidden') else publication(e['owner'])
            if not public&legal.PROFILE_FIELDS['bio']:e['bio']=''
            if not public&legal.PROFILE_FIELDS['handle']:e['handle']=None
            if not public&legal.PROFILE_FIELDS['photo']:e['photo']=False
            if not public&legal.PROFILE_FIELDS['name'] and not admin and e['owner']!=uid:
                if not (e['demo'] and e['host']=='TUSA • Демо'):
                    e['host']='Организатор №'+str(e['owner'])
            if e['price'] and e['status']=='approved' and e['trusted'] and not e['demo']:
                e['seller']=verified_seller(e['owner'])
            e['promoted']=bool(cfg['PROMOTION'] and e['promoted'] and e.pop('pro')>now())
            e.pop('pro',None)
            if e['joined']:
                e.update(dict(one('SELECT used,company FROM bookings WHERE event=? AND user=?',key)))
                if e['demo']:
                    simulated=one('SELECT tier,amount AS demoAmount FROM demo_prices WHERE pass=?',(e['ticket'],))
                    if simulated: e.update(dict(simulated))
                if e['status']=='approved' and e['date']>now():
                    e['meetCounts']=[0,0,0]
                    for slot in rows("SELECT company,count(*) AS n FROM bookings WHERE event=? AND company BETWEEN 1 AND 3 GROUP BY company",(e['id'],)):
                        e['meetCounts'][slot['company']-1]=slot['n']
                    if e['company']:
                        e['group']=[r['name'] for r in rows("""SELECT u.name FROM bookings b JOIN users u ON u.id=b.user
                            WHERE b.event=? AND b.company=? AND u.blocked=0
                            AND NOT EXISTS(SELECT 1 FROM ignored WHERE (user=? AND target=u.id) OR (target=? AND user=u.id))
                            ORDER BY b.user""",(e['id'],e['company'],uid,uid))]
            if e['joined'] or e['waiting']:
                purchase=one("SELECT tier,amount,refund FROM orders WHERE event=? AND user=? AND status IN ('paid','pending')",key)
                if purchase:
                    e.update(dict(purchase))
            if e['owner']==uid or admin:
                # Report settled amounts before commission, including retained partial refunds.
                e['breakdown']=rows("""SELECT tier, count(*) AS sold, sum(amount) AS gross,
                    sum(CASE WHEN status='refunded' THEN coalesce(p.rub,o.amount) ELSE 0 END) AS returned,
                    count(d.sale) AS discounted, coalesce(sum(d.saving),0) AS savings
                    FROM orders o LEFT JOIN discounts d ON d.sale=o.id
                    LEFT JOIN partial_returns p ON p.sale=o.id
                    WHERE event=? AND status IN ('paid','refunded') GROUP BY tier ORDER BY tier""",(e['id'],))
                e['income']=sum(r['gross']-r['returned'] for r in e['breakdown'])
                e['scanned']=one('SELECT count(*) FROM bookings WHERE event=? AND used>0',(e['id'],))[0]
        if me:
            result['atVenue']=rows('SELECT event,expires FROM at_venue WHERE user=? AND expires>?',(uid,now()))
            result['accepted']=rows('SELECT kind,revision,stamp FROM acceptances WHERE user=? ORDER BY stamp DESC',(uid,))
            result['factor']=bool(one('SELECT 1 FROM factors WHERE user=?',(uid,)))
            result['devices']=rows('''SELECT id,label,stamp,token=? AS current,
                    (closed=0 AND revision=? AND stamp>?) AS active FROM devices
                    WHERE user=? ORDER BY id DESC LIMIT 50''',(session['device'],session['version'],now()-14*DAY,uid))
            result['ignored']=rows('SELECT u.id,u.name FROM users u JOIN ignored i ON u.id=i.target WHERE i.user=?',(uid,))
            result['prefs']=dict(one('SELECT frame,styles FROM preferences WHERE user=?',(uid,)) or {})
            result['myHandle']=one('SELECT coalesce((SELECT handle FROM handles WHERE user=?),"")',(uid,))[0]
            result['background']=bool(one('SELECT 1 FROM backgrounds WHERE user=?',(uid,)))
            result['linked']=bool(one('SELECT 1 FROM telegram WHERE user=?',(uid,)))
            result['followers']=one('SELECT count(*) FROM follows WHERE owner=?',(uid,))[0]
            result['alerts']=rows("SELECT a.*,coalesce(e.title,CASE WHEN a.body LIKE 'Подписка%' THEN 'Подписка' WHEN a.body LIKE 'Безопасность%' THEN 'Вход в профиль' ELSE 'Финансы' END) AS title FROM alerts a LEFT JOIN events e ON a.event=e.id WHERE a.user=? ORDER BY a.id DESC LIMIT 50",(uid,))
            result['following']=[r['owner'] for r in rows('SELECT owner FROM follows WHERE user=?',(uid,))]
            result['me'] = {k: me[k] for k in ('id','name','bio','city','email','admin','until','cover','color','hidden','music','interests','pro','trusted','verified','avatar_ok')}
            result['me'].update(plan)
            if not admin and one('SELECT 1 FROM mods WHERE user=?',(uid,)):
                result['moderation']=rows('''SELECT c.id,c.body,c.image IS NOT NULL AS photo,e.title FROM community c
                    JOIN events e ON e.id=c.event WHERE NOT c.approved AND c.user!=? ORDER BY c.id''',(uid,))
            result['me']['photo'] = bool(me['avatar'])
            visible=0 if me['hidden'] else publication(uid)
            result['publicFields']=[name for name,bit in legal.PROFILE_FIELDS.items() if bit&visible]
            result['me']['hidden']=not bool(visible)
            result['orders'] = rows('''SELECT o.id,o.event,o.tier,o.amount,o.created,o.status,o.refund,e.title,
                (SELECT rub FROM partial_returns WHERE sale=o.id) AS partial,
                (SELECT payment FROM fiscal WHERE sale=o.id) AS receipt,
                (SELECT refund FROM fiscal WHERE sale=o.id) AS refundReceipt
                FROM orders o LEFT JOIN events e ON e.id=o.event
                WHERE coalesce((SELECT user FROM payers WHERE id=o.id),o.user)=? ORDER BY o.created DESC''',(uid,))
        if admin:
            result['ops']=operations.overview(db())
            result['users'] = rows('SELECT id,name,EXISTS(SELECT 1 FROM mods WHERE user=users.id) moderator,until,blocked,admin,trusted,avatar IS NOT NULL AS photo,avatar_ok FROM users WHERE email IS NOT NULL')
            backups=sorted(vault.backup_dir(cfg['DATABASE']).glob('daily-*.tusabak'))
            result['safety']=dict(
                cipher=one('PRAGMA cipher_version')[0],https=cfg['SESSION_COOKIE_SECURE'],
                mandatory=cfg['ADMIN_2FA'],backupError=cfg.get('BACKUP_ERROR',False),
                lastBackup=int(backups[-1].stat().st_mtime*1000) if backups else None,
                failures=one("SELECT count(*) FROM audit WHERE action='failed' AND stamp>?",(now()-DAY,))[0],
                blocked=one('SELECT count(*) FROM users WHERE blocked AND email IS NOT NULL')[0],
                audit=rows("SELECT stamp,actor,action,subject FROM audit WHERE action NOT IN ('login','login2','failed') ORDER BY id DESC LIMIT 40"))
            result['community']=rows('SELECT c.id,c.event,c.body,c.image IS NOT NULL AS photo,c.approved,e.title FROM community c JOIN events e ON e.id=c.event ORDER BY c.approved,c.id DESC')
            result['totals']=dict(one("SELECT coalesce(sum(CASE WHEN event IS NULL THEN amount ELSE 0 END),0) subscriptions,coalesce(sum(CASE WHEN event IS NOT NULL THEN amount ELSE 0 END),0) tickets,count(*) sales FROM orders WHERE status='paid'"))
            result['reports']=rows("""SELECT r.*,e.title FROM reports r LEFT JOIN events e ON r.event=e.id
                WHERE closed=0 ORDER BY r.id DESC""")
            result['reviewLog']=rows("""SELECT l.report AS id,l.actor,l.stamp,l.decision,r.closed,r.event,r.source,r.reason,e.title
                FROM report_log l JOIN reports r ON r.id=l.report LEFT JOIN events e ON r.event=e.id
                ORDER BY l.id DESC LIMIT 50""")
            result['refunds']=rows('''SELECT o.id,o.event,o.remote,coalesce((SELECT rub FROM partial_returns WHERE sale=o.id),o.amount) AS amount,o.amount AS original,e.title,e.status AS eventStatus,
                coalesce(p.user,o.user) AS payer,j.token IS NOT NULL AS started,j.remote AS job
                FROM orders o JOIN events e ON e.id=o.event LEFT JOIN payers p ON p.id=o.id
                LEFT JOIN refund_jobs j ON j.sale=o.id WHERE o.refund=1 AND o.status='paid' ORDER BY o.created''')
            result['settlements']=settlement.reviews(db(),now())
            result['transfers']=rows('''SELECT t.*,u.name,(SELECT last4 FROM recipients WHERE user=t.owner) AS last4 FROM transfers t JOIN users u ON u.id=t.owner
                ORDER BY (t.status IN ('requested','processing')) DESC,t.id DESC''')
            settlement.flag_holds(db(),result['transfers'],result['settlements'])
            for t in result['transfers']:
                if cfg['LIVE'] and t['status'] in ('requested','processing'):
                    t['suspended']=t['suspended'] or not (npd_ready(t['owner']) and verified_seller(t['owner']))
            result['fees']=one("SELECT coalesce(sum(fee),0) FROM settlement_sales WHERE status='paid' AND refund!=1")[0]
            result['sales'] = rows('SELECT user,amount,status,created FROM orders ORDER BY created DESC LIMIT 100')
        if room and admin:
            result['roomAccess']=dict(pin=room['pin'],urls=room['urls'])
        if uid:
            result['npdDay']=npd.day(now())
            result['checks']=rows('''SELECT c.*,u.name,s.address,s.contact,s.hours,n.state AS npdState,
                n.day AS npdDay,n.source AS npdSource,n.consent AS consentStamp FROM checks c JOIN users u ON u.id=c.user
                LEFT JOIN npd_status n ON n.user=c.user
                LEFT JOIN seller_details s ON s.user=c.user WHERE c.user=? OR ? ORDER BY c.stamp DESC''',(uid,admin))
        if uid:
            result['cases']=rows("""SELECT c.*,u.name FROM cases c JOIN users u ON u.id=c.user WHERE c.user=? OR ?
                ORDER BY c.closed,c.updated DESC""",(uid,admin))
            for item in result['cases']:
                item['messages']=rows('SELECT staff,body,stamp FROM support_replies WHERE thread=? ORDER BY id',(item['id'],))
        if uid:
            result['dm']=cfg['DM']
            result['discover']=bool(one('SELECT 1 FROM discover WHERE user=?',(uid,)))
            if result['discover']:
                result['people']=rows("""SELECT u.id,u.name,u.color,u.bio,u.city,u.interests,u.avatar_ok AND u.avatar IS NOT NULL AS photo,
                   f.sender,f.accepted,h.handle FROM discover d JOIN users u ON u.id=d.user LEFT JOIN handles h ON h.user=u.id
                   LEFT JOIN friends f ON f.lo=min(u.id,?) AND f.hi=max(u.id,?) WHERE u.id!=? AND NOT u.blocked
                   AND NOT EXISTS(SELECT 1 FROM ignored WHERE (user=? AND target=u.id) OR (target=? AND user=u.id))
                   ORDER BY f.sender IS NULL, u.city=? DESC,d.stamp DESC""",(uid,uid,uid,uid,uid,me['city']))
                result['invites']=rows("""SELECT i.sender,i.event FROM invites i JOIN events e ON i.event=e.id
                    WHERE i.target=? AND e.status='approved' AND e.date>?""",(uid,now()))
        return result

    def leave_circle(uid):
        db().execute('DELETE FROM discover WHERE user=?',(uid,))
        db().execute('DELETE FROM friends WHERE lo=? OR hi=?',(uid,uid))
        for table in ('invites','letters'):
            db().execute(f'DELETE FROM {table} WHERE sender=? OR target=?',(uid,uid))

    def drop_friend(uid,target):
        db().execute('DELETE FROM friends WHERE lo=? AND hi=?',sorted((uid,target)))
        for table in ('invites','letters'):
            db().execute(f'DELETE FROM {table} WHERE (sender=? AND target=?) OR (target=? AND sender=?)',(uid,target,uid,target))

    @app.get('/api/hosts/<int:eid>')
    def public_host(eid):
        if not 0<eid<=2**53: abort(404)
        uid=g.user['id'] if g.user else 0
        stamp=now()
        ref=one("""SELECT e.owner FROM events e JOIN users u ON e.owner=u.id
            WHERE e.id=? AND e.status='approved' AND NOT u.blocked AND (NOT e.demo OR ?)
            AND (e.date>? OR NOT e.private OR e.owner=? OR EXISTS(
                SELECT 1 FROM bookings WHERE event=e.id AND user=?))""",(eid,cfg['DEMO'],stamp,uid,uid))
        if not ref: abort(404)
        owner=ref['owner']
        history=rows("""SELECT title,genre,city,date FROM events
            WHERE owner=? AND date<=? AND status='approved' AND NOT private
            AND (NOT demo OR ?) ORDER BY date DESC LIMIT 20""",(owner,stamp,cfg['DEMO']))
        reviews=rows("""SELECT e.title,c.body,e.date,(SELECT stars FROM ratings WHERE event=c.event AND user=c.user) stars FROM community c JOIN events e ON c.event=e.id
            JOIN users u ON c.user=u.id JOIN bookings b ON b.event=e.id AND b.user=c.user
            WHERE c.approved AND NOT u.blocked AND e.status='approved' AND e.owner=?
            AND c.user!=e.owner AND NOT e.private AND b.used>0 AND e.date<=? AND (NOT e.demo OR ?)
            AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user)
            ORDER BY c.id DESC LIMIT 20""",(owner,stamp,cfg['DEMO'],uid))
        count=one("SELECT count(*) FROM follows f JOIN users u ON f.user=u.id WHERE owner=? AND NOT blocked",(owner,))[0]
        photos=rows('''SELECT c.id,e.title FROM community c JOIN events e ON e.id=c.event JOIN users u ON u.id=c.user
            JOIN show_clock k ON k.id=e.id WHERE c.approved AND c.image IS NOT NULL AND NOT e.private AND NOT e.demo
            AND e.owner=? AND e.status='approved' AND k.finish<=? AND NOT u.blocked
            AND NOT EXISTS(SELECT 1 FROM ignored WHERE user=? AND target=c.user)
            AND (c.user=e.owner OR EXISTS(SELECT 1 FROM bookings WHERE user=c.user AND event=e.id AND used>0))
            ORDER BY c.id DESC LIMIT 24''',(owner,stamp,uid))
        return dict(history=history,reviews=reviews,followers=count,photos=photos)

    @app.get('/api/trends/<int:eid>')
    def event_trends(eid):
        if not g.user or not 0<eid<=2**53: abort(403)
        db().execute('BEGIN')
        if not one('SELECT 1 FROM events WHERE id=? AND owner=?',(eid,g.user['id'])):
            abort(403)
        # Aggregate on the server. No ticket, order or identity leaves this route.
        start=now()-31*DAY
        sales=rows("""SELECT (o.paid_at/60000)*60000 AS stamp,count(*) AS paid,
             sum(o.amount-CASE WHEN o.status='refunded' THEN coalesce(p.rub,o.amount) ELSE 0 END) AS net
             FROM orders o LEFT JOIN partial_returns p ON p.sale=o.id
             WHERE o.event=? AND o.paid_at>=? AND o.status IN ('paid','refunded')
             GROUP BY (o.paid_at/60000)""",(eid,start))
        entries=rows("""SELECT (used/60000)*60000 AS stamp, count(*) AS visits
             FROM bookings WHERE event=? AND used>=? GROUP BY (used/60000)""",(eid,start))
        return dict(points=sales+entries)

    @app.get('/api/finance')
    @app.get('/api/finance.csv')
    def financial_report():
        if not g.user: abort(401,'Войдите в аккаунт')
        db().execute('BEGIN')
        if request.path.endswith('.csv'):
            return finance.csv_report(db(),g.user['id'],now())
        report=finance.statement(db(),g.user['id'],now())
        uid=g.user['id']
        report['binding']=binding_service.info(db(),uid,cfg['PUBLIC'] and not room)
        report['budgets']=rows('SELECT year,cost,outside,business FROM budgets WHERE user=?',(uid,))
        report['entries']=rows("""SELECT s.title,s.paid_at AS stamp,s.gross,s.status,s.refund,s.fee,
          CASE WHEN s.status='refunded' THEN coalesce(p.rub*100,s.gross) ELSE 0 END AS returned
          FROM settlement_sales s LEFT JOIN partial_returns p ON s.id=p.sale
          WHERE s.owner=? ORDER BY s.paid_at DESC""",(uid,))
        return dict(report,owner=uid)

    @app.get('/api/guests/<int:eid>')
    def guests(eid):
        if not g.user or not 0<eid<=2**53: abort(403)
        db().execute('BEGIN')
        uid=g.user['id']
        event=one('SELECT id,owner,status,date,cap,title FROM events WHERE id=?',(eid,))
        if not event: abort(403)
        if event['owner']!=uid:
            abort(403,'Список гостей доступен только создателю события')
        stamp=now()
        regulars=rows('''SELECT u.name,count(*) AS visits FROM bookings b
            JOIN users u ON u.id=b.user JOIN events e ON e.id=b.event
            WHERE e.owner=? AND b.used>0 AND NOT u.blocked
            GROUP BY b.user HAVING count(*)>=2 ORDER BY visits DESC''',(uid,))
        guests=rows(gate.TICKETS+' WHERE b.event=? ORDER BY u.name,b.user',(eid,))
        counts={key:sum(g['status']==key for g in guests) for key in ('admitted','waiting','restricted')}
        return {'regulars':regulars,'guests':guests,'title':event['title'],'capacity':event['cap'],
                'counts':counts,'stamp':stamp,'scanOpen':gate.is_open(db(),event,stamp)}

    @app.post('/payments/webhook')
    def webhook():
        if not payments:
            abort(503)
        data = request.get_json()
        if not isinstance(data, dict) or not isinstance(data.get('object'), dict):
            abort(400)
        if data.get('event')=='refund.succeeded':
            payment_id=field(data['object'],'payment_id',80)
            order=one("SELECT * FROM orders WHERE remote=? AND status='paid' AND event IS NOT NULL",(payment_id,))
            if order: finance.check_return(db(),order,cfg,gateway)
            return '',204
        remote = field(data['object'], 'id', 80)
        order=one('SELECT * FROM orders WHERE remote=?', (remote,))
        if not order and data.get('event') in ('payment.succeeded','payment.canceled'):
            # Notification metadata is only a lookup hint. The provider has to
            # confirm the full order independently in reconcile().
            metadata=data['object'].get('metadata')
            key=metadata.get('order') if isinstance(metadata,dict) else None
            if isinstance(key,str) and re.fullmatch(r'[0-9a-f]{32}',key) and re.fullmatch(r'[a-zA-Z0-9_-]+',remote):
                order=one("SELECT * FROM orders WHERE id=? AND status='pending' AND remote IS NULL",(key,))
        reconcile(cfg, order, remote)
        return '', 200

    def account_change(action,uid,d,me):
        if action=='disableFactor' and me['admin'] and cfg['ADMIN_2FA']:
            abort(403,'Для администратора второй шаг обязателен')
        if action=='revokeDevice':
            db().execute('UPDATE devices SET closed=1 WHERE id=? AND user=? AND token!=?',
                         (number(d,'id',1,2**53),uid,session['device']))
        elif action in ('setupFactor','enableFactor','disableFactor','erase'):
            limit_key='account-'+str(uid)
            db().execute('DELETE FROM attempts WHERE stamp<?',(now()-600000,))
            if one('SELECT count(*) FROM attempts WHERE ip=?',(limit_key,))[0]>=12:
                abort(429,'Попробуйте через 10 минут')
            db().execute('INSERT INTO attempts VALUES(?,?)',(limit_key,now()))
            db().commit()
            if not isinstance(d.get('password'),str) or len(d['password'])>128 or not check_password_hash(me['password'],d['password']):
                abort(400,'Проверьте пароль')
            db().execute('BEGIN IMMEDIATE')
            factor=one('SELECT * FROM factors WHERE user=?',(uid,))
            audit(uid,action)
            if action=='setupFactor':
                if factor: abort(409)
                secret=pyotp.random_base32()
                db().execute('INSERT OR REPLACE INTO enrollment VALUES(?,?,?,?)',(uid,secret,now()+600000,session['device']))
                db().commit()
                return dict(secret=secret,uri=pyotp.TOTP(secret).provisioning_uri(me['email'],issuer_name='TUSA VIP'))
            if action=='enableFactor':
                entry=one('SELECT * FROM enrollment WHERE user=? AND expires>? AND device=?',(uid,now(),session['device']))
                if factor or not entry: abort(409,'Начните настройку заново')
                if not pyotp.TOTP(entry['secret']).verify(field(d,'code',6)): abort(400,'Неверный код')
                backup=secrets.token_hex(12)
                db().execute('INSERT INTO factors(user,secret,backup,tick) VALUES(?,?,?,?)',
                             (uid,entry['secret'],generate_password_hash(backup),now()//30000))
                db().execute('DELETE FROM enrollment WHERE user=?',(uid,))
                rotate(uid)
                db().commit()
                return {'backup':backup}
            if factor and not pyotp.TOTP(factor['secret']).verify(field(d,'code',6)):
                abort(400,'Неверный код')
            if action=='erase':
                ledger=finance.statement(db(),uid,now())
                if any(ledger[key] for key in ('balance','held','reserved','reviewing')):
                    abort(409,'Сначала завершите расчёты по билетам в разделе «Финансы».')
                if me['admin'] or one("""SELECT 1 FROM events e WHERE e.date>? AND e.status!='canceled'
                    AND (e.owner=? OR EXISTS(SELECT 1 FROM bookings WHERE event=e.id AND user=?))""",(now(),uid,uid)) or one(
                    "SELECT 1 FROM orders WHERE user=? AND (status='pending' OR refund=1)",(uid,)):
                    abort(409,'Сначала завершите события, билеты, платежи и возвраты. Администратор удаляется отдельно.')
                leave_circle(uid)
                set_publication(uid,0)
                db().execute('DELETE FROM support_replies WHERE thread IN (SELECT id FROM cases WHERE user=?)',(uid,))
                db().execute('DELETE FROM cases WHERE user=?',(uid,))
                for table in ('checks','recipients','mods','budgets','npd_status','seller_details','muted_reminders','telegram','mailcodes','preferences','handles','backgrounds','devices','chat','community','follows','alerts','applicants','helpers','presence','queue','enrollment'):
                    db().execute(f'DELETE FROM {table} WHERE user=?',(uid,))
                db().execute("""UPDATE users SET name='Удалённый профиль',email=NULL,password='',avatar=NULL,
                    blocked=1,hidden=1,bio='',city='',interests='',music='',trusted=0,version=version+1 WHERE id=?""",(uid,))
                session.clear()
            else:
                rotate(uid)
            db().execute('DELETE FROM factors WHERE user=?',(uid,))
        elif action=='ignore':
            target=number(d,'id',1,2**53)
            if target==uid or not one('SELECT 1 FROM users WHERE id=?',(target,)): abort(400)
            if d.get('undo'):
                db().execute('DELETE FROM ignored WHERE user=? AND target=?',(uid,target))
            else:
                drop_friend(uid,target)
                db().execute('INSERT OR IGNORE INTO ignored VALUES(?,?)',(uid,target))
        else:
            abort(404)
        db().commit()
        return {}

    @app.post('/api/<action>')
    def change(action):
        d = request.get_json()
        if not isinstance(d, dict):
            abort(400)
        me = g.user
        if room:
            if action=='enterRoom':
                code=field(d,'code',60)
                if d.get('adult') is not True:abort(400,'Подтвердите возраст')
                ip='room:'+str(request.remote_addr)
                db().execute('BEGIN IMMEDIATE')
                db().execute('DELETE FROM attempts WHERE stamp<?',(now()-600000,))
                if one('SELECT count(*) FROM attempts WHERE ip=?',(ip,))[0]>=15:
                    abort(429,'Слишком много попыток. Подождите 10 минут.')
                manager=request.remote_addr=='127.0.0.1' and hmac.compare_digest(code.encode(),room['host'].encode())
                if not manager and not hmac.compare_digest(code.encode(),room['pin'].encode()):
                    db().execute('INSERT INTO attempts VALUES(?,?)',(ip,now()))
                    db().commit()
                    abort(403,'Код не подходит. Проверьте код у ведущего.')
                if me:abort(409,'Сначала выйдите из профиля')
                number_users=one('SELECT count(*) FROM users')[0]
                if not manager and number_users>=100:abort(409,'Комната заполнена')
                role='Ведущий' if manager else field(d,'name',24)
                user=db().execute("""INSERT INTO users(name,email,admin,hidden) VALUES(?,?,?,1)""",
                    (role,f'guest{number_users}@room.invalid',manager)).lastrowid
                return issue_device(one('SELECT * FROM users WHERE id=?',(user,)))
            if action in ('register','login','second','sendmail','reset','password','setupFactor','enableFactor','disableFactor',
                          'applyHost','trust','refuseHost','revokeHost','erase','pay','verify','payoutRequest','payoutSent',
                          'payoutClaim','payoutReject','refundSend','refundDeny','refundCheck','receiptCheck'):
                abort(403,'Недоступно в тестовой комнате')
            if action=='roomPlan':
                tier=field(d,'tier',3)
                if tier not in ('VIP','PRO'):abort(400)
                expiry=now()+30*DAY
                set_subscription(me['id'],False)
                db().execute('UPDATE users SET until=?,pro=max(pro,?) WHERE id=?',(expiry,expiry if tier=='PRO' else 0,me['id']))
                db().commit()
                return dict(message='Тестовая подписка включена без списания')
        if action in ('sendmail','reset'):
            if not mail:
                abort(503,'Почта пока не подключена')
            purpose=field(d,'purpose',12)
            if purpose not in ('reset','verify') or (purpose=='verify' and not me):
                abort(403)
            user=me if purpose=='verify' else one('SELECT * FROM users WHERE email=? AND blocked=0',(field(d,'email',254).lower(),))
            def digest(code):
                value=f"{user['id']}:{purpose}:{code}".encode()
                return hmac.digest(cfg['SECRET_KEY'],value,'sha256').hex()
            if action=='sendmail':
                db().execute('DELETE FROM attempts WHERE stamp<?',(now()-600000,))
                if one('SELECT count(*) FROM attempts WHERE ip=?',(request.remote_addr,))[0]>=15:
                    abort(429)
                db().execute('INSERT INTO attempts VALUES(?,?)',(request.remote_addr,now()))
                db().commit()
                if not user:
                    return {}
                if purpose=='verify' and user['verified']:
                    abort(409,'Почта уже подтверждена')
                token=f'{secrets.randbelow(100000000):08d}'
                stamp=now()
                db().execute('BEGIN IMMEDIATE')
                previous=one('SELECT expiry FROM mailcodes WHERE user=? AND purpose=?',(user['id'],purpose))
                if previous and previous['expiry']>stamp+840000:
                    abort(429,'Повторите отправку через минуту')
                key=digest(token)
                db().execute('INSERT OR REPLACE INTO mailcodes VALUES(?,?,?,?)',(user['id'],purpose,key,stamp+900000))
                db().commit()
                msg=EmailMessage()
                msg['From'],msg['To'],msg['Subject']=os.environ['SMTP_FROM'],user['email'],'TUSA VIP · '+('Код подтверждения почты' if purpose=='verify' else 'Сброс пароля')
                msg.set_content(('Сброс пароля' if purpose=='reset' else 'Подтверждение почты')+' · код на 15 минут: '+token)
                try:
                    with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],int(os.getenv('SMTP_PORT','465')),timeout=10,context=ssl.create_default_context()) as client:
                        if os.getenv('SMTP_USER'):
                            client.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
                        client.send_message(msg)
                except (OSError,KeyError,ValueError):
                    db().execute('DELETE FROM mailcodes WHERE user=? AND purpose=? AND token=?',(user['id'],purpose,key))
                    db().commit()
                    abort(502,'Не удалось отправить письмо. Повторите попытку.')
            else:
                db().execute('DELETE FROM attempts WHERE stamp<?',(now()-600000,))
                if one('SELECT count(*) FROM attempts WHERE ip=?',(request.remote_addr,))[0]>=20:
                    abort(429,'Слишком много попыток. Попробуйте через 10 минут.')
                db().execute('INSERT INTO attempts VALUES(?,?)',(request.remote_addr,now()))
                db().commit()
                if not user or not db().execute('DELETE FROM mailcodes WHERE user=? AND purpose=? AND token=? AND expiry>?',
                    (user['id'],purpose,digest(field(d,'token',32)),now())).rowcount:
                    abort(400,'Код неверный или устарел')
                if purpose=='reset':
                    _,password=credentials(d)
                    db().execute('UPDATE users SET password=?,version=version+1 WHERE id=?',(generate_password_hash(password),user['id']))
                else:
                    db().execute('UPDATE users SET verified=1 WHERE id=?',(user['id'],))
            db().commit()
            return {}
        if action in ('register', 'login'):
            email, password = credentials(d)
            db().execute('DELETE FROM attempts WHERE stamp<?', (now()-600000,))
            if one('SELECT count(*) FROM attempts WHERE ip=?', (request.remote_addr,))[0] >= 20:
                abort(429, 'Слишком много попыток. Попробуйте через 10 минут.')
            attempt=db().execute('INSERT INTO attempts VALUES(?,?)', (request.remote_addr,now())).lastrowid
            db().commit()
            if action == 'register':
                regkey='signup-'+str(request.remote_addr)
                if one('SELECT count(*) FROM attempts WHERE ip=?',(regkey,))[0]>=8:
                    abort(429,'Слишком много регистраций. Попробуйте через 10 минут.')
                if d.get('legalRevision')!=revision or d.get('terms') is not True or d.get('privacy') is not True:
                    abort(400,'Ознакомьтесь с актуальными документами и подтвердите выбор')
                if d.get('adult') is not True:
                    abort(400, 'Необходимо подтверждение 18+')
                try:
                    created=db().execute('INSERT INTO users(email,password,name,hidden) VALUES(?,?,?,1)',
                                 (email, generate_password_hash(password), field(d, 'name', 36)))
                    stamp=now()
                    db().execute('INSERT INTO attempts VALUES(?,?)',(regkey,stamp))
                    db().executemany('INSERT INTO acceptances VALUES(?,?,?,?)',
                                     [(created.lastrowid,revision,k,stamp) for k in ('terms','privacy','adult')])
                    db().commit()
                except sqlite3.IntegrityError:
                    abort(409, 'Этот email уже зарегистрирован')
            user = one('SELECT * FROM users WHERE email=?', (email,))
            valid_password=check_password_hash(user['password'] if user else dummy_hash,password)
            if not user or user['blocked'] or not valid_password:
                audit(None,'failed')
                db().commit()
                abort(401, 'Проверьте данные для входа или доступ к аккаунту')
            db().execute('DELETE FROM attempts WHERE rowid=? AND ip=?',(attempt,request.remote_addr))
            db().commit()
            return start_login(user)
        if action=='logout':
            if me: db().execute('DELETE FROM at_venue WHERE user=?',(me['id'],))
            db().execute('UPDATE devices SET closed=1 WHERE token=?',(session.get('device'),))
            db().commit()
            session.clear()
            return {}
        if action=='second':
            if session.get('deadline',0)<now():
                abort(409,'Время входа истекло. Введите пароль ещё раз.')
            db().execute('BEGIN IMMEDIATE')
            user=one('SELECT * FROM users WHERE id=? AND version=? AND NOT blocked',(session['challenge'],session['revision']))
            factor=one('SELECT * FROM factors WHERE user=?',(session['challenge'],))
            if not user or not factor: abort(409,'Начните вход заново')
            if factor['pause']>now(): abort(429,'Слишком много попыток. Подождите пять минут.')
            code=field(d,'code',40)
            tick=now()//30000
            recovery=len(code)>10 and check_password_hash(factor['backup'],code)
            if recovery and user['admin'] and cfg['ADMIN_2FA']:
                abort(403,'Для восстановления обратитесь к владельцу сервера')
            if recovery:
                db().execute('DELETE FROM factors WHERE user=?',(user['id'],))
                db().execute('UPDATE users SET version=version+1 WHERE id=?',(user['id'],))
                user=one('SELECT * FROM users WHERE id=?',(user['id'],))
            elif tick>factor['tick'] and pyotp.TOTP(factor['secret']).verify(code):
                db().execute('UPDATE factors SET tick=?,failures=0 WHERE user=?',(tick,user['id']))
            else:
                audit(None,'failed')
                failures=factor['failures']+1
                db().execute('UPDATE factors SET failures=?,pause=? WHERE user=?',
                             (failures%5,now()+300000 if failures>=5 else 0,user['id']))
                db().commit()
                abort(400,'Введите новый код из приложения или резервный код')
            return dict(issue_device(user,second_ok=not recovery),recovered=recovery)
        if not me:
            abort(401, 'Войдите в аккаунт')
        uid = me['id']
        if mail and not me['verified'] and action in ('pay','create','resubmit','payoutRequest'):
            abort(403,'Подтвердите почту в профиле')
        if action=='budget':
            db().execute('INSERT OR REPLACE INTO budgets VALUES(?,?,?,?,?)',(uid,number(d,'year',2019,2100),
                         *(number(d,k,0,1000000000) for k in ('cost','outside','business'))))
            db().commit()
            return {}
        if action in ('startBinding','checkBinding'):
            if room:abort(403)
            if action=='startBinding' and (not isinstance(d.get('password'),str) or not check_password_hash(me['password'],d['password'])):
                abort(403,'Проверьте пароль')
            return binding_service.bind(db(),me,action,now(),cfg['PUBLIC'])
        if action in ('setTariffs','toggleMod'):
            if not me['admin'] or room:abort(403)
            db().execute('BEGIN IMMEDIATE')
            if action=='setTariffs':
                db().execute('INSERT OR REPLACE INTO tariffs VALUES(1,?,?,?)',
                    (number(d,'price',1,100000),number(d,'pro',1,100000),number(d,'bps',0,10000)))
            else:
                target=number(d,'id',1,2**53)
                if not one('SELECT 1 FROM users WHERE id=? AND NOT admin AND NOT blocked AND email IS NOT NULL',(target,)):abort(400)
                if d.get('enable') is True:db().execute('INSERT OR IGNORE INTO mods VALUES(?)',(target,))
                else:db().execute('DELETE FROM mods WHERE user=?',(target,))
            audit(uid,action,d.get('id'))
            db().commit()
            return {}
        if action in ('approve', 'reject', 'block', 'unblock') and not me['admin']:
            abort(403)
        eid = number(d,'event',1,2**53) if 'event' in d else None
        if action in ('ignore','setupFactor','enableFactor','disableFactor','revokeDevice','erase'):
            return account_change(action,uid,d,me)
        if action in ('cancelPlan','restorePlan'):
            # No recurring mandate. Keep paid dates intact so undo never extends a term.
            db().execute('BEGIN IMMEDIATE')
            current=one('SELECT id,until FROM users WHERE id=?',(uid,))
            plan=subscription(current)
            cancel=action=='cancelPlan'
            if (number(d,'account',1,2**53)!=uid or
                    number(d,'revision',0,2**53)!=plan['planRevision'] or
                    number(d,'until',0,2**53)!=current['until'] or
                    current['until']<=now() or plan['planCanceled']==cancel):
                abort(409,'Подписка изменилась или истекла. Обновите кабинет.')
            set_subscription(uid,cancel)
            audit(uid,action,uid)
            db().commit()
            return {}
        if action=='endSessions':
            rotate(uid)
            db().commit()
            return {}
        if action=='reminderMode':
            if type(d.get('muted')) is not bool: abort(400)
            if d['muted']:
                db().execute('INSERT OR IGNORE INTO muted_reminders VALUES(?)',(uid,))
            else:
                db().execute('DELETE FROM muted_reminders WHERE user=?',(uid,))
            db().commit()
            return {}
        if action=='read':
            query = 'UPDATE alerts SET seen=1 WHERE user=? AND id=?' if d.get('one') is True else 'UPDATE alerts SET seen=1 WHERE user=? AND id<=?'
            db().execute(query,(uid,number(d,'id',1,2**53)))
            db().commit()
            return {}
        if action in ('publishPost','removePost'):
            db().execute('BEGIN IMMEDIATE')
            if not me['admin'] and not one('''SELECT 1 FROM mods m JOIN community c ON c.id=?
                    WHERE m.user=? AND c.user!=? AND NOT c.approved''',(number(d,'id',1,2**53),uid,uid)):abort(403)
            audit(uid,action,d['id'])
            db().execute('UPDATE community SET approved=1 WHERE id=?' if action=='publishPost' else 'DELETE FROM community WHERE id=?',(number(d,'id',1,2**53),))
            db().commit()
            return {}
        if action in ('checkNpd','manualNpd'):
            if room:abort(403)
            return check_npd(uid,me['admin'],d,action=='manualNpd')
        if action in ('applyHost','trust','refuseHost','revokeHost'):
            db().execute('BEGIN IMMEDIATE')
            if action=='applyHost':
                if cfg['LIVE'] and not me['verified']: abort(403,'Подтвердите почту')
                inn=field(d,'inn',12)
                independent=d.get('kind')=='npd'
                registry='НПД' if independent else field(d,'registry',15)
                if independent:
                    if len(inn)!=12 or d.get('npdConsent') is not True or d.get('legalRevision')!=revision:
                        abort(400,'Нужен ИНН из 12 цифр и согласие на проверку НПД')
                    if mail and not me['verified']:abort(403,'Подтвердите почту')
                length=13 if len(inn)==10 else 15
                if not valid_inn(inn): abort(400,'Проверьте контрольные цифры ИНН')
                if not independent and (not re.fullmatch('[0-9]+',registry) or len(set(registry))==1 or len(registry)!=length
                        or int(registry[:-1])%(11 if length==13 else 13)%10!=int(registry[-1])):
                    abort(400,'Проверьте ОГРН или ОГРНИП и тип ИНН')
                if me['trusted'] or one("SELECT 1 FROM checks WHERE user=? AND status IN ('pending','approved')",(uid,)):
                    abort(409,'Заявка уже принята')
                db().execute('DELETE FROM npd_status WHERE user=?',(uid,))
                if independent:
                    consent_stamp=now()
                    db().execute('INSERT INTO npd_status(user,consent,revision) VALUES(?,?,?)',(uid,consent_stamp,revision))
                db().execute('DELETE FROM seller_details WHERE user=?',(uid,))
                if d.get('disclose') is True:
                    if d.get('legalRevision')!=revision:abort(400,'Проверьте правила для организаторов')
                    address=field(d,'address',258)
                    contact=field(d,'contact',160)
                    if not legal.EMAIL.fullmatch(contact):abort(400,'Укажите рабочую почту для обращений')
                    db().execute('INSERT INTO seller_details VALUES(?,?,?,?,?,?)',
                                 (uid,address,contact,field(d,'hours',100),revision,now()))
                elif cfg['LIVE']:
                    abort(400,'Заполните сведения о продавце для покупателей')
                db().execute("INSERT OR REPLACE INTO checks VALUES(?,?,?,?,'pending','',?)",
                             (uid,field(d,'company',140),inn,registry,now()))
            else:
                target=number(d,'id',1,2**53)
                if not me['admin'] or target==uid: abort(403)
                status={'trust':'approved','refuseHost':'rejected','revokeHost':'revoked'}[action]
                reason=field(d,'reason',240,action!='trust')
                if action=='trust' and d.get('checked') is not True:abort(400,'Подтвердите сверку документов')
                if action=='trust' and not npd_ready(target):
                    abort(409,'Нужна положительная проверка НПД за сегодня')
                if action=='trust' and cfg['LIVE'] and not one('SELECT 1 FROM seller_details WHERE user=?',(target,)):
                    abort(409,'Нужна новая заявка с публичными сведениями о продавце')
                try:
                    changed=db().execute('UPDATE checks SET status=?,reason=?,stamp=? WHERE user=? AND status=?',
                       (status,reason,now(),target,'approved' if action=='revokeHost' else 'pending')).rowcount
                except sqlite3.IntegrityError:
                    abort(409,'Этот ИНН уже подтверждён')
                if not changed and not (action=='revokeHost' and one('SELECT 1 FROM users WHERE id=? AND trusted',(target,))):
                    abort(409,'Проверьте статус заявки')
                db().execute('UPDATE users SET trusted=? WHERE id=?',(action=='trust',target))
                audit(uid,action,target)
                db().execute("INSERT INTO alerts(user,event,body) VALUES(?,0,'Организатор · решение доступно в профиле')",(target,))
            db().commit()
            if action=='applyHost' and independent:
                return check_npd(uid,False,dict(id=uid,consentStamp=consent_stamp),False)
            return {}
        if action in ('supportNew','supportReply','supportClose','supportOpen'):
            db().execute('BEGIN IMMEDIATE')
            if action=='supportNew':
                topic=field(d,'topic',32)
                if topic not in ('Вопрос','Жалоба','Обжалование','Спор','Платёж'): abort(400)
                if eid and not one("SELECT 1 FROM events WHERE id=? AND (owner=? OR status='approved' OR EXISTS(SELECT 1 FROM bookings WHERE event=? AND user=?))",(eid,uid,eid,uid)): abort(404)
                if one('SELECT count(*) FROM cases WHERE user=? AND closed=0',(uid,))[0]>=10: abort(409,'Дождитесь ответа на открытые обращения')
                tid=db().execute('INSERT INTO cases(user,topic,event,updated) VALUES(?,?,?,?)',(uid,topic,eid,now())).lastrowid
            else:
                tid=number(d,'id',1,2**53)
            case=one('SELECT * FROM cases WHERE id=? AND (user=? OR ?)',(tid,uid,me['admin']))
            if not case: abort(404)
            if bool(case['closed'])!=(action=='supportOpen'): abort(409,'Статус изменился. Обновите обращение')
            body={'supportClose':'Обращение закрыто','supportOpen':'Обращение открыто повторно'}.get(action) or field(d,'body',1500)
            db().execute('INSERT INTO support_replies(thread,staff,body,stamp) VALUES(?,?,?,?)',(tid,me['admin'],body,now()))
            db().execute('UPDATE cases SET closed=?,updated=? WHERE id=?',(action=='supportClose',now(),tid))
            if me['admin']:
                db().execute('INSERT INTO alerts(user,event,body) VALUES(?,0,?)',(case['user'],f'Поддержка · обращение №{tid}'))
            else:
                db().execute('INSERT INTO alerts(user,event,body) SELECT id,0,? FROM users WHERE admin=1 AND blocked=0',(f'Поддержка · обращение №{tid}',))
            db().commit()
            return dict(thread=tid)
        if action=='visibility':
            names=d.get('fields')
            if (not isinstance(names,list) or len(names)>len(legal.PROFILE_FIELDS) or
                    not all(isinstance(k,str) and k in legal.PROFILE_FIELDS for k in names)
                    or len(set(names))!=len(names)):abort(400,'Проверьте выбор полей')
            if names and (d.get('legalRevision')!=revision or d.get('consent') is not True):
                abort(400,'Требуется отдельное подтверждение публикации')
            db().execute('BEGIN IMMEDIATE')
            if not one('SELECT 1 FROM users WHERE id=? AND version=? AND NOT blocked',(uid,me['version'])):abort(403)
            set_publication(uid,sum(legal.PROFILE_FIELDS[name] for name in names))
            db().commit()
            return {}
        if action=='circleJoin':
            if d.get('consent') is not True or d.get('legalRevision')!=revision:
                abort(403,'Подтвердите показ профиля только другим участникам поиска')
            db().execute('INSERT OR REPLACE INTO acceptances VALUES(?,?,?,?)',(uid,revision,'discover',now()))
            db().execute('INSERT OR IGNORE INTO discover VALUES(?,?)',(uid,now()))
            db().commit()
            return {}
        if action=='circleQuit':
            db().execute('INSERT OR REPLACE INTO acceptances VALUES(?,?,?,?)',(uid,revision,'discoverOff',now()))
            leave_circle(uid)
            db().commit()
            return {}
        if action in ('befriend','acceptFriend','dropFriend','inviteFriend','sendLetter','readLetters'):
            db().execute('BEGIN IMMEDIATE')
            target=number(d,'id',1,2**53)
            pair=sorted((target,uid))
            if target==uid or one("""SELECT count(*) FROM users u JOIN discover d ON d.user=u.id
                    WHERE u.id IN (?,?) AND NOT u.blocked""",pair)[0]!=2 or one(
                    'SELECT 1 FROM ignored WHERE (user=? AND target=?) OR (user=? AND target=?)',(uid,target,target,uid)): abort(403)
            friend=one('SELECT * FROM friends WHERE lo=? AND hi=?',pair)
            notice=''
            if action=='befriend':
                if friend: abort(409,'Запрос уже существует')
                db().execute('INSERT INTO friends(lo,hi,sender) VALUES(?,?,?)',(*pair,uid))
                notice='Заявка в друзья'
            elif action=='acceptFriend':
                if not friend or friend['sender']!=target or friend['accepted']: abort(409)
                db().execute('UPDATE friends SET accepted=1 WHERE lo=? AND hi=?',pair)
                notice='Заявка принята'
            elif action=='dropFriend':
                drop_friend(uid,target)
            elif not friend or not friend['accepted']: abort(403)
            elif action=='inviteFriend':
                if not one("SELECT 1 FROM events WHERE id=? AND status='approved' AND date>? AND (demo=0 OR ?)",(eid,now(),cfg['DEMO'])): abort(404)
                if not db().execute('INSERT OR IGNORE INTO invites VALUES(?,?,?)',(uid,target,eid)).rowcount: abort(409,'Приглашение уже отправлено')
                notice='Приглашение на событие'
            else:
                if not cfg['DM']: abort(403)
                if action=='readLetters':
                    return dict(messages=rows("""SELECT sender,body,stamp FROM letters WHERE (sender=? AND target=?) OR
                      (target=? AND sender=?) ORDER BY id DESC LIMIT 100""",(uid,target,uid,target))[::-1])
                db().execute('INSERT INTO letters(sender,target,body,stamp) VALUES(?,?,?,?)',(uid,target,field(d,'body',1000),now()))
                notice='Личное сообщение'
            if notice: db().execute('INSERT INTO alerts(user,event,body) VALUES(?,0,?)',(target,'Друзья · '+notice))
            db().commit()
            return {}
        if action=='receiptCheck':
            if not payments: abort(503,'Магазин не подключён')
            oid=field(d,'order',40)
            item=one("""SELECT o.remote,j.remote AS reversal FROM orders o JOIN fiscal f ON f.sale=o.id
                LEFT JOIN refund_jobs j ON j.sale=o.id LEFT JOIN payers p ON p.id=o.id
                WHERE o.id=? AND coalesce(p.user,o.user)=? AND o.status IN ('paid','refunded')""",(oid,uid))
            if not item: abort(404)
            payment=gateway(cfg,'GET','/'+item['remote'])
            if payment.get('id')!=item['remote'] or payment.get('test') is not cfg['TEST_SHOP']: abort(409)
            reversal={}
            if item['reversal']:
                reversal=gateway(cfg,'GET','/'+item['reversal'],resource='refunds')
                if reversal.get('id')!=item['reversal'] or reversal.get('payment_id')!=item['remote']:abort(409)
            def receipt_state(data):
                value=data.get('receipt_registration')
                return value if value in ('pending','succeeded','canceled') else None
            db().execute('UPDATE fiscal SET payment=coalesce(?,payment),refund=coalesce(?,refund) WHERE sale=?',
                (receipt_state(payment),receipt_state(reversal),oid))
            db().commit()
            return dict(message='Статус чека обновлён' if receipt_state(payment) else 'Статус регистрации пока не поступил')
        if action in ('pay','join'):
            target=eid if action=='pay' else number(d,'id',1,2**53)
            if target and one('SELECT 1 FROM approval WHERE event=?',(target,)) and not one("SELECT 1 FROM applicants WHERE event=? AND user=? AND status='accepted'",(target,uid)):
                abort(403,'Сначала получите одобрение организатора')
        if action == 'pay':
            if cfg['LIVE'] and eid and not one('SELECT 1 FROM events e JOIN users u ON e.owner=u.id WHERE e.id=? AND u.trusted=1 AND NOT u.blocked',(eid,)):
                abort(403,'Для платной продажи требуется проверенный организатор')
            if not new_sales:
                abort(503,'Новые продажи пока недоступны')
            return checkout(cfg, uid,eid,d)
        if action == 'verify':
            if not payments:
                abort(503)
            oid=field(d,'order',64,False)
            order=one("SELECT * FROM orders o WHERE coalesce((SELECT user FROM payers WHERE id=o.id),o.user)=? AND event IS ? AND (?='' OR id=?) ORDER BY created DESC,rowid DESC LIMIT 1",(uid,eid,oid,oid))
            if not order:
                abort(404,'Заказ не найден в этом аккаунте. Проверьте, под каким адресом вы вошли.')
            if not order['remote']:
                abort(409,'Заказ ещё не передан в ЮKassa. Нажмите «Продолжить оплату».')
            reconcile(cfg,order)
            return dict(one('SELECT status,amount,tier,refund FROM orders WHERE id=?',(order['id'],)))
        if cfg['LIVE'] and action in ('payoutRequest','payoutClaim','payoutReject','payoutSent','refundSend','refundDeny'):
            if not isinstance(d.get('password'),str) or len(d['password'])>128 or not check_password_hash(me['password'],d['password']):
                abort(403,'Подтвердите текущий пароль')
        if action in ('payoutRequest','payoutClaim','payoutReject','payoutSent'):
            db().execute('BEGIN IMMEDIATE')
            if cfg['LIVE'] and action in ('payoutRequest','payoutClaim','payoutSent'):
                recipient_row=uid if action=='payoutRequest' else one('SELECT owner FROM transfers WHERE id=?',(number(d,'id',1,2**53),))
                if recipient_row and not npd_ready(uid if action=='payoutRequest' else recipient_row[0]):
                    abort(409,'Организатору нужно обновить статус НПД')
            if cfg['LIVE'] and action in ('payoutRequest','payoutClaim','payoutSent'):
                dest=binding_service.info(db(),uid if action=='payoutRequest' else recipient_row[0] if recipient_row else 0,cfg['PUBLIC'])
                if not dest['enabled'] or not dest['last4']:abort(409,'Подтвердите реквизиты у партнёра выплат')
            if cfg['LIVE'] and action=='payoutRequest' and not me['trusted']:
                abort(403,'Для выплаты нужна проверка организатора')
            if cfg['LIVE'] and action in ('payoutClaim','payoutSent') and not one(
                    'SELECT 1 FROM transfers t JOIN users u ON u.id=t.owner WHERE t.id=? AND u.trusted=1 AND NOT u.blocked',(number(d,'id',1,2**53),)):
                abort(403,'Проверьте организатора перед выплатой')
            return finance.payout(db(),me,action,d,now(),cfg['LIVE'])
        if action in ('refundCheck','refundDeny','refundSend'):
            if not me['admin']: abort(403)
            if action!='refundDeny' and not payments: abort(503,'Магазин не подключён')
            audit(uid,action)
            db().commit()
            return finance.refund(db(),field(d,'order',40),action,cfg,gateway,now())
        if action in ('resolve','reopen'):
            if not me['admin']: abort(403)
            rid=number(d,'id',1,2**53)
            decision=d.get('decision','reviewed') if action=='resolve' else 'reopened'
            if action=='resolve' and decision not in ('reviewed','confirmed','dismissed','duplicate'):
                abort(400,'Выберите решение')
            closed=int(action=='resolve')
            if not db().execute('UPDATE reports SET closed=? WHERE id=? AND closed<>?',(closed,rid,closed)).rowcount:
                abort(409,'Статус уже изменился. Обновите очередь.')
            db().execute('INSERT INTO report_log(report,actor,stamp,decision) VALUES(?,?,?,?)',
                         (rid,uid,now(),decision))
            audit(uid,action,rid)
            db().commit()
            return {}
        if action in ('photoOk','photoRemove'):
            if not me['admin']: abort(403)
            query={
                   'photoOk':'UPDATE users SET avatar_ok=1 WHERE id=?',
                   'photoRemove':'UPDATE users SET avatar=NULL,avatar_ok=0 WHERE id=?'}[action]
            db().execute(query,(number(d,'id',1,2**53),))
        elif action == 'profile':
            if 'frame' in d:
                frame=field(d,'frame',15)
                if frame not in ('classic','gold','ice','pulse'): abort(400)
                db().execute('INSERT OR REPLACE INTO preferences VALUES(?,?,?)',(uid,frame,field(d,'styles',120,False)))
            if 'handle' in d:
                handle=field(d,'handle',24,False).lower()
                if handle and not re.fullmatch('[a-z][a-z0-9_]{2,23}',handle):
                    abort(400,'Ник должен начинаться с буквы и содержать 3–24 латинских буквы, цифры или _')
                db().execute('DELETE FROM handles WHERE user=?',(uid,))
                if handle:
                    try:
                        db().execute('INSERT INTO handles VALUES(?,?)',(uid,handle))
                    except sqlite3.IntegrityError:
                        abort(409,'Этот ник уже занят')

            color = field(d, 'color', 7)
            if not re.fullmatch('#[a-fA-F0-9]{6}', color):
                abort(400)
            music=field(d,'music',250,False)
            if music and not re.fullmatch(r'https://[a-zA-Z0-9.-]+/[^\s]*',music):
                abort(400,'Нужна ссылка HTTPS')
            if 'hidden' in d:
                if d.get('hidden') is not True:abort(400,'Публикация настраивается отдельно в «Данные и правила»')
                set_publication(uid,0)
            db().execute('UPDATE users SET music=?,interests=? WHERE id=?',
                         (music,field(d,'interests',160,False),uid))
            if d.get('background'):
                db().execute('INSERT OR REPLACE INTO backgrounds VALUES(?,?)',(uid,avatar(d['background'],(1200,600))))
            elif d.get('clearBg'):
                db().execute('DELETE FROM backgrounds WHERE user=?',(uid,))
            pic = me['avatar']
            if 'avatar' in d:
                db().execute('UPDATE users SET avatar_ok=0 WHERE id=?',(uid,))
                pic = avatar(d['avatar']) if d['avatar'] else None
            db().execute('UPDATE users SET name=?,city=?,bio=?,cover=?,color=?,avatar=? WHERE id=?',
                         (field(d,'name',36), field(d,'city',60,False), field(d,'bio',300,False),
                          number(d,'cover',0,5), color, pic, uid))
        elif action == 'password':
            limit='password-'+str(uid)
            db().execute('DELETE FROM attempts WHERE stamp<?',(now()-600000,))
            if one('SELECT count(*) FROM attempts WHERE ip=?',(limit,))[0]>=8:
                abort(429,'Попробуйте через 10 минут')
            db().execute('INSERT INTO attempts VALUES(?,?)',(limit,now()))
            db().commit()
            if not isinstance(d.get('old'),str) or len(d['old'])>128 or not check_password_hash(me['password'],d['old']):
                abort(403, 'Неверный текущий пароль')
            audit(uid,'password')
            _, password = credentials(dict(email=me['email'], password=d.get('password')))
            db().execute('UPDATE users SET password=?,version=version+1 WHERE id=?',
                         (generate_password_hash(password), uid))
            db().execute('DELETE FROM mailcodes WHERE user=?',(uid,))
            session['version'] += 1
            db().execute('UPDATE devices SET revision=? WHERE token=?',(session['version'],session['device']))
        elif action in ('create', 'resubmit'):
            db().execute('BEGIN IMMEDIATE')
            access=one('SELECT id,until,pro FROM users WHERE id=?',(uid,))
            if access['until']<=now() or subscription(access)['planCanceled']:
                abort(403, 'Создание доступно с активной подпиской')
            genre = field(d,'genre',32)
            if genre not in GENRES:
                abort(400)
            values = (field(d,'title',70),genre,field(d,'city',60),field(d,'place',100),
                      number(d,'date',now()+1000,now()+730*DAY),number(d,'cap',1,5000),
                      field(d,'description',1500),number(d,'art',0,5))
            limit=number(d,'capacity',1,5000)
            if values[5]>limit: abort(400,'Количество билетов превышает вместимость площадки')
            if d.get('responsible') is not True: abort(400,'Подтвердите ответственность за мероприятие')
            flags=[]
            if genre=='Квартирники':
                if d.get('quiet') is not True: abort(400,'Подтвердите правила квартирника')
                flags.append('Квартирник · проверить разрешение и часы тишины')
            if d.get('private'): flags.append('Скрытый адрес')
            if values[5]>=150: flags.append('От 150 гостей')
            if d.get('price',0) and not me['trusted']: flags.append('Платный вход без проверки организатора')
            values += (number(d,'price',0,100000) if 'price' in d else 0,)
            if cfg['LIVE'] and values[-1] and not npd_ready(uid):
                abort(403,'Обновите проверку НПД в профиле')
            if cfg['LIVE'] and values[-1] and not verified_seller(uid):
                abort(403,'Для платных событий пройдите проверку организатора')
            lat,lng=d.get('lat'),d.get('lng')
            if (lat,lng)!=(None,None) and not (isinstance(lat,(int,float)) and isinstance(lng,(int,float)) and -85<=lat<=85 and -180<=lng<=180):
                abort(400,'Проверьте координаты')
            vip,early=(number(d,k,0,100000) if k in d else 0 for k in ('vip','early'))
            if early>values[-1] or (vip and (not values[-1] or vip<values[-1])):
                abort(400,'Проверьте стоимость тарифов')
            values+=(lat,lng,bool(d.get('private')),field(d,'promo',32,False).upper(),vip,early,
                     bool(cfg['PROMOTION'] and d.get('promoted') and access['pro']>now()))
            if d.get('private') and values[3].casefold() in (values[0]+' '+values[6]).casefold():
                abort(400,'Уберите скрытый адрес из названия и описания')
            if action == 'create':
                nonce=field(d,'submission',64,False)
                if nonce and one('SELECT 1 FROM submissions WHERE user=? AND token=?',(uid,nonce)):
                    return {}
                event_id=db().execute("""INSERT INTO events(title,genre,city,place,date,cap,description,art,price,lat,lng,private,promo,vip,early,promoted,owner)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (*values,uid)).lastrowid
                if nonce:
                    db().execute('INSERT INTO submissions VALUES(?,?,?)',(uid,nonce,event_id))
            else:
                changed = db().execute("""UPDATE events SET title=?,genre=?,city=?,place=?,date=?,
                    cap=?,description=?,art=?,price=?,lat=?,lng=?,private=?,promo=?,vip=?,early=?,promoted=?,status='pending',reason=''
                    WHERE id=? AND owner=? AND status IN ('rejected','pending')""",
                    (*values,number(d,'id',1,2**53),uid)).rowcount
                if not changed:
                    abort(409,'Редактирование недоступно')
                event_id=d['id']
            duration=number(d,'duration',1,72) if 'duration' in d else 4
            db().execute('INSERT OR REPLACE INTO schedule_length VALUES(?,?)',(event_id,duration))
            db().execute('INSERT OR REPLACE INTO venue_review VALUES(?,?,?,?,NULL)',(event_id,limit,' · '.join(flags),now()))
            if room: db().execute('UPDATE events SET demo=1 WHERE id=?',(event_id,))
            info={k:field(d,k,limit,False) for k,limit in
                  [('schedule',800),('dress',160),('rules',600),('faq',800),('age',3)]}
            if info['age'] not in ('','18+','21+','25+'): abort(400,'Проверьте возраст')
            if d.get('private') and any(values[3].casefold() in v.casefold() for v in info.values()):
                abort(400,'Уберите скрытый адрес из публичных полей')
            db().execute('INSERT OR REPLACE INTO programs VALUES(?,?)',(event_id,json.dumps(info)))
            if d.get('approval'):
                db().execute('INSERT OR IGNORE INTO approval VALUES(?)',(event_id,))
            else:
                db().execute('DELETE FROM approval WHERE event=?',(event_id,))
            if d.get('poster'):
                db().execute('INSERT OR REPLACE INTO posters VALUES(?,?)',(event_id,avatar(d['poster'],(1200,675))))
            if 'slides' in d:
                images=d['slides']
                if not isinstance(images,list) or len(images)>2: abort(400)
                db().execute('DELETE FROM slides WHERE event=?',(event_id,))
                for slot,image in enumerate(images):
                    db().execute('INSERT INTO slides VALUES(?,?,?)',(event_id,slot,avatar(image,(960,540))))
            db().execute('DELETE FROM release_times WHERE event=?',(event_id,))
            if d.get('releaseAt'):
                release=number(d,'releaseAt',1,values[4]-1)
                db().execute('INSERT INTO release_times VALUES(?,?)',(event_id,release))
            copies=number(d,'weeks',1,6) if action=='create' and 'weeks' in d else 1
            if values[4]+(copies-1)*7*DAY>now()+730*DAY: abort(400,'Последняя дата выходит за пределы двух лет')
            for week in range(1,copies):
                copy=list(values)
                copy[4]+=week*7*DAY
                new_id=db().execute("""INSERT INTO events(title,genre,city,place,date,cap,description,art,price,lat,lng,private,promo,vip,early,promoted,owner)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(*copy,uid)).lastrowid
                if room: db().execute('UPDATE events SET demo=1 WHERE id=?',(new_id,))
                for table,columns in [('schedule_length','hours'),('venue_review','capacity,flags,accepted,reviewer'),('slides','slot,image'),('programs','info'),('posters','image'),('release_times','stamp')]:
                    db().execute(f'INSERT INTO {table} SELECT ?,{columns} FROM {table} WHERE event=?',(new_id,event_id))
                if d.get('approval'): db().execute('INSERT INTO approval VALUES(?)',(new_id,))
        elif action in ('block','unblock'):
            db().execute('BEGIN IMMEDIATE')
            target = number(d,'id',1,2**53)
            if not db().execute('UPDATE users SET blocked=?,version=version+1 WHERE id=? AND admin=0 AND email IS NOT NULL',
                                (action=='block',target)).rowcount:
                abort(403)
            if action == 'block':
                db().execute('DELETE FROM mods WHERE user=?',(target,))
                db().execute("UPDATE events SET status='canceled',reason='Организатор заблокирован' WHERE owner=? AND date>?",(target,now()))
                db().execute('DELETE FROM bookings WHERE user=? AND event IN (SELECT id FROM events WHERE price=0)',(target,))
        else:
            db().execute('BEGIN IMMEDIATE')
            eid = number(d,'id',1,2**53)
            e = one('SELECT * FROM events WHERE id=?',(eid,))
            if not e:
                abort(404)
            pair = (eid, uid)
            if action=='afterParty':
                settlement.respond(db(),uid,eid,d,now())
            elif action=='reviewPayment':
                settlement.decide(db(),me,e,d,now(),cfg['LIVE'])
                audit(uid,'settlement-'+d['action'],eid)
            elif action=='setPromo':
                if e['owner']!=uid: abort(403)
                if e['status']!='approved' or e['date']<=now() or not e['price']:
                    abort(409,'Промокод доступен только для предстоящих платных событий')
                code=field(d,'promo',32,False).upper()
                if code and not re.fullmatch(r'[А-ЯЁA-Z0-9_-]{1,32}',code):
                    abort(400,'Используйте буквы, цифры, дефис или подчёркивание')
                db().execute('UPDATE events SET promo=? WHERE id=?',(code,eid))
            elif action=='view':
                if e['owner']!=uid and e['status']=='approved':
                    db().execute('INSERT OR IGNORE INTO views VALUES(?,?)',pair)
            elif action=='post':
                if e['status']!='approved': abort(403)
                attended=e['date']<=now() and one('SELECT 1 FROM bookings WHERE event=? AND user=? AND used>0',pair)
                if not attended and uid!=e['owner']: abort(403)
                if one('SELECT count(*) FROM community WHERE event=? AND user=?',pair)[0]>=12: abort(409,'Лимит публикаций достигнут')
                body=field(d,'body',500)
                image=avatar(d['image'],(1000,700)) if d.get('image') else None
                db().execute('INSERT INTO community(event,user,body,image) VALUES(?,?,?,?)',(eid,uid,body,image))
            elif action in ('helper','unhelper','gift','take','revoke','refuse'):
                if action=='helper':
                    if e['status']!='approved' or e['date']+DAY<now(): abort(409)
                elif action!='unhelper' and (e['status']!='approved' or e['date']<=now()): abort(409)
                target=number(d,'target',1,2**53) if action!='revoke' else uid
                if action in ('helper','unhelper'):
                    if uid!=e['owner']: abort(403)
                    if target==uid or (action=='helper' and not one('SELECT 1 FROM users WHERE id=? AND email IS NOT NULL AND blocked=0',(target,))): abort(400,'Проверьте номер профиля')
                    changed=db().execute('INSERT OR IGNORE INTO helpers VALUES(?,?)' if action=='helper' else 'DELETE FROM helpers WHERE event=? AND user=?',(eid,target)).rowcount
                    if changed: db().execute('INSERT INTO alerts(user,event,body) VALUES(?,?,?)',(target,eid,'Вы соорганизатор' if action=='helper' else 'Доступ соорганизатора снят'))
                elif action=='revoke':
                    db().execute('DELETE FROM gifts WHERE event=? AND sender=?',pair)
                elif action=='refuse':
                    db().execute('DELETE FROM gifts WHERE event=? AND sender=? AND recipient=?',(eid,target,uid))
                else:
                    sender,recipient=(uid,target) if action=='gift' else (target,uid)
                    ticket=one('SELECT pass FROM bookings WHERE event=? AND user=? AND used=0',(eid,sender))
                    if not ticket or recipient==e['owner'] or not one('SELECT 1 FROM users WHERE id=? AND email IS NOT NULL AND NOT blocked',(recipient,)):
                        abort(409,'Билет или получатель недоступны')
                    if one('SELECT 1 FROM bookings WHERE event=? AND user=?',(eid,recipient)) or one("SELECT 1 FROM orders WHERE event=? AND user=? AND status IN ('paid','pending')",(eid,recipient)):
                        abort(409,'У получателя уже есть билет или заказ')
                    if one('SELECT 1 FROM approval WHERE event=?',(eid,)) and not one("SELECT 1 FROM applicants WHERE event=? AND user=? AND status='accepted'",(eid,recipient)):
                        abort(409,'Сначала организатор должен одобрить заявку получателя')
                    if one("SELECT 1 FROM orders WHERE event=? AND user=? AND status='paid' AND refund=1",(eid,sender)): abort(409)
                    if action=='gift':
                        db().execute('INSERT OR REPLACE INTO gifts VALUES(?,?,?,?)',(eid,sender,recipient,ticket[0]))
                        db().execute("INSERT INTO alerts(user,event,body) VALUES(?,?,'Вам подарили билет · подтвердите получение')",(recipient,eid))
                    else:
                        if not db().execute('DELETE FROM gifts WHERE event=? AND sender=? AND recipient=? AND pass=?',(eid,sender,recipient,ticket[0])).rowcount: abort(403)
                        code=secrets.token_hex(12).upper()
                        db().execute("INSERT OR IGNORE INTO payers SELECT id,user FROM orders WHERE event=? AND user=? AND status='paid'",(eid,sender))
                        db().execute("UPDATE orders SET user=?,code=? WHERE event=? AND user=? AND status='paid'",(recipient,code,eid,sender))
                        db().execute('UPDATE bookings SET user=?,pass=?,company=0 WHERE event=? AND user=?',(recipient,code,eid,sender))
                        db().execute('DELETE FROM queue WHERE event=? AND user=?',pair)
                        db().execute('DELETE FROM gifts WHERE event=? AND recipient=?',pair)
                        db().execute("INSERT INTO alerts(user,event,body) VALUES(?,?,'Подарок принят · прежний QR отключён')",(sender,eid))
            elif action in ('apply','accept','decline','editLive','publishEdit','denyEdit'):
                if e['status']!='approved' or e['date']<=now(): abort(409)
                if action=='apply':
                    if e['owner']==uid or not one('SELECT 1 FROM approval WHERE event=?',(eid,)): abort(403)
                    if db().execute("INSERT OR IGNORE INTO applicants VALUES(?,?,'pending')",pair).rowcount:
                        db().execute("INSERT INTO alerts(user,event,body) VALUES(?,?,'Новая заявка')",(e['owner'],eid))
                elif action in ('accept','decline'):
                    if e['owner']!=uid: abort(403)
                    target=number(d,'user',1,2**53)
                    if not db().execute("UPDATE applicants SET status=? WHERE event=? AND user=? AND status='pending'",('accepted' if action=='accept' else 'declined',eid,target)).rowcount: abort(409)
                    db().execute('INSERT INTO alerts(user,event,body) VALUES(?,?,?)',(target,eid,'Заявка одобрена · оформите билет' if action=='accept' else 'Заявка отклонена'))
                elif action=='editLive':
                    if e['owner']!=uid: abort(403)
                    if d.get('responsible') is not True:abort(400,'Подтвердите ответственность')
                    place=field(d,'place',100)
                    if e['private'] and any(place.casefold() in field(d,k,size).casefold() for k,size in [('title',70),('description',1500)]): abort(400,'Не указывайте скрытый адрес публично')
                    db().execute('INSERT OR REPLACE INTO venue_changes VALUES(?,?,?)',(eid,number(d,'capacity',e['cap'],5000),now()))
                    db().execute('INSERT OR REPLACE INTO revisions VALUES(?,?,?,?,?)',(eid,field(d,'title',70),field(d,'description',1500),field(d,'place',100),number(d,'date',now()+1000,now()+730*DAY)))
                else:
                    if not me['admin']: abort(403)
                    change=one('SELECT * FROM revisions WHERE event=?',(eid,))
                    if not change or (action=='publishEdit' and change['date']<=now()): abort(409)
                    if action=='publishEdit':
                        limits=one('SELECT * FROM venue_changes WHERE event=?',(eid,))
                        if not limits or limits['capacity']<e['cap'] or d.get('checked') is not True:abort(400,'Нужна повторная проверка площадки')
                        db().execute("INSERT OR REPLACE INTO venue_review VALUES(?,?,?, ?,?)",(eid,limits['capacity'],'Повторная проверка',limits['accepted'],uid))
                        db().execute('UPDATE events SET title=?,description=?,lat=CASE WHEN place=? THEN lat END,lng=CASE WHEN place=? THEN lng END,place=?,date=? WHERE id=?',(change['title'],change['description'],change['place'],change['place'],change['place'],change['date'],eid))
                        db().execute("INSERT INTO alerts(user,event,body) SELECT user,event,'Изменения в событии' FROM bookings WHERE event=?",(eid,))
                    db().execute('DELETE FROM venue_changes WHERE event=?',(eid,))
                    db().execute('DELETE FROM revisions WHERE event=?',(eid,))
                    db().execute('INSERT INTO alerts(user,event,body) VALUES(?,?,?)',(e['owner'],eid,'Изменения опубликованы' if action=='publishEdit' else 'Изменения отклонены'))
            elif action=='story':
                if e['owner']!=uid or e['date']>now() or e['status']!='approved':
                    abort(403)
                db().execute('INSERT OR REPLACE INTO stories(event,body) VALUES(?,?)',(eid,field(d,'body',600)))
            elif action in ('publishStory','removeStory'):
                if not me['admin']:
                    abort(403)
                db().execute('UPDATE stories SET approved=1 WHERE event=?' if action=='publishStory'
                             else 'DELETE FROM stories WHERE event=?',(eid,))
            elif action in ('scan','checkTicket'):
                if e['owner']!=uid:
                    abort(403,'Проверять билеты может только создатель этого события')
                if not one('SELECT 1 FROM users WHERE id=? AND version=? AND NOT blocked',(uid,me['version'])):
                    abort(403)
                result,status=gate.evaluate(db(),e,d.get('code'),now(),action=='scan',staff=True)
                db().commit()
                return result,status
            elif action=='company':
                # Slot 1 is the original 15-minute group. Zero leaves the group.
                booking=one('SELECT company FROM bookings WHERE event=? AND user=?',pair)
                if e['status']!='approved' or e['date']<=now() or not booking:
                    abort(409,'Нужен билет на предстоящее событие')
                slot=number(d,'slot',0,3) if 'slot' in d else int(not booking['company'])
                if slot and one("SELECT 1 FROM orders WHERE event=? AND user=? AND refund=1",pair):
                    abort(409,'Билет на проверке')
                db().execute('UPDATE bookings SET company=? WHERE event=? AND user=?',(slot,*pair))
            elif action=='rate':
                if e['date']>now() or not one('SELECT 1 FROM bookings WHERE event=? AND user=? AND used>0',pair):
                    abort(403)
                db().execute('INSERT OR REPLACE INTO ratings VALUES(?,?,?)',(*pair,number(d,'stars',1,5)))
            elif action=='refund':
                if not db().execute('''UPDATE orders SET refund=1 WHERE event=? AND user=? AND status='paid' AND refund=0
                       AND EXISTS(SELECT 1 FROM bookings b WHERE b.user=orders.user AND b.event=orders.event AND b.used=0)''',pair).rowcount:
                    abort(409,'Возврат недоступен')
                if 'amount' in d:
                    order=one("SELECT id,amount FROM orders WHERE event=? AND user=? AND status='paid'",pair)
                    requested=number(d,'amount',1,order['amount'])
                    if requested<order['amount']:
                        if one('SELECT 1 FROM payers WHERE id=?',(order['id'],)) or e['status']=='canceled' or d.get('partial') is not True:
                            abort(400,'Доступен только полный возврат или требуется согласие плательщика')
                        db().execute('INSERT INTO partial_returns VALUES(?,?)',(order['id'],requested))
            elif action=='report':
                db().execute('INSERT INTO reports(event,user,reason) VALUES(?,?,?)',(*pair,field(d,'reason',300)))
            elif action=='follow':
                if not db().execute('DELETE FROM follows WHERE user=? AND owner=?',(uid,e['owner'])).rowcount:
                    db().execute('INSERT INTO follows VALUES(?,?)',(uid,e['owner']))
            elif action in ('approve','reject','cancel'):
                if not me['admin'] and not (action=='cancel' and e['owner']==uid):
                    abort(403)
                if e['status']=='canceled' or (action!='cancel' and e['status']!='pending') or e['date']<=now():
                    abort(409,'Статус события изменился')
                reason = field(d,'reason',200) if action=='reject' else ''
                if action=='approve':
                    if d.get('checked') is not True: abort(400,'Необходимо проверить площадку')
                    if not db().execute('UPDATE venue_review SET reviewer=? WHERE event=? AND capacity>=?',(uid,eid,e['cap'])).rowcount:
                        abort(409,'Верните заявку организатору для подтверждения вместимости')
                status={'approve':'approved','reject':'rejected','cancel':'canceled'}[action]
                if action=='approve' and one('SELECT 1 FROM release_times WHERE event=? AND stamp>?',(eid,now())):
                    status='scheduled'
                db().execute('UPDATE events SET status=?,reason=? WHERE id=?',(status,reason,eid))
            elif action in ('join','leave') and e['price'] and not e['demo']:
                abort(409,'Для платного события нужен билет')
            elif action == 'leave':
                db().execute('DELETE FROM bookings WHERE event=? AND user=? AND used=0',pair)
            elif action == 'unlike':
                db().execute('DELETE FROM likes WHERE event=? AND user=?',pair)
            elif e['status']!='approved' or e['date']<=now():
                abort(409,'Событие недоступно')
            elif action=='queue':
                occupied=one("SELECT (SELECT count(*) FROM bookings WHERE event=?)+(SELECT count(*) FROM orders WHERE event=? AND status='pending')",(eid,eid))[0]
                if occupied<e['cap'] or e['owner']==uid or one('SELECT 1 FROM bookings WHERE event=? AND user=?',pair):
                    abort(409,'Проверьте наличие мест')
                db().execute('INSERT OR IGNORE INTO queue VALUES(?,?)',pair)
            elif action=='unqueue':
                db().execute('DELETE FROM queue WHERE event=? AND user=?',pair)
            elif action == 'like':
                db().execute('INSERT OR IGNORE INTO likes VALUES(?,?)',pair)
            elif action == 'join':
                if one('SELECT 1 FROM bookings WHERE event=? AND user=?',pair): return {}
                if e['owner']==uid or one('SELECT count(*) FROM bookings WHERE event=?',(eid,))[0]>=e['cap']:
                    abort(409,'Запись недоступна или места закончились')
                code=secrets.token_hex(12).upper()
                db().execute('INSERT OR IGNORE INTO bookings(event,user,pass) VALUES(?,?,?)',(*pair,code))
                if e['demo'] and e['price']:
                    tier=field(d,'tier',20,False) or 'Standard'
                    value={'Standard':e['price'],'VIP':e['vip'],'Early Bird':e['early']}.get(tier)
                    if not value or (tier=='Early Bird' and e['date']<=now()+DAY): abort(409,'Тариф недоступен')
                    promo=field(d,'promo',32,False).upper()
                    if promo and promo!=e['promo']: abort(400,'Промокод не подходит')
                    return_value=max(1,value*90//100) if promo else value
                    db().execute('INSERT OR REPLACE INTO demo_prices VALUES(?,?,?)',(code,tier,return_value))
            else:
                abort(404)
        if me['admin'] and action in ('approve','reject','block','unblock','cancel','trust','photoOk','photoRemove','resolve','publishPost','removePost','publishStory','removeStory'):
            audit(uid,action,d.get('id'))
        db().commit()
        return {}

    @app.cli.command('admin-factor')
    @click.argument('email')
    def admin_factor(email):
        """Configure (or rotate) an administrator's authenticator at the trusted console."""
        g.app_db=cfg['DATABASE']
        user=one('SELECT id FROM users WHERE email=? AND admin=1 AND NOT blocked',(email.lower(),))
        if not user: raise click.ClickException('Администратор не найден')
        uid=user['id']
        secret=pyotp.random_base32()
        click.echo('Добавьте вручную в приложение TOTP и не сохраняйте вывод: '+secret)
        code=click.prompt('Код приложения',hide_input=True)
        if not pyotp.TOTP(secret).verify(code): raise click.ClickException('Неверный код')
        db().execute('INSERT OR REPLACE INTO factors(user,secret,backup,tick) VALUES(?,?,?,?)',
                     (uid,secret,generate_password_hash(secrets.token_hex(32)),now()//30000))
        db().execute('DELETE FROM enrollment WHERE user=?',(uid,))
        db().execute('UPDATE users SET version=version+1 WHERE id=?',(uid,))
        audit(uid,'adminFactor')
        db().commit()
        click.echo('Готово. Для входа дождитесь следующего кода.')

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


def serve_settings(public, host='127.0.0.1', port=3000):
    # Caddy terminates TLS on this machine. Never trust headers on a LAN listener.
    options = dict(host=host, port=port, max_request_body_size=6*1024*1024)
    if public and host == '127.0.0.1':
        options.update(trusted_proxy='127.0.0.1', trusted_proxy_count=1,
                       trusted_proxy_headers={'x-forwarded-for','x-forwarded-proto'})
    return options


if __name__ == '__main__':
    from waitress import serve
    app=create_app()
    vault.schedule(app.config)
    serve(app, **serve_settings(app.config['PUBLIC'], os.getenv('HOST','127.0.0.1'),
                                int(os.getenv('PORT','3000'))))
