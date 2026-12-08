"""Sentence CLI through a local fake HTTP service."""
import contextlib
import io
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from booktranslate.__main__ import main


class TextCLITests(unittest.TestCase):
    def test_sentence_output_json_and_failures(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            truncated = False
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                body = json.dumps({'choices': [{'message': {'content': '你好，世界！'}, 'finish_reason': 'length' if self.truncated else 'stop'}]}).encode()
                self.send_response(200); self.end_headers(); self.wfile.write(body)
            def log_message(self, *args): pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        def run(text, *extra):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = main(['text', text, '--url', f'http://127.0.0.1:{server.server_port}/v1/chat/completions', *extra])
            return code, out.getvalue(), err.getvalue()
        try:
            code, out, err = run('Hello world!')
            self.assertEqual((code, out, err), (0, '你好，世界！\n', ''))
            self.assertIn('Hello world!', requests[0]['messages'][0]['content'])
            self.assertEqual(requests[0]['model'], 'hy-mt3-7b')
            code, out, _ = run('Hello', '--json')
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out), {'translation': '你好，世界！'})
            count = len(requests)
            self.assertEqual(run('   ')[0], 2)
            self.assertEqual(len(requests), count)
            Handler.truncated = True
            code, out, err = run('Hello')
            self.assertEqual(code, 2); self.assertEqual(out, '')
            self.assertIn('incomplete', err)
        finally:
            server.shutdown(); server.server_close(); thread.join()
