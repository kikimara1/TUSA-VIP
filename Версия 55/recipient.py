"""Contract for a hosted recipient-onboarding gateway. No card data in TUSA."""
import os
import re
import secrets
from urllib.parse import urlsplit
import requests
from flask import abort

SCHEMA="""
CREATE TABLE IF NOT EXISTS recipients(user INTEGER PRIMARY KEY, ref TEXT UNIQUE, token TEXT UNIQUE, last4 TEXT, seller INTEGER, created INTEGER);
"""


def config():
    origin=os.getenv('TUSA_RECIPIENT_ORIGIN','')
    key=os.getenv('TUSA_RECIPIENT_KEY','')
    return (origin,key) if re.fullmatch(r'https://[a-z0-9.-]+',origin) and key else ('','')


def info(db,uid,enabled):
    row=db.execute('SELECT r.last4 FROM recipients r JOIN checks c ON c.user=r.user AND c.stamp=r.seller AND c.status="approved" WHERE r.user=?',(uid,)).fetchone()
    return dict(enabled=bool(enabled and config()[0]),pending=bool(row and not row[0]),last4=row[0] if row else None)


def bind(db,user,action,stamp,public):
    origin,key=config()
    if not origin or not public:abort(503,'Партнёр выплат пока не подключён')
    uid=user['id']
    seller=db.execute("SELECT inn,stamp FROM checks WHERE user=? AND status='approved'",(uid,)).fetchone()
    if not user['trusted'] or not seller:abort(403,'Сначала пройдите проверку организатора')
    row=db.execute('SELECT * FROM recipients WHERE user=?',(uid,)).fetchone()
    start=action=='startBinding'
    if not start and (not row or row['seller']!=seller['stamp'] or row['token']):abort(409)
    ref=secrets.token_hex(24) if start else row['ref']
    try:
        res=requests.post(origin+('/sessions' if start else '/status'),
            headers={'Authorization':'Bearer '+key},allow_redirects=False,timeout=8,
            json=dict(reference=ref,return_url=public+'/') if start else dict(reference=ref))
        if res.status_code not in (200,201):raise ValueError
        data=res.json()
        if not isinstance(data,dict) or data.get('reference')!=ref:raise ValueError
        if start:
            url=data.get('url')
            if not isinstance(url,str) or not url.startswith(origin+'/') or urlsplit(url).netloc!=urlsplit(origin).netloc:raise ValueError
        else:
            if data.get('status')!='verified':abort(409,'Подтверждение ещё не получено')
            if data.get('inn')!=seller['inn']:abort(403,'ИНН получателя не совпадает с заявкой')
            for name,pattern in [('token',r'[A-Za-z0-9_-]{16,150}'),('last4',r'[0-9]{4}')]:
                if not isinstance(data.get(name),str) or not re.fullmatch(pattern,data[name]):raise ValueError
    except (requests.RequestException,ValueError):
        abort(502,'Партнёр не подтвердил операцию')
    db.execute('BEGIN IMMEDIATE')
    if db.execute("SELECT 1 FROM transfers WHERE owner=? AND status IN ('requested','processing')",(uid,)).fetchone():
        abort(409,'Сначала завершите текущую выплату')
    if not db.execute("SELECT 1 FROM checks WHERE user=? AND stamp=? AND status='approved'",(uid,seller['stamp'])).fetchone():abort(409)
    if start:
        db.execute('INSERT INTO recipients(user,ref,seller,created) VALUES(?,?,?,?) ON CONFLICT(user) DO UPDATE SET ref=excluded.ref,seller=excluded.seller,created=excluded.created,token=NULL,last4=NULL',(uid,ref,seller['stamp'],stamp))
    elif not db.execute('UPDATE OR IGNORE recipients SET token=?,last4=? WHERE user=? AND ref=? AND token IS NULL',(data['token'],data['last4'],uid,ref)).rowcount:abort(409,'Сессия устарела или реквизиты уже используются')
    db.commit()
    return dict(url=url) if start else {}
