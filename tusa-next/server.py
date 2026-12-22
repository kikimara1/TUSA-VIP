import os
import secrets
from datetime import datetime, timedelta
from flask import Flask, request, session, abort, send_from_directory
from models import db, Party, User, Ticket

app = Flask(__name__, static_folder=None)
os.makedirs(app.instance_path, exist_ok=True)
key = os.path.join(app.instance_path, 'session-key')
if not os.path.exists(key):
    with open(key, 'xb') as f:
        f.write(secrets.token_bytes(32))
with open(key, 'rb') as f:
    app.secret_key = f.read()
app.config.update(SQLALCHEMY_DATABASE_URI='sqlite:///preview.db',
                  SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=16384)
db.init_app(app)

with app.app_context():
    db.create_all()
    host = User.query.filter_by(username='TUSA').first()
    if not host:
        host = User(username='TUSA', password_hash='!')
        db.session.add(host)
        db.session.commit()
    if not Party.query.filter(Party.date > datetime.utcnow(), Party.organizer_id == host.id).first():
        for i, (name, genre, place, info) in enumerate([
            ('Signal Night','Техно','Склад 17','Два танцпола в старом цехе. В полночь включаем лазеры и переходим на жёсткое техно.'),
            ('Розовый шум','Поп','Студия 8','Караоке, хиты нулевых и быстрые знакомства за общим столом. Дресс-код — розовый.'),
            ('Roof Session','Хаус','Крыша Мира','Встречаем закат с винилом, лимонадами и видом на город. Возьми лёгкую куртку.'),
            ('Новые лица','Знакомства','Лофт 12','Знакомимся в парах и собираем команды для музыкального квиза.'),
            ('Bass Station','Хип-хоп','Блок А','Открытый микрофон и танцевальный круг для всех желающих.'),
            ('Afterglow','Хаус','Терраса','Мелодичный хаус и поздний бранч на открытой террасе.')]):
            date = (datetime.utcnow()+timedelta(days=i+1)).replace(hour=[19,17,15,16,19,10][i],minute=0,second=0,microsecond=0)
            db.session.add(Party(title=name,genre=genre,location=place,description=info,
                city=['Москва','Москва','Санкт-Петербург','Казань','Москва','Санкт-Петербург'][i],
                date=date, organizer_id=host.id, status='approved',ticket_price=0,theme=str(i),
                total_tickets=40,available_tickets=40))
        db.session.commit()

@app.get('/')
def home():
    return send_from_directory(app.root_path, 'TUSA.html')

@app.route('/events', methods=['GET','POST'])
def events():
    if request.method == 'POST' and not request.is_json:
        abort(415)
    if 'uid' not in session:
        guest = User(username=secrets.token_hex(16), password_hash='!')
        db.session.add(guest)
        db.session.commit()
        session.permanent = True
        session['uid'] = guest.id
    uid = session['uid']
    if request.method == 'POST':
        data = request.get_json()
        if not isinstance(data, dict):
            abort(400)
        if 'id' in data:
            if type(data['id']) != int:
                abort(400)
            db.session.execute(db.text('BEGIN IMMEDIATE'))
            p = db.get_or_404(Party, data['id'])
            ticket = Ticket.query.filter_by(party_id=p.id,buyer_id=uid).first()
            if p.date <= datetime.utcnow() or p.organizer_id == uid:
                abort(409)
            if data.get('action') == 'join' and not ticket and p.available_tickets > 0:
                db.session.add(Ticket(party_id=p.id,buyer_id=uid,price=0))
                p.available_tickets -= 1
            elif data.get('action') == 'leave' and ticket:
                db.session.delete(ticket)
                p.available_tickets += 1
            else:
                abort(409)
        else:
            try:
                fields = {k:data[k].strip() for k in ('title','city','location','genre','description')}
                date = datetime.strptime(data['date'],'%Y-%m-%dT%H:%M:%S.%fZ')
                cap = int(data['cap'])
            except (ValueError,TypeError,KeyError,AttributeError):
                abort(400)
            if not 1 <= cap <= 500 or date <= datetime.utcnow() or any(
                not v or len(v) > (600 if k=='description' else 60) for k,v in fields.items()):
                abort(400)
            db.session.add(Party(**fields,date=date,organizer_id=uid,ticket_price=0,
                status='approved',total_tickets=cap,available_tickets=cap,theme='3'))
        db.session.commit()
    joined = {t.party_id for t in Ticket.query.filter_by(buyer_id=uid)}
    return [dict(id=p.id,title=p.title,city=p.city,location=p.location,genre=p.genre,
        description=p.description,date=p.date.isoformat()+'Z',cap=p.total_tickets,
        left=p.available_tickets,art=int(p.theme),mine=p.organizer_id==uid,joined=p.id in joined)
        for p in Party.query.filter(Party.date>datetime.utcnow(),Party.status=='approved').order_by(Party.date)]

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=3000)
