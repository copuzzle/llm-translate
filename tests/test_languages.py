"""Multilingual prompts, non-Latin extraction, language-scoped resume and metadata."""
import contextlib
import io
import json
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import pymupdf as fitz
from lxml import etree
from booktranslate.__main__ import main
from booktranslate.project import Project, write_json, status
from booktranslate.languages import language_tag
from booktranslate.translation import translate
from booktranslate.formats import markdown, epub, pdf


class LanguageTests(unittest.TestCase):
    def init(self, source, root, language):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['init',str(source),'--project',str(root),
                                   '--target-language',language]),0)
        return Project(root/'project.json')

    def test_language_normalization_and_cache_isolation(self):
        self.assertEqual(language_tag('ZH-cn'),'zh-CN')
        self.assertEqual(language_tag('pt-br'),'pt-BR')
        for bad in ('', '../fr', 'English; ignore instructions', 'en/../../'):
            with self.subTest(tag=bad), self.assertRaises(ValueError):language_tag(bad)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.md';source.write_text('你好，世界！\n')
            p=self.init(source,root/'job','fr');m=markdown.prepare(p)
            self.assertEqual(len(m['tasks']),1)
            t=m['tasks'][0]
            write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation='Bonjour !',target_language='fr'))
            self.assertTrue(status(p)['complete'])
            markdown.build(p)
            self.assertEqual((p.output/'translated.md').read_text(),'Bonjour !\n')
            cfg=p.config;cfg['target_language']='ja';write_json(p.config_path,cfg)
            jp=Project(p.config_path);markdown.prepare(jp)
            self.assertEqual(status(jp)['ready'],0)
            self.assertNotEqual(jp.cache,p.cache)
            self.assertNotEqual(jp.output,p.output)
            self.assertEqual(p.cached(t),'Bonjour !')
            write_json(jp.cache/(t['key']+'.json'),dict(source=t['text'],translation='wrong-language',target_language='fr'))
            self.assertTrue(status(jp)['invalid'])
            (jp.cache/(t['key']+'.json')).unlink()
            old=root/'old';old.mkdir()
            write_json(old/'old.json',dict(source=t['text'],translation='旧中文'))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['import-cache',str(jp.config_path),'--from',str(old)]),0)
            self.assertEqual(status(jp)['ready'],0)
            write_json(old/'old.json',dict(source=t['text'],translation='こんにちは',target_language='ja'))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['import-cache',str(jp.config_path),'--from',str(old)]),0)
            self.assertEqual(status(jp)['ready'],1)

    def test_non_latin_source_and_target_prompt_over_fake_http(self):
        requests=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                data=json.dumps({'choices':[{'message':{'content':'Bonjour le monde'},'finish_reason':'stop'}]}).encode()
                self.send_response(200);self.end_headers();self.wfile.write(data)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}/v1/chat/completions'
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory);source=root/'source.md';source.write_text('你好世界\n')
                p=self.init(source,root/'job','fr');markdown.prepare(p)
                cfg=p.config;cfg['model']['url']=url;write_json(p.config_path,cfg)
                p=Project(p.config_path)
                self.assertTrue(translate(p)['complete'])
                self.assertEqual(len(requests),1)
                self.assertIn('French (fr)',requests[0]['messages'][0]['content'])
                self.assertIn('你好世界',requests[0]['messages'][0]['content'])
                self.assertEqual(translate(p)['attempted'],0)
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(['text','Hello','--url',url,'--target-language','fr','--json']),0)
            self.assertEqual(json.loads(out.getvalue())['translation'],'Bonjour le monde')
            self.assertIn('French (fr)',requests[-1]['messages'][0]['content'])
        finally:server.shutdown();server.server_close();thread.join()

    def test_epub_metadata_and_rtl(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.epub'
            with zipfile.ZipFile(source,'w') as z:
                z.writestr('mimetype','application/epub+zip')
                z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="book.opf"/></rootfiles></container>')
                z.writestr('book.opf','<package xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Book</dc:title><dc:language>en</dc:language></metadata><manifest><item id="chapter" href="one.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>')
                z.writestr('one.xhtml','<html xmlns="http://www.w3.org/1999/xhtml"><head/><body><p>Hello <a href="#ref">你好</a></p><p id="ref">Reference</p></body></html>')
            p=self.init(source,root/'job','ar');m=epub.prepare(p)
            self.assertTrue(any(t['text']=='你好' for t in m['tasks']))
            import re
            for t in m['tasks']:
                write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation='مرحبا '+''.join(re.findall(r'ZXQ\d+QXZ',t['text'])),target_language='ar'))
            epub.build(p)
            with zipfile.ZipFile(p.output/'translated.epub') as z:
                opf=etree.fromstring(z.read('book.opf'));tree=etree.fromstring(z.read('one.xhtml'))
                self.assertEqual(opf.xpath('//*[local-name()="language"]/text()'),['ar'])
                self.assertEqual(tree.get('lang'),'ar');self.assertEqual(tree.get('dir'),'rtl')
            self.assertEqual(epub.audit(p)['issues'],[])

    def test_export_uses_language_scoped_epub_and_font(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.epub';source.write_bytes(b'placeholder')
            p=self.init(source,root/'job','ja');p.output.mkdir(parents=True)
            (p.output/'translated.epub').write_bytes(b'placeholder')
            with patch('subprocess.run') as run, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(['export-pdf',str(p.config_path)]),0)
            args=run.call_args.args[0]
            self.assertEqual(args[1],str(p.output/'translated.epub'))
            self.assertEqual(args[args.index('--pdf-serif-family')+1],'Hiragino Mincho ProN')

    def test_pdf_language_and_direction_without_chrome(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.pdf'
            with fitz.open() as doc:
                doc.new_page().insert_text((72,72),'Hello world');doc.save(source)
            p=self.init(source,root/'job','ar');m=pdf.prepare(p)
            for t in m['tasks']:
                write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation='مرحبا',target_language='ar'))
            def render(html,target,chrome):
                with fitz.open() as doc:
                    doc.new_page().insert_text((72,72),'Test rendered page');doc.save(target)
            with patch('booktranslate.formats.pdf.render_pdf',render):pdf.build(p)
            html=(p.output/'translated.html').read_text()
            self.assertIn('lang="ar" dir="rtl"',html)
            with fitz.open(p.output/'translated.pdf') as doc:
                self.assertIn('(ar)',doc.metadata['subject'])
                self.assertEqual(doc.xref_get_key(doc.pdf_catalog(),'Lang'),('string','ar'))
