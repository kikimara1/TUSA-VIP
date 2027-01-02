"""Fixed loopback-only rehearsal. Uses an isolated temporary database and no real payments."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from math import ceil
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter
import requests
from waitress import create_server
import preview
import server
import vault


def run():
    with TemporaryDirectory() as tmp:
        app=preview.make_preview(tmp,[])
        room=app.config['ROOM']
        admin,owner=app.test_client(),app.test_client()
        def post(c,op,**body):
            r=c.post('/api/'+op,json=body,headers={'X-Tusa':'2'})
            if r.status_code!=200:
                raise RuntimeError(op,r.status_code)
        post(admin,'enterRoom',code=room['host'],adult=True)
        post(owner,'enterRoom',code=room['pin'],adult=True,name='Организатор')
        post(owner,'roomPlan',tier='VIP')
        post(owner,'create',title='Тест входа',date=server.now()+3600000,art=0,genre='Квартирники',
             city='Пермь',place='Сцена',description='Музыка',quiet=True,cap=50,capacity=50,
             responsible=True,price=490,vip=700)
        eid=next(e['id'] for e in owner.get('/api').json['events'] if e['title']=='Тест входа')
        post(admin,'approve',id=eid,checked=True)
        clients=[]
        codes=[]
        for i in range(24):
            guest=app.test_client()
            post(guest,'enterRoom',code=room['pin'],adult=True,name=f'Гость {i+1}')
            post(guest,'join',id=eid,tier='VIP')
            clients.append(guest)
            codes.append(next(e['ticket'] for e in guest.get('/api').json['events'] if e['id']==eid))
        http=create_server(app,host='127.0.0.1',port=0,threads=8)
        base='http://127.0.0.1:'+str(http.effective_port)
        t=Thread(target=http.run,daemon=True)
        t.start()
        def call(job):
            op,c,i=job
            key=app.config['SESSION_COOKIE_NAME']
            start=perf_counter()
            with requests.Session() as s:
                s.trust_env=False
                s.cookies.set(key,c.get_cookie(key).value)
                if op=='api':
                    r=s.get(base+'/api',timeout=15,allow_redirects=False)
                    assert r.json()['me']['name']==f'Гость {i+1}'
                else:
                    r=s.post(base+'/api/'+op,json={'id':eid,'code':codes[i]},
                             headers={'X-Tusa':'2'},timeout=15,allow_redirects=False)
            return r.status_code,r.json().get('status'),1000*(perf_counter()-start)
        try:
            with ThreadPoolExecutor(max_workers=8) as pool:
                for op in ('api','checkTicket','scan'):
                    jobs=[(op,c if op=='api' else owner,i) for i,c in enumerate(clients)
                          for _ in range(2 if op=='scan' else 3)]
                    started=perf_counter()
                    results=list(pool.map(call,jobs))
                    elapsed=perf_counter()-started
                    ms=sorted(x[2] for x in results)
                    ok=sum(a==200 and b=={'api':None,'checkTicket':'valid','scan':'admitted'}[op] for a,b,_ in results)
                    duplicate=sum(a==409 and b=='used' for a,b,_ in results)
                    print(f'{op}: {len(ms)} requests, {ok} OK, {duplicate} duplicates, '
                          f'p50 {ms[len(ms)//2]:.0f} ms, p95 {ms[ceil(.95*len(ms))-1]:.0f} ms, {len(ms)/elapsed:.1f} req/s')
                    assert (ok,duplicate)==((24,24) if op=='scan' else (72,0))
            with closing(vault.connect(app.config['DATABASE'],app.config['DB_KEY'],readonly=True)) as db:
                vault.check(db)
                assert db.execute('SELECT count(*) FROM bookings WHERE used>0').fetchone()[0]==24
            print('PASS: 24 unique admissions, database integrity OK')
        finally:
            http.close()
            t.join(3)


if __name__=='__main__':
    run()
