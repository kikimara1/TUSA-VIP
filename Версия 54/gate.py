"""Event admission. Web staff and API devices use the same locked ticket lookup."""
import hashlib
import re
import secrets
from flask import abort, g, request
from werkzeug.security import check_password_hash

DAY = 86400000
SCHEMA = """
CREATE TABLE IF NOT EXISTS gate_devices(
 id INTEGER PRIMARY KEY AUTOINCREMENT, event INTEGER NOT NULL REFERENCES events(id),
 owner INTEGER NOT NULL REFERENCES users(id), revision INTEGER NOT NULL,
 label TEXT NOT NULL, digest BLOB UNIQUE NOT NULL, expires INTEGER NOT NULL,
 minute INTEGER DEFAULT 0, hits INTEGER DEFAULT 0, last_seen INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS by_gate_event ON gate_devices(event,expires);
CREATE INDEX IF NOT EXISTS by_gate_expiry ON gate_devices(expires);
CREATE TABLE IF NOT EXISTS gate_receipts(
 device INTEGER REFERENCES gate_devices(id) ON DELETE CASCADE,
 request_digest BLOB, ticket_digest BLOB, stamp INTEGER,
 PRIMARY KEY(device,request_digest));
CREATE TRIGGER IF NOT EXISTS reset_gate AFTER UPDATE OF date,status,owner ON events
 WHEN new.status!='approved' OR new.date!=old.date OR new.owner!=old.owner BEGIN
 DELETE FROM gate_devices WHERE event=old.id;
END;
CREATE TRIGGER IF NOT EXISTS revoke_gates AFTER UPDATE OF blocked,version ON users
 WHEN new.blocked OR new.version!=old.version BEGIN
 DELETE FROM gate_devices WHERE owner=old.id;
END;
"""


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).digest()


def deadline(conn,event):
    end=conn.execute('SELECT finish FROM show_clock WHERE id=?',(event['id'],)).fetchone()
    return min(event['date']+DAY,end[0])


def is_open(conn,event,stamp):
    return event['status']=='approved' and event['date']-DAY<=stamp<deadline(conn,event)


# Only project fields needed by the event owner. The list and the scanner
# must agree when a payment is missing, in review or attached to an old QR.
TICKETS = """
SELECT u.name, b.used, coalesce(o.tier,d.tier,'Free') AS tier,
       CASE WHEN b.used>0 THEN 'admitted'
            WHEN u.blocked OR o.refund=1 OR (e.price>0 AND NOT e.demo AND o.status IS NOT 'paid')
              THEN 'restricted'
            ELSE 'waiting' END AS status
FROM bookings b JOIN users u ON u.id=b.user JOIN events e ON e.id=b.event
LEFT JOIN orders o ON o.event=b.event AND o.code=b.pass AND o.user=b.user
LEFT JOIN demo_prices d ON d.pass=b.pass
"""


def evaluate(conn, event, code, stamp, admit, *, staff=False):
    """Call under BEGIN IMMEDIATE. No name or underlying ticket in API results."""
    if not is_open(conn,event,stamp):
        return dict(status='closed',error='Вход закрыт. Проверьте время события.'),409
    if not isinstance(code,str) or not code.strip() or len(code)>50:
        return dict(status='invalid',error='Проверьте код билета'),400
    code=code.strip().upper()
    row=conn.execute(TICKETS + ' WHERE b.event=? AND b.pass=?',(event['id'],code)).fetchone()
    if not row:
        return dict(status='not_found',error='Такого билета нет на этом событии'),409
    if row['used']:
        return dict(status='used',stamp=row['used'],error='Билет уже использован или недействителен'),409
    if row['status']=='restricted':
        return dict(status='restricted',error='Проход закрыт. Обратитесь к организатору'),409
    result=dict(status='valid',tier=row['tier'])
    if staff:
        result['guest']=row['name']
    if admit:
        changed=conn.execute('UPDATE bookings SET used=? WHERE event=? AND pass=? AND used=0',
                             (stamp,event['id'],code)).rowcount
        if changed!=1:
            return dict(status='used',error='Вход уже отмечен'),409
        result.update(status='admitted',stamp=stamp)
    return result,200


def prune(conn, stamp):
    """Delete expired device fingerprints, receipts and opt-in names on activity."""
    if (conn.execute('SELECT 1 FROM gate_devices WHERE expires<=? LIMIT 1',(stamp,)).fetchone()
            or conn.execute('SELECT 1 FROM at_venue WHERE expires<=? LIMIT 1',(stamp,)).fetchone()):
        conn.execute('DELETE FROM gate_devices WHERE expires<=?',(stamp,))
        conn.execute('DELETE FROM at_venue WHERE expires<=?',(stamp,))
        conn.commit()


def install(app, db, now, audit):
    def secure():
        # No public HTTP credentials. Loopback is for automated/local tests.
        return request.is_secure or (not app.config['PUBLIC']
            and request.remote_addr in ('127.0.0.1','::1')
            and request.host.split(':',1)[0] in ('localhost','127.0.0.1'))

    @app.post('/api/gates/<int:eid>')
    def manage_gate(eid):
        if not g.user or not 0<eid<=2**53:
            abort(403)
        if request.query_string:
            abort(400)
        if not secure():
            abort(403,'Для подключения сканеров откройте сайт через HTTPS.')
        data=request.get_json()
        if not isinstance(data,dict):
            abort(400)
        uid=g.user['id']
        op=data.get('op')
        conn=db()
        conn.execute('BEGIN IMMEDIATE')
        event=conn.execute('SELECT * FROM events WHERE id=? AND owner=?',(eid,uid)).fetchone()
        if not event or not conn.execute('SELECT 1 FROM users WHERE id=? AND version=? AND NOT blocked',
                                        (uid,g.user['version'])).fetchone():
            abort(403,'Сканерами управляет только организатор')
        stamp=now()
        conn.execute('DELETE FROM gate_devices WHERE expires<=?',(stamp,))
        if op=='create':
            if not is_open(conn,event,stamp):
                abort(409,'Ключи доступны только в период контроля входа')
            if not app.config.get('ROOM'):
                limit_key='gate:'+str(uid)
                conn.execute('DELETE FROM attempts WHERE stamp<?',(stamp-600000,))
                if conn.execute('SELECT count(*) FROM attempts WHERE ip=?',(limit_key,)).fetchone()[0]>=6:
                    abort(429,'Слишком много попыток. Подождите 10 минут.')
                password=data.get('password')
                if (not isinstance(password,str) or not 1<=len(password)<=128 or not g.user['password']
                        or not check_password_hash(g.user['password'],password)):
                    conn.execute('INSERT INTO attempts VALUES(?,?)',(limit_key,stamp))
                    conn.commit()
                    abort(403,'Подтвердите пароль организатора')
            if not isinstance(data.get('label'),str) or not 1<=len(data['label'].strip())<=40:
                abort(400,'Укажите название устройства до 40 символов')
            hours=data.get('hours')
            if type(hours) is not int or hours not in (1,4,8,12):
                abort(400,'Выберите срок действия ключа')
            if conn.execute('SELECT count(*) FROM gate_devices WHERE event=?',(eid,)).fetchone()[0]>=12:
                abort(409,'Доступно до 12 устройств. Отключите лишние.')
            token='tusa_'+secrets.token_urlsafe(32)
            expires=min(stamp+hours*3600000,deadline(conn,event))
            device=conn.execute('''INSERT INTO gate_devices(event,owner,revision,label,digest,expires)
                VALUES(?,?,?,?,?,?)''',(eid,uid,g.user['version'],data['label'].strip(),digest(token),expires)).lastrowid
            audit(uid,'gate_create',eid)
            conn.commit()
            return dict(token=token,device=device,expires=expires)
        if op=='revoke':
            device=data.get('device')
            if type(device) is not int or not 0<device<=2**53:
                abort(400)
            conn.execute('DELETE FROM gate_devices WHERE event=? AND id=?',(eid,device))
            audit(uid,'gate_revoke',eid)
        elif op!='list':
            abort(400)
        devices=[dict(row) for row in conn.execute('''SELECT id,label,expires,last_seen,
            (SELECT count(*) FROM gate_receipts r WHERE r.device=d.id) AS admitted
            FROM gate_devices d WHERE event=? ORDER BY id DESC''',(eid,))]
        conn.commit()
        return dict(devices=devices,open=is_open(conn,event,stamp))

    @app.post('/api/v1/events/<int:eid>/tickets/<mode>')
    def receive_scan(eid,mode):
        # Deliberately never authenticate this endpoint with a browser cookie.
        if not secure():
            return dict(status='https_required'),403
        if mode not in ('check','admit') or not 0<eid<=2**53:
            return dict(status='invalid'),400
        match=re.fullmatch(r'Bearer (tusa_[a-zA-Z0-9_-]{43})',request.headers.get('Authorization',''))
        if not match:
            return dict(status='unauthorized'),401
        request.max_content_length=1024
        if request.query_string or not request.is_json or (request.content_length or 0)>1024:
            return dict(status='invalid'),400
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or set(data)!={'code'} or not isinstance(data['code'],str):
            return dict(status='invalid'),400
        code=data['code'].strip().upper()
        if not re.fullmatch('[A-F0-9]{24}',code):
            return dict(status='invalid'),400
        key=request.headers.get('Idempotency-Key','')
        if mode=='admit' and not re.fullmatch('[A-Za-z0-9_-]{16,96}',key):
            return dict(status='invalid',error='Требуется Idempotency-Key'),400
        conn=db()
        token_digest=digest(match[1])
        # Invalid credentials must not queue for a write lock.
        if not conn.execute('SELECT 1 FROM gate_devices WHERE digest=? AND event=?',(token_digest,eid)).fetchone():
            return dict(status='unauthorized'),401
        conn.execute('BEGIN IMMEDIATE')
        stamp=now()
        device=conn.execute('''SELECT d.* FROM gate_devices d JOIN users u ON d.owner=u.id
            JOIN events e ON d.event=e.id AND d.owner=e.owner
            WHERE digest=? AND event=? AND expires>? AND NOT u.blocked AND revision=u.version''',
            (token_digest,eid,stamp)).fetchone()
        if not device:
            return dict(status='unauthorized'),401
        minute=stamp//60000
        if device['minute']==minute and device['hits']>=120:
            return dict(status='rate_limited'),429,{'Retry-After':str(60-stamp//1000%60)}
        did=device['id']
        conn.execute('''UPDATE gate_devices SET hits=CASE WHEN minute=? THEN hits+1 ELSE 1 END,
            minute=?,last_seen=? WHERE id=?''',(minute,minute,stamp,did))
        event=conn.execute('SELECT * FROM events WHERE id=?',(eid,)).fetchone()
        if mode=='admit':
            receipt=conn.execute('SELECT * FROM gate_receipts WHERE device=? AND request_digest=?',
                                 (did,digest(key))).fetchone()
            if receipt:
                conn.commit()
                if receipt['ticket_digest']!=digest(code):
                    return dict(status='key_conflict'),409
                # A retry confirms the original operation, never a new entry signal.
                return dict(status='already_recorded',stamp=receipt['stamp']),200
        result,status=evaluate(conn,event,code,stamp,mode=='admit')
        if result['status']=='admitted':
            conn.execute('INSERT INTO gate_receipts VALUES(?,?,?,?)',(did,digest(key),digest(code),stamp))
        conn.commit()
        return result,status
