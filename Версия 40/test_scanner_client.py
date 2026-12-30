"""A real loopback HTTP round trip with ephemeral credentials. No third-party service."""
import unittest
from unittest.mock import patch
from threading import Thread
from werkzeug.serving import make_server, WSGIRequestHandler

from scanner_client import Scanner
import test_gate


class QuietHandler(WSGIRequestHandler):
    def log(self,*args,**kwargs):
        pass


class ReferenceClient(unittest.TestCase):
    def test_scanner(self):
        fixture=test_gate.GateTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.prepare()
        fixture.app.config['PUBLIC']=''
        server=make_server('127.0.0.1',0,fixture.app,request_handler=QuietHandler)
        port=server.server_port
        self.addCleanup(server.server_close)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        scanner=Scanner(f'http://127.0.0.1:{port}',1,fixture.token)
        self.assertEqual(scanner.send('https://example.org/'),'invalid')
        self.assertEqual(scanner.send(fixture.ticket),'valid')
        with patch('scanner_client.secrets.token_urlsafe',return_value='repeat_key_on_retry_0001'):
            self.assertEqual(scanner.send(fixture.ticket,True),'admitted')
            self.assertEqual(scanner.send(fixture.ticket,True),'already_recorded')
        self.assertEqual(scanner.send(fixture.ticket),'used')
        fixture.manage(dict(op='revoke',device=fixture.grant['device']))
        self.assertEqual(scanner.send(fixture.ticket),'unauthorized')

    def test_origin(self):
        for origin in ('http://site.ru','https://user@site.ru','https://example.org/?key=pass','https://site.ru/auth'):
            with self.assertRaises(ValueError):
                Scanner(origin,1,'tusa_'+'X'*43)
