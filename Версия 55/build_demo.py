"""Bundle an offline demonstration using only fresh, synthetic data."""
import base64
import json
import legal
import tempfile
from pathlib import Path
from server import create_app

with tempfile.TemporaryDirectory() as tmp:
    app = create_app(dict(DATABASE=Path(tmp)/'demo.sqlite', DEMO=True, SHOP=None, KEY=None,
                          OPERATOR='', PUBLIC='', TEST_SHOP=False, PRICE=499, PRO_PRICE=999, FEE_BPS=500))
    state = app.test_client().get('/api').get_json()
    assert len(state['events']) == 10 and not state['me']
    state.update(mail=False,telegram=False,legal=legal.pack(offline=True))
    script = 'const DEMO='+json.dumps(state, ensure_ascii=False)+';\n'
    script += Path('offline.js').read_text(encoding='utf8')+'\n'+Path('app.js').read_text(encoding='utf8')
    html = Path('index.html').read_text(encoding='utf8')
    html=html.replace('<link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/assets/icon192.png">','')
    html=html.replace('<a href="/legal/recommendations">Правила рекомендаций</a> · <a href="/legal/privacy">Политика обработки данных</a>','<button class="clear link" data-do="privacyCenter">Правила и настройки</button>')
    html = html.replace('<script src="app.js"></script>', '<script>'+script+'</script>')
    html = html.replace('url(posters.webp)', 'url(data:image/webp;base64,'+
                        base64.b64encode(Path('posters.webp').read_bytes()).decode()+')')
    html=html.replace('<link rel="stylesheet" href="assets/leaflet.css">','<style>'+Path('assets/leaflet.css').read_text()+'</style>')
    sheet=base64.b64encode(Path('assets/meetups.webp').read_bytes()).decode()
    html=html.replace('url(assets/meetups.webp)', 'url(data:image/webp;base64,'+sheet+')')
    html=html.replace('<link rel="stylesheet" href="assets/studio.css">','<style>'+Path('assets/studio.css').read_text()+'</style>')
    wide=base64.b64encode(Path('assets/pulse-wide.webp').read_bytes()).decode()
    html=html.replace('url(pulse-wide.webp)','url(data:image/webp;base64,'+wide+')')
    for file in ('pulse42.webp','solar42.webp'):
        encoded = base64.b64encode((Path('assets')/file).read_bytes()).decode()
        html=html.replace('url('+file+')','url(data:image/webp;base64,'+encoded+')')
    for name in ('leaflet','qrcode','jsQR','admission','atlas'):
        js=Path('assets/'+name+'.js').read_text().replace('</script>',r'<\/script>')
        html=html.replace('<script src="assets/'+name+'.js"></script>', '<script>'+js+'\n</script>')
    for file in Path('assets').glob('*.woff2'):
        font=base64.b64encode(file.read_bytes()).decode()
        html=html.replace('url('+file.as_posix()+')','url(data:font/woff2;base64,'+font+')')
    for file in Path('assets').glob('*.LICENSE'):
        html+='\n<!-- '+file.name+'\n'+file.read_text().replace('-->', '–>')+' -->'
    Path('TUSA-Neon-v55.html').write_text(html,encoding='utf8')
