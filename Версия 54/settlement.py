"""Eligibility for an operator-recorded transfer. This module never moves money."""
from flask import abort

HOUR=3600000
DAY=24*HOUR
PROMPT='Как прошла встреча? Ответьте на короткий опрос'
SCHEMA="""
CREATE TABLE IF NOT EXISTS schedule_length(
 event INTEGER PRIMARY KEY REFERENCES events, hours INTEGER NOT NULL CHECK(hours BETWEEN 1 AND 72));
CREATE TABLE IF NOT EXISTS feedback(
 event INTEGER REFERENCES events,user INTEGER REFERENCES users,stamp INTEGER NOT NULL,
 answer TEXT NOT NULL CHECK(answer IN ('ok','issue','missed')),PRIMARY KEY(event,user));
CREATE TABLE IF NOT EXISTS decisions(
 id INTEGER PRIMARY KEY AUTOINCREMENT,event INTEGER REFERENCES events,actor INTEGER,
 stamp INTEGER NOT NULL,action TEXT NOT NULL,note TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS event_decisions ON decisions(event,id);
CREATE INDEX IF NOT EXISTS open_event_reports ON reports(event,closed);
CREATE TABLE IF NOT EXISTS payout_scope(
 transfer INTEGER REFERENCES transfers, event INTEGER REFERENCES events, decision INTEGER REFERENCES decisions,
 PRIMARY KEY(transfer,event));
CREATE TABLE IF NOT EXISTS recipient_checks(
 transfer INTEGER PRIMARY KEY REFERENCES transfers, actor INTEGER, stamp INTEGER, sellerStamp INTEGER);
CREATE VIEW IF NOT EXISTS show_clock AS
 SELECT e.id,coalesce(l.hours,24) AS hours,e.date+coalesce(l.hours,24)*3600000 AS finish
 FROM events e LEFT JOIN schedule_length l ON l.event=e.id;
CREATE TRIGGER IF NOT EXISTS dispute_hold AFTER INSERT ON reports
 WHEN NEW.source='event' AND EXISTS(SELECT 1 FROM decisions WHERE event=NEW.event AND action='release')
 BEGIN INSERT INTO decisions(event,stamp,action,note) VALUES(NEW.event,unixepoch()*1000,'reset','Новая жалоба'); END;
CREATE TRIGGER IF NOT EXISTS reopened_hold AFTER UPDATE OF closed ON reports
 WHEN NEW.source='event' AND NEW.closed=0 AND EXISTS(SELECT 1 FROM decisions WHERE event=NEW.event AND action='release')
 BEGIN INSERT INTO decisions(event,stamp,action,note) VALUES(NEW.event,unixepoch()*1000,'reset','Жалоба открыта повторно'); END;
CREATE TRIGGER IF NOT EXISTS refund_hold AFTER UPDATE OF refund,status ON orders
 WHEN (NEW.status<>OLD.status OR NEW.refund<>OLD.refund)
 AND EXISTS(SELECT 1 FROM decisions WHERE event=NEW.event AND action='release')
 BEGIN INSERT INTO decisions(event,stamp,action,note) VALUES(NEW.event,unixepoch()*1000,'reset','Состав оплат изменился'); END;
"""


def surveys(conn,user,stamp):
    return conn.execute("""SELECT b.event,c.finish FROM bookings b
       JOIN events e ON e.id=b.event JOIN show_clock c ON c.id=e.id
       JOIN orders o ON o.event=e.id AND o.user=b.user
       WHERE b.user=? AND e.status='approved' AND o.status='paid' AND NOT e.demo
       AND c.finish<=? AND c.finish>?
       AND NOT EXISTS(SELECT 1 FROM feedback f WHERE f.event=b.event AND f.user=b.user)""",
       (user,stamp,stamp-7*DAY)).fetchall()


def respond(conn,user,eid,data,stamp):
    if not any(row['event']==eid for row in surveys(conn,user,stamp)):
        abort(409,'Опрос недоступен или ответ уже принят')
    answer=data.get('answer')
    if answer not in ('ok','issue','missed'):abort(400)
    if answer=='ok' and not conn.execute('SELECT 1 FROM bookings WHERE event=? AND user=? AND used>0',
                                        (eid,user)).fetchone():
        abort(403,'Подтвердить проведение можно после отметки на входе')
    if answer=='issue':
        reason=data.get('reason')
        if not isinstance(reason,str) or not 1<=len(reason.strip())<=270:
            abort(400,'Опишите проблему, до 270 символов')
        conn.execute("INSERT INTO reports(event,user,reason) VALUES(?,?,?)",
                     (eid,user,'Опрос после события · '+reason.strip()))
    conn.execute('INSERT INTO feedback VALUES(?,?,?,?)',(eid,user,stamp,answer))


def reviews(conn,stamp,owner=None):
    rows=conn.execute("""SELECT s.event,s.owner,s.title,s.event_status,c.finish,u.name,
       u.blocked,u.trusted,d.action,d.id AS decision,d.note,
       (SELECT count(*) FROM reports WHERE event=s.event AND source='event' AND NOT closed) AS disputes,
       (SELECT count(*) FROM bookings WHERE event=s.event AND used>0) AS admitted,
       (SELECT count(*) FROM feedback WHERE event=s.event AND answer='ok') AS positive,
       (SELECT count(*) FROM feedback WHERE event=s.event AND answer='issue') AS issues,
       sum(s.status='paid' AND s.refund=1) AS refunds,
       sum(CASE WHEN s.status='paid' AND s.refund!=1 THEN s.gross-s.fee ELSE 0 END) AS amount
       FROM settlement_sales s JOIN show_clock c ON c.id=s.event JOIN users u ON u.id=s.owner
       LEFT JOIN decisions d ON d.id=(SELECT max(id) FROM decisions WHERE event=s.event)
       WHERE (? IS NULL OR s.owner=?) GROUP BY s.event ORDER BY c.finish DESC""",(owner,owner))
    result=[]
    for row in rows:
        r=dict(row)
        r['earliest']=r['finish']+(DAY if r['positive'] else 3*DAY)
        if r['event_status']!='approved' or r['blocked']:stage='blocked'
        elif r['disputes'] or r['refunds']:stage='dispute'
        elif not r['amount']:stage='empty'
        elif r['finish']>stamp:stage='running'
        elif r['earliest']>stamp:stage='survey'
        elif r['action']=='release':stage='released'
        else:stage='review'
        if r['action']=='freeze' and stage not in ('blocked','dispute'):stage='frozen'
        r['stage']=stage
        r['canRelease']=stage in ('review','frozen') and stamp>=r['earliest'] and r['amount']>0
        result.append(r)
    return result


def decide(conn,user,event,data,stamp,live):
    if not user['admin'] or user['id']==event['owner']:abort(403)
    row=next((x for x in reviews(conn,stamp,event['owner']) if x['event']==event['id']),None)
    if not row or data.get('decision')!=row['decision']:abort(409,'Обновите список проверок')
    action=data.get('action')
    note=data.get('note')
    if action not in ('release','freeze') or not isinstance(note,str) or not 10<=len(note.strip())<=240:
        abort(400,'Опишите основание решения, от 10 до 240 символов')
    if action=='release':
        if not row['canRelease'] or (live and not row['trusted']):abort(409,'Выплата пока недоступна')
        if data.get('checked') is not True:abort(400,'Подтвердите проверку события')
    conn.execute('INSERT INTO decisions(event,actor,stamp,action,note) VALUES(?,?,?,?,?)',
                 (event['id'],user['id'],stamp,action,note.strip()))
    message='Выплата разрешена после проверки' if action=='release' else 'Выплата приостановлена для проверки'
    conn.execute('INSERT INTO alerts(user,event,body) VALUES(?,?,?)',(event['owner'],event['id'],message))


def snapshot(conn,transfer,summary):
    conn.executemany('INSERT INTO payout_scope VALUES(?,?,?)',
        [(transfer,row['event'],row['decision']) for row in summary['events'] if row['released']>0])


def scope_valid(conn,item,active):
    scope=conn.execute('SELECT event,decision FROM payout_scope WHERE transfer=?',(item['id'],)).fetchall()
    return bool(scope) and all(tuple(row) in active for row in scope)


def flag_holds(conn,transfers,events):
    active={(s['event'],s['decision']) for s in events if s['stage']=='released'}
    for t in transfers:
        if t['status'] in ('requested','processing'):
            t['suspended']=not scope_valid(conn,t,active)


def validate_transfer(conn,item,summary,user,data,stamp,claim,live):
    active={(s['event'],s['decision']) for s in summary['events'] if s['released']>0}
    if not scope_valid(conn,item,active):
        abort(409,'Проверки изменились. Отклоните заявку и запросите новую после сверки.')
    seller=conn.execute("""SELECT c.stamp FROM checks c JOIN users u ON u.id=c.user JOIN seller_details s ON s.user=u.id
        WHERE c.user=? AND c.status='approved' AND u.trusted AND NOT u.blocked""",(item['owner'],)).fetchone()
    if live and not seller:abort(403,'Сначала проверьте продавца')
    seller_stamp=seller[0] if seller else 0
    if claim:
        if data.get('recipientChecked') is not True:abort(400,'Сверьте получателя с документами и реквизитами банка')
        conn.execute('INSERT INTO recipient_checks VALUES(?,?,?,?)',(item['id'],user['id'],stamp,seller_stamp))
    elif not conn.execute('SELECT 1 FROM recipient_checks WHERE transfer=? AND actor=? AND sellerStamp=?',
                          (item['id'],user['id'],seller_stamp)).fetchone():
        abort(409,'Проверка реквизитов устарела. Нужна новая заявка.')
