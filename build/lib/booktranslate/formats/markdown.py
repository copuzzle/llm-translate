"""Conservative line-based Markdown translation with protected code and URLs."""
import re
from ..project import task, write_json
from ..languages import has_letters

PROTECTED = re.compile(r'(`+)[^`\n]*?\1|!?\[[^\]\n]*\]\([^\n]*?\)|<[^>\n]+>|https?://[^\s<>]+')


def prepare(project):
    text = project.source.read_bytes().decode('utf-8')
    records, tasks = [], []
    fence = None
    front = False
    for number, line in enumerate(text.splitlines(keepends=True)):
        stripped = line.strip()
        if number == 0 and stripped == '---':
            front = True
            records.append(dict(raw=line)); continue
        if front:
            records.append(dict(raw=line))
            if stripped in {'---', '...'}: front = False
            continue
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence:
            records.append(dict(raw=line))
            if re.fullmatch(r' {0,3}'+re.escape(fence[0])+r'{'+str(len(fence))+r',}\s*', line): fence = None
            continue
        if marker:
            fence = marker[1]; records.append(dict(raw=line)); continue
        if (not stripped or line.startswith(('    ', '\t')) or
                re.match(r'^ {0,3}\[[^]]+\]:', line) or
                re.fullmatch(r'[\s|:*-]+', line)):
            records.append(dict(raw=line)); continue
        match = re.match(r'^(\s*(?:(?:>\s*)+)?(?:(?:#{1,6}|[-+*]|\d+[.)])\s+)?(?:\[[ xX]\]\s+)?)(.*?)(\r?\n)?$', line)
        prefix, body, ending = match[1], match[2], match[3] or ''
        protected = {}
        def protect(m):
            token = f'ZXQ{len(protected):03}QXZ'
            protected[token] = m[0]
            return token
        if re.search(r'ZXQ\d{3,}QXZ', body):
            raise ValueError('Source contains reserved ZXQ placeholders')
        masked = PROTECTED.sub(protect, body)
        if not has_letters(re.sub(r'ZXQ\d{3,}QXZ', '', masked)):
            records.append(dict(raw=line)); continue
        t = task(masked, line=number+1)
        tasks.append(t)
        records.append(dict(key=t['key'], prefix=prefix, ending=ending, protected=protected))
    return project.save_manifest(tasks, records=records)


def assemble(project, preview):
    manifest = project.manifest()
    tasks = {t['key']: t for t in manifest['tasks']}
    output, missing = [], []
    for record in manifest['records']:
        if 'raw' in record:
            output.append(record['raw']); continue
        t = tasks[record['key']]
        translated = project.cached(t)
        if translated is None:
            missing.append(t['key']); translated = t['text']
        if '\n' in translated or '\r' in translated:
            raise ValueError('Markdown line translation must not introduce newlines')
        for token, value in record['protected'].items():
            translated = translated.replace(token, value)
        output.append(record['prefix']+translated+record['ending'])
    if missing and not preview:
        raise ValueError(f'{len(missing)} untranslated Markdown lines')
    return ''.join(output), missing


def build(project, preview=False):
    text, missing = assemble(project, preview)
    project.output.mkdir(parents=True, exist_ok=True)
    target = project.output/('preview.md' if preview else 'translated.md')
    target.write_bytes(text.encode('utf-8'))
    return dict(output=str(target), preview=preview, missing=missing)


def audit(project, preview=False):
    expected, missing = assemble(project, preview)
    target = project.output/('preview.md' if preview else 'translated.md')
    issues = [] if target.read_bytes() == expected.encode('utf-8') else ['Output differs from protected assembly']
    result = dict(output=str(target), issues=issues, missing=missing,
                  note='Conservative Markdown subset; semantic and rendered review required')
    write_json(project.work/('preview-audit.json' if preview else 'audit.json'), result)
    return result
