"""Settlement amounts are integer kopecks. Existing orders.amount is in whole rubles."""
import csv
import settlement
import io
import re
import secrets
import sqlcipher3 as sqlite3
from datetime import datetime, timezone

from flask import abort, Response

DAY = 86400000
SCHEMA = """
CREATE TABLE IF NOT EXISTS rates(
    sale TEXT PRIMARY KEY REFERENCES orders(id), bps INTEGER NOT NULL CHECK(bps BETWEEN 0 AND 10000));
CREATE TABLE IF NOT EXISTS transfers(
    id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
    amount INTEGER NOT NULL CHECK(amount>0), status TEXT NOT NULL DEFAULT 'requested',
    created INTEGER NOT NULL, updated INTEGER NOT NULL, operator INTEGER, reference TEXT UNIQUE, reason TEXT);
CREATE TRIGGER IF NOT EXISTS audit_transfer AFTER UPDATE OF status ON transfers
WHEN old.status!=new.status BEGIN
    INSERT INTO audit(stamp,actor,action,subject) VALUES(new.updated,new.operator,new.status,new.id);
END;
CREATE UNIQUE INDEX IF NOT EXISTS active_transfer ON transfers(owner)
    WHERE status IN ('requested','processing');
CREATE TABLE IF NOT EXISTS partial_returns(sale TEXT PRIMARY KEY REFERENCES orders(id),rub INTEGER CHECK(rub>0));
CREATE TABLE IF NOT EXISTS fiscal(sale TEXT PRIMARY KEY REFERENCES orders(id),mail TEXT,vat INTEGER,payment TEXT DEFAULT 'pending',refund TEXT);
CREATE TRIGGER IF NOT EXISTS reset_partial AFTER UPDATE OF status ON events WHEN new.status='canceled' BEGIN
 DELETE FROM partial_returns WHERE sale IN (SELECT id FROM orders WHERE event=new.id AND status='paid') AND sale NOT IN (SELECT sale FROM refund_jobs);
END;
CREATE TABLE IF NOT EXISTS refund_jobs(
    sale TEXT PRIMARY KEY REFERENCES orders(id), token TEXT UNIQUE, created INTEGER, remote TEXT UNIQUE);
CREATE INDEX IF NOT EXISTS sales_by_event ON orders(event,status);
CREATE TRIGGER IF NOT EXISTS canceled_refunds AFTER UPDATE OF status ON events
WHEN new.status='canceled' AND old.status!='canceled' BEGIN
    UPDATE orders SET refund=1 WHERE event=new.id AND status='paid';
END;
UPDATE orders SET refund=1 WHERE status='paid' AND refund!=1
    AND event IN (SELECT id FROM events WHERE status='canceled');
UPDATE orders SET refund=0 WHERE status='refunded' AND refund!=0;
CREATE VIEW IF NOT EXISTS settlement_sales AS
SELECT o.id, e.id AS event, e.title, e.owner, e.date, e.status AS event_status,
       o.status, o.refund, o.paid_at, o.tier, o.amount*100 AS gross,
       coalesce(r.bps,0) AS bps, (o.amount*coalesce(r.bps,0)+50)/100 AS fee
FROM orders o JOIN events e ON o.event=e.id LEFT JOIN rates r ON r.sale=o.id
WHERE o.status IN ('paid','refunded') AND e.demo=0;
"""


def statement(conn, owner, stamp):
    events = conn.execute("""
        SELECT event,title,date,count(*) AS sold,
          sum(gross) AS gross,
          sum(CASE WHEN status='refunded' THEN coalesce((SELECT rub*100 FROM partial_returns WHERE sale=id),gross) ELSE 0 END) AS returned,
          sum(CASE WHEN status='refunded' THEN gross-coalesce((SELECT rub*100 FROM partial_returns WHERE sale=id),gross) ELSE 0 END) AS retained,
          sum(CASE WHEN status='paid' AND refund=1 THEN gross ELSE 0 END) AS reviewing,
          sum(CASE WHEN status='paid' AND refund!=1 THEN fee ELSE 0 END) AS fees,
          0 AS released
        FROM settlement_sales WHERE owner=? GROUP BY event ORDER BY date DESC
        """, (owner,)).fetchall()
    status={r['event']:r for r in settlement.reviews(conn,stamp,owner)}
    events=[dict(row) for row in events]
    for event in events:
        gate=status[event['event']]
        event.update({k:gate[k] for k in ('stage','earliest','finish','positive','issues','decision')})
        if gate['stage']=='released':event['released']=gate['amount']
    history = [dict(row) for row in conn.execute(
        'SELECT id,amount,status,created,updated,reason,reference FROM transfers WHERE owner=? ORDER BY id DESC',
        (owner,))]
    settlement.flag_holds(conn,history,events)
    totals = {key: sum(row[key] for row in events)
              for key in ('sold','gross','returned','retained','reviewing','fees','released')}
    totals['net'] = totals['gross']-totals['returned']-totals['reviewing']-totals['fees']
    totals['held'] = totals['net']-totals['released']
    totals['sent'] = sum(t['amount'] for t in history if t['status']=='sent')
    totals['reserved'] = sum(t['amount'] for t in history if t['status'] in ('requested','processing'))
    totals['balance'] = totals['released']-totals['sent']-totals['reserved']
    return dict(totals, events=[dict(row) for row in events], history=history)


def payout(conn, user, action, data, stamp, live=False):
    if not conn.in_transaction:conn.execute('BEGIN IMMEDIATE')
    uid = user['id']
    if action=='payoutRequest':
        summary = statement(conn, uid, stamp)
        amount = summary['balance']
        if summary['reserved'] or amount<=0 or type(data.get('amount')) is not int or data['amount']!=amount:
            abort(409,'Баланс изменился или заявка уже подана. Обновите страницу.')
        transfer=conn.execute('INSERT INTO transfers(owner,amount,created,updated) VALUES(?,?,?,?)',
                     (uid,amount,stamp,stamp)).lastrowid
        settlement.snapshot(conn,transfer,summary)
    else:
        if not user['admin']:
            abort(403)
        if type(data.get('id')) is not int or not 1<=data['id']<=2**53:
            abort(400)
        item = conn.execute("SELECT * FROM transfers WHERE id=? AND status IN ('requested','processing')",
                            (data['id'],)).fetchone()
        if not item:
            abort(409,'Заявка уже обработана')
        if item['owner']==uid:
            abort(403,'Свою заявку должен обработать другой администратор')
        if item['operator'] and item['operator']!=uid:
            abort(409,'Заявку обрабатывает другой администратор')
        reference = reason = None
        if action=='payoutReject':
            reason = data.get('reason')
            if not isinstance(reason,str) or not 1<=len(reason.strip())<=200:
                abort(400,'Укажите причину отказа')
            status='rejected'
        else:
            current=statement(conn,item['owner'],stamp)
            if current['balance']<0:
                abort(409,'Сумма изменилась после возврата. Проверьте расчёты до перевода.')
            if action=='payoutClaim' and item['status']=='requested':
                settlement.validate_transfer(conn,item,current,user,data,stamp,True,live)
                status='processing'
            elif action=='payoutSent' and item['status']=='processing':
                settlement.validate_transfer(conn,item,current,user,data,stamp,False,live)
                reference=data.get('reference')
                if not isinstance(reference,str) or not re.fullmatch(r'[\w./-]{3,80}',reference):
                    abort(400,'Введите номер выполненной банковской операции')
                status='sent'
            else:
                abort(409,'Проверьте статус заявки')
        try:
            conn.execute('UPDATE transfers SET status=?,operator=?,updated=?,reference=?,reason=? WHERE id=?',
                         (status,uid,stamp,reference,reason,item['id']))
        except sqlite3.IntegrityError:
            abort(409,'Этот номер перевода уже записан')
        notice={'sent':'Выплата отмечена как выполненная','processing':'Выплата в обработке',
                'rejected':'Заявка отклонена. Подробности в разделе «Финансы»'}[status]
        conn.execute('INSERT INTO alerts(user,event,body) VALUES(?,0,?)',(item['owner'],notice))
    conn.commit()
    return {}


def attach_receipt(conn, order, payload):
    item=conn.execute('SELECT * FROM fiscal WHERE sale=?',(order['id'],)).fetchone()
    if item:
        payload['receipt']=dict(customer=dict(email=item['mail']),items=[dict(
            description='Билет на событие №'+str(order['event']) if order['event'] else 'Подписка TUSA '+order['tier'],
            quantity='1.00',amount=payload['amount'],vat_code=item['vat'],payment_mode='full_payment',payment_subject='service')])
    return payload


def expected_return(conn,order):
    part=conn.execute('SELECT rub FROM partial_returns WHERE sale=?',(order['id'],)).fetchone()
    return part[0] if part else order['amount']


def mark_returned(conn, order):
    changed=conn.execute("""UPDATE orders SET status='refunded',refund=0 WHERE id=? AND status='paid'""",
                         (order['id'],)).rowcount
    if changed:
        current=conn.execute('SELECT user,code FROM orders WHERE id=?',(order['id'],)).fetchone()
        conn.execute('DELETE FROM bookings WHERE event=? AND pass=?',(order['event'],current['code']))
        conn.execute("""INSERT INTO alerts(user,event,body)
            SELECT user,?,'Возврат подтверждён. Деньги вернутся на исходный счёт.'
            FROM (SELECT user FROM orders WHERE id=? UNION SELECT user FROM payers WHERE id=?)""",
            (order['event'],order['id'],order['id']))
    conn.commit()
    return {'message':'Возврат подтверждён'}


def check_return(conn, order, cfg, gateway):
    payment=gateway(cfg,'GET','/'+order['remote'])
    amount=payment.get('refunded_amount')
    if (payment.get('id')!=order['remote'] or payment.get('test',cfg['TEST_SHOP']) is not cfg['TEST_SHOP']
            or not isinstance(amount,dict) or amount.get('currency')!='RUB'
            or amount.get('value')!=f"{expected_return(conn,order)}.00"):
        abort(409,'ЮKassa пока не подтвердила сумму возврата')
    return mark_returned(conn,order)


def refund(conn, oid, action, cfg, gateway, stamp):
    conn.execute('BEGIN IMMEDIATE')
    order=conn.execute("""SELECT o.*,e.status AS event_status FROM orders o JOIN events e ON e.id=o.event
                      WHERE o.id=? AND o.refund=1 AND o.status='paid'""",(oid,)).fetchone()
    if not order:
        abort(409,'Заявка уже обработана')
    job=conn.execute('SELECT * FROM refund_jobs WHERE sale=?',(oid,)).fetchone()
    if action=='refundDeny':
        if job or order['event_status']=='canceled':
            abort(409,'Отказ недоступен для этой заявки')
        conn.execute('DELETE FROM partial_returns WHERE sale=?',(oid,))
        conn.execute('UPDATE orders SET refund=2 WHERE id=?',(oid,))
        conn.execute("INSERT INTO alerts(user,event,body) VALUES(?,?,'Возврат отклонён')",
                     (order['user'],order['event']))
        conn.commit()
        return {'message':'Заявка отклонена'}
    if action=='refundCheck':
        conn.commit()
        return check_return(conn,order,cfg,gateway)
    if not job:
        conn.execute('INSERT INTO refund_jobs(sale,token,created) VALUES(?,?,?)',
                     (oid,secrets.token_hex(16),stamp))
        job=conn.execute('SELECT * FROM refund_jobs WHERE sale=?',(oid,)).fetchone()
    conn.commit()
    amount={'currency':'RUB','value':f"{expected_return(conn,order)}.00"}
    if job['remote']:
        response=gateway(cfg,'GET','/'+job['remote'],resource='refunds')
    elif stamp-job['created']>=DAY:
        abort(409,'Проверьте операцию в кабинете ЮKassa. После суток повторная отправка заблокирована.')
    else:
        response=gateway(cfg,'POST',resource='refunds',headers={'Idempotence-Key':job['token']},
                         json=attach_receipt(conn,order,{'payment_id':order['remote'],'amount':amount}))
    rid=response.get('id')
    if (not isinstance(rid,str) or not re.fullmatch(r'[\w-]{1,80}',rid)
            or job['remote'] and job['remote']!=rid
            or response.get('payment_id')!=order['remote'] or response.get('amount')!=amount
            or response.get('status') not in ('succeeded','pending','canceled')):
        abort(502,'Проверьте ответ ЮKassa и статус возврата')
    if response['status']=='canceled':
        conn.execute('DELETE FROM refund_jobs WHERE sale=? AND token=?',(oid,job['token']))
        conn.commit()
        return {'message':'ЮKassa отменила операцию. Заявка осталась открытой.'}
    conn.execute('UPDATE fiscal SET refund=? WHERE sale=?',(response.get('receipt_registration','pending'),oid))
    conn.execute('UPDATE refund_jobs SET remote=? WHERE sale=? AND token=?',(rid,oid,job['token']))
    if response['status']=='succeeded':
        return mark_returned(conn,order)
    conn.commit()
    return {'message':'Возврат в обработке у ЮKassa'}


def csv_report(conn, owner, stamp):
    output=io.StringIO()
    writer=csv.writer(output,delimiter=';')
    writer.writerow(['Событие','Название','Дата оплаты UTC','Тариф','Статус','Сумма ₽','Ставка %','Комиссия ₽','Начислено ₽','Возвращено ₽','Удержано до сверки ₽'])
    statuses={'paid':'Оплачено','refunded':'Возвращено','review':'Возврат на проверке'}
    def decimal(value):
        return f'{value//100},{value%100:02}'
    for sale in conn.execute('SELECT * FROM settlement_sales WHERE owner=? ORDER BY paid_at DESC',(owner,)):
        status='review' if sale['refund']==1 else sale['status']
        fee=sale['fee'] if status=='paid' else 0
        net=sale['gross']-fee if status=='paid' else 0
        returned=expected_return(conn,dict(sale,amount=sale['gross']//100))*100 if status=='refunded' else 0
        retained=sale['gross']-returned if status=='refunded' else 0
        title=sale['title']
        if title.lstrip().startswith(('=','+','-','@')):
            title="'"+title
        paid=datetime.fromtimestamp(sale['paid_at']/1000,timezone.utc).strftime('%Y-%m-%d %H:%M')
        writer.writerow([sale['event'],title,paid,sale['tier'],statuses[status],decimal(sale['gross']),
                         decimal(sale['bps']),decimal(fee),decimal(net),decimal(returned),decimal(retained)])
    return Response('\ufeff'+output.getvalue(),content_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition':f'attachment; filename="tusa-sales-{stamp}.csv"'})
