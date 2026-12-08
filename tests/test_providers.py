"""Exercise protocol adapters at the HTTP interface without live services."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from booktranslate.providers import HTTPTranslator


class ProviderTests(unittest.TestCase):
    def test_unsupported_legacy_configuration_fails_before_http(self):
        for cfg in ({'kind': 'completion'}, {'url': 'http://127.0.0.1:18265/completion'}):
            with self.subTest(config=cfg), self.assertRaises(ValueError):
                HTTPTranslator(cfg)

    def test_chat_request_and_truncation(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            reason = 'stop'
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                body = json.dumps({'choices': [{'finish_reason': self.reason,
                                   'message': {'content': '中文'}}]}).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            provider = HTTPTranslator({'kind': 'chat', 'name': 'test',
                'url': f'http://127.0.0.1:{server.server_port}/v1/chat/completions'})
            self.assertEqual(provider.complete('Translate', 'Hello')['content'], '中文')
            self.assertEqual(requests[0]['model'], 'test')
            self.assertEqual(requests[0]['messages'][0]['content'], 'Translate\n\nHello')
            Handler.reason = 'length'
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                provider.complete('Translate', 'Hello')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
