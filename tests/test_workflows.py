"""Integration tests through the public project/CLI seam, using arbitrary sample books."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import unittest
import zipfile
import pymupdf as fitz
from booktranslate.__main__ import main
from booktranslate.core import Project,write_json,status
from booktranslate.formats import epub,pdf


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def run_cli(self,*args):
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            return main(list(map(str,args)))
    def project(self,source):
        root=self.root/'job'
        self.assertEqual(self.run_cli('init',source,'--project',root,'--title','通用格式测试'),0)
        return Project(root/'project.json')
    def fill(self,p):
        for t in p.manifest()['tasks']:
            # Preserve placeholders exactly; no real model calls for document-structure checks.
            import re
            value='中文翻译示例 42 '+''.join(re.findall(r'ZXQ\d{3,}QXZ',t['text']))
            write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation=value))
    def sample_epub(self):
        source=self.root/'unrelated.epub'
        files={
         'META-INF/container.xml':'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/pkg/book.opf"/></rootfiles></container>',
         'OPS/pkg/book.opf':'<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Arbitrary Book</dc:title><dc:language>en</dc:language></metadata><manifest><item id="chapter" href="../text/one.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="../nav.xhtml" properties="nav" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>',
         'OPS/text/one.xhtml':'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Test</title></head><body><h1 id="start">An arbitrary chapter</h1><p>Read <a href="#start">Chapter one</a>, use <code>print(42)</code> and <math xmlns="http://www.w3.org/1998/Math/MathML"><mi>x</mi></math>.</p><div>Parent lead text<ul><li><p>Nested list text</p></li></ul>Parent trailing text</div><pre>value = "Keep English code"</pre>After code text<p id="foot">A footnote</p></body></html>',
         'OPS/nav.xhtml':'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Navigation</title></head><body><nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><ol><li><a href="text/one.xhtml#start">An arbitrary chapter</a></li></ol></nav></body></html>'}
        with zipfile.ZipFile(source,'w') as z:
            z.writestr('mimetype','application/epub+zip')
            for n,s in files.items():z.writestr(n,s)
        return source
    def test_epub_nested_package_nav_mixed_content_and_protected_markup(self):
        p=self.project(self.sample_epub());m=epub.prepare(p)
        texts={t['text'] for t in m['tasks']}
        self.assertIn('Parent lead text',texts);self.assertIn('Parent trailing text',texts);self.assertIn('After code text',texts)
        with self.assertRaises(ValueError):epub.build(p)
        self.fill(p);self.assertTrue(status(p)['complete'])
        epub.build(p);report=epub.audit(p)
        self.assertEqual(report['issues'],[])
        with zipfile.ZipFile(p.output/'translated.epub') as z:
            self.assertEqual(z.infolist()[0].filename,'mimetype')
            self.assertEqual(z.infolist()[0].compress_type,zipfile.ZIP_STORED)
            text=z.read('OPS/text/one.xhtml').decode()
            self.assertIn('Keep English code',text);self.assertNotIn('Parent lead text',text)
            self.assertNotIn('An arbitrary chapter',z.read('OPS/nav.xhtml').decode())
        # A broken output link is detected, including in EPUB3 nav.
        path=p.output/'translated.epub'
        with zipfile.ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
        files['OPS/nav.xhtml']=files['OPS/nav.xhtml'].replace(b'#start',b'#missing')
        with zipfile.ZipFile(path,'w') as z:
            for n,data in files.items():z.writestr(n,data)
        self.assertTrue(epub.audit(p)['issues'])
    def test_invalid_cache_placeholder_and_source_mutation(self):
        p=self.project(self.sample_epub());epub.prepare(p)
        t=next(t for t in p.manifest()['tasks'] if 'ZXQ' in t['text'])
        write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation='丢失保护内容'))
        self.assertTrue(status(p)['invalid'])
        with self.assertRaises(ValueError):epub.build(p,True)
        with p.source.open('ab') as stream:stream.write(b'changed')
        with self.assertRaisesRegex(ValueError,'Source changed'):status(p)
    def test_pdf_scanned_pages_are_not_silently_complete(self):
        source=self.root/'scan.pdf'
        with fitz.open() as doc:doc.new_page();doc.save(source)
        p=self.project(source);pdf.prepare(p)
        self.assertFalse(status(p)['complete'])
        self.assertEqual(status(p)['needs_ocr'],[1])
        with self.assertRaisesRegex(ValueError,'OCR'):pdf.build(p)
    def test_http_translation_resume_and_failure_exit(self):
        p=self.project(self.sample_epub());epub.prepare(p);requests=[]
        class Handler(BaseHTTPRequestHandler):
            fail=False
            def do_POST(self):
                data=json.loads(self.rfile.read(int(self.headers['Content-Length'])));requests.append(data)
                import re
                tokens=re.findall(r'ZXQ\d{3,}QXZ',data['messages'][0]['content'].split('\n\n',1)[1])
                payload=json.dumps({'choices':[{'message':{'content':'已翻译的中文章节 '+''.join(tokens)},'finish_reason':'length' if Handler.fail else 'stop'}]}).encode()
                self.send_response(200);self.end_headers();self.wfile.write(payload)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            config=p.config;config['model']['kind']='chat';config['model']['url']=f'http://127.0.0.1:{server.server_port}/v1/chat/completions'
            config['model']['retries']=1
            write_json(p.config_path,config)
            self.assertEqual(self.run_cli('translate',p.config_path,'--limit','1'),0)
            ready=status(Project(p.config_path))['ready']
            self.assertEqual(ready,1)
            self.assertEqual(self.run_cli('translate',p.config_path,'--limit','1'),0)
            self.assertEqual(status(Project(p.config_path))['ready'],2)
            Handler.fail=True
            self.assertEqual(self.run_cli('translate',p.config_path,'--limit','1'),2)
            self.assertEqual(status(Project(p.config_path))['ready'],2)
            self.assertTrue(json.loads((p.work/'translation-errors.json').read_text()))
        finally:server.shutdown();server.server_close();thread.join()
        # Cache sources must match exactly; status never silently skips corrupted JSON.
        t=p.manifest()['tasks'][0]
        write_json(p.cache/(t['key']+'.json'),dict(source='different',translation='中文'))
        self.assertEqual(self.run_cli('status',p.config_path),2)
    def test_import_cache_matches_sources_and_keeps_current_translation(self):
        p=self.project(self.sample_epub());epub.prepare(p)
        legacy=self.root/'old-cache';legacy.mkdir()
        t=p.manifest()['tasks'][0]
        write_json(legacy/'arbitrary-filename.json',dict(source=t['text'],translation='人工历史译文'))
        self.assertEqual(self.run_cli('import-cache',p.config_path,'--from',legacy),0)
        self.assertEqual(p.cached(t),'人工历史译文')
        write_json(legacy/'arbitrary-filename.json',dict(source=t['text'],translation='不可覆盖当前缓存'))
        self.assertEqual(self.run_cli('import-cache',p.config_path,'--from',legacy),0)
        self.assertEqual(p.cached(t),'人工历史译文')

    def test_pdf_config_changes_require_prepare(self):
        source=self.root/'plain.pdf'
        with fitz.open() as doc:
            page=doc.new_page();page.insert_text((72,72),'A generic document 42');doc.save(source)
        p=self.project(source);pdf.prepare(p);self.fill(p)
        config=p.config;config['pdf']['skip_pages']=[1];write_json(p.config_path,config)
        with self.assertRaisesRegex(ValueError,'settings changed'):status(Project(p.config_path))


if __name__=='__main__':unittest.main()
