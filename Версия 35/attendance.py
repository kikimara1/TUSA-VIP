"""Ephemeral 'I'm here' list for admitted guests. The API never accepts GPS data."""
from flask import abort, g, request

SCHEMA="""
CREATE TABLE IF NOT EXISTS at_venue(
 event INTEGER NOT NULL,user INTEGER NOT NULL,expires INTEGER NOT NULL,
 PRIMARY KEY(event,user),
 FOREIGN KEY(event,user) REFERENCES bookings(event,user) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS attendance_expiry ON at_venue(expires);
CREATE TRIGGER IF NOT EXISTS clear_attendance AFTER UPDATE OF date,status ON events
 WHEN new.status!='approved' OR new.date!=old.date BEGIN
 DELETE FROM at_venue WHERE event=old.id;
END;
CREATE TRIGGER IF NOT EXISTS leave_venue AFTER UPDATE OF blocked,version ON users
 WHEN new.blocked OR new.version!=old.version BEGIN
 DELETE FROM at_venue WHERE user=old.id;
END;
"""
DAY=86400000


def install(app, db, now, revision):
    @app.post('/api/attendance/<int:eid>')
    def attendance(eid):
        if not g.user:
            abort(401)
        if not 0<eid<=2**53:
            abort(400)
        data=request.get_json()
        if not isinstance(data,dict):
            abort(400)
        op=data.get('op')
        if op not in ('list','show','hide') or set(data)!=({'op','consent','revision'} if op=='show' else {'op'}):
            abort(400,'Разрешены только операции со статусом участия')
        uid=g.user['id']
        conn=db()
        conn.execute('BEGIN IMMEDIATE')
        stamp=now()
        conn.execute('DELETE FROM at_venue WHERE expires<=?',(stamp,))
        if op=='hide':
            conn.execute('DELETE FROM at_venue WHERE event=? AND user=?',(eid,uid))
            conn.commit()
            return dict(until=None,items=[])
        event=conn.execute("""SELECT e.date FROM events e JOIN bookings b ON b.event=e.id JOIN users u ON u.id=b.user
            WHERE e.id=? AND b.user=? AND b.used>0 AND e.status='approved' AND NOT u.blocked AND u.version=?
            AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.code=b.pass AND o.refund=1)""",(eid,uid,g.user['version'])).fetchone()
        if not event or not event['date']-DAY<=stamp<event['date']+DAY:
            abort(403,'Список доступен только прошедшим по билету в период входа')
        if op=='show':
            if data.get('consent') is not True or data.get('revision')!=revision:
                abort(400,'Подтвердите показ имени участникам этого события')
            until=min(stamp+90*60000,event['date']+DAY)
            conn.execute('INSERT OR REPLACE INTO at_venue VALUES(?,?,?)',(eid,uid,until))
            conn.execute('INSERT OR REPLACE INTO acceptances VALUES(?,?,?,?)',(uid,revision,'attendance',stamp))
        items=[dict(row) for row in conn.execute("""SELECT u.name,a.expires AS until,a.user=? AS mine
            FROM at_venue a JOIN users u ON a.user=u.id JOIN bookings b ON b.event=a.event AND b.user=u.id
            WHERE a.event=? AND b.used>0 AND NOT u.blocked
            AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.code=b.pass AND o.refund=1)
            AND NOT EXISTS(SELECT 1 FROM ignored WHERE (user=? AND target=u.id) OR (target=? AND user=u.id))
            ORDER BY mine DESC, a.expires DESC""",(uid,eid,uid,uid))]
        conn.commit()
        return dict(until=next((x['until'] for x in items if x['mine']),None),items=items,stamp=stamp)
