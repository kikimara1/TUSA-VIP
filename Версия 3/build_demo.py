"""Bundle an offline demonstration using only fresh, synthetic data."""
import base64
import json
import tempfile
from pathlib import Path
from server import create_app

with tempfile.TemporaryDirectory() as tmp:
    app = create_app(dict(DATABASE=Path(tmp)/'demo.sqlite', DEMO=True, SHOP=None, KEY=None,
                          TEST_SHOP=False, PRICE=499))
    state = app.test_client().get('/api').get_json()
    assert len(state['events']) == 10 and not state['me']
    script = 'const DEMO='+json.dumps(state, ensure_ascii=False)+';\n'
    script += Path('offline.js').read_text(encoding='utf8')+'\n'+Path('app.js').read_text(encoding='utf8')
    html = Path('index.html').read_text(encoding='utf8')
    html = html.replace('<script src="app.js"></script>', '<script>'+script+'</script>')
    html = html.replace('url(posters.webp)', 'url(data:image/webp;base64,'+
                        base64.b64encode(Path('posters.webp').read_bytes()).decode()+')')
    for name in ['Pulse','Orbit','Club']:
        Path('TUSA-'+name+'.html').write_text(html.replace('<body>', '<body class="'+name+'">'), encoding='utf8')
