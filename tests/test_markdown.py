import tempfile
import unittest
from pathlib import Path
from booktranslate.__main__ import main
from booktranslate.project import Project, write_json
from booktranslate.formats import markdown


class MarkdownTests(unittest.TestCase):
    def test_protection_build_preview_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/'source.md'
            source.write_text('---\ntitle: Keep\n---\n# Hello world\n\n- Read `code()` at [site](https://example.com).\n```python\nprint("Keep")\n```\n', encoding='utf-8')
            self.assertEqual(main(['init',str(source),'--project',str(root/'job')]),0)
            p = Project(root/'job/project.json')
            m = markdown.prepare(p)
            self.assertEqual(len(m['tasks']),2)
            with self.assertRaises(ValueError): markdown.build(p)
            markdown.build(p,True)
            for t in m['tasks']:
                write_json(p.cache/(t['key']+'.json'),dict(source=t['text'],translation=t['text'].replace('Hello world','你好世界').replace('Read','阅读')))
            markdown.build(p)
            output = (p.output/'translated.md').read_text()
            self.assertIn('# 你好世界',output)
            self.assertIn('`code()` at [site](https://example.com)',output)
            self.assertIn('print("Keep")',output)
            self.assertEqual(markdown.audit(p)['issues'],[])
            (p.output/'translated.md').write_text('broken')
            self.assertTrue(markdown.audit(p)['issues'])
