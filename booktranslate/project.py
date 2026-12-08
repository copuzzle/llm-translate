"""Configuration, verified cache, and model execution shared by both formats."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import os
import re
import time
import urllib.request

from .languages import language_tag

TOKEN = re.compile(r'ZXQ\d{3,}QXZ')


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


class Project:
    def __init__(self, path):
        self.config_path = Path(path).resolve()
        self.root = self.config_path.parent
        self.config = read_json(self.config_path)
        if not isinstance(self.config, dict):
            raise ValueError(f'Missing project config: {path}')
        self.format = self.config['format']
        if self.format not in {'pdf', 'epub', 'markdown'}:
            raise ValueError('format must be pdf, epub or markdown')
        self.target_language = language_tag(self.config.get('target_language', 'zh-CN'))
        self.source = self.resolve(self.config['source'])
        self.work = self.resolve(self.config.get('work', 'work'))
        self.cache = self.resolve(self.config.get('cache', 'cache'))
        self.output = self.resolve(self.config.get('output', 'output'))
        if self.target_language != 'zh-CN':
            self.work /= self.target_language
            self.cache /= self.target_language
            self.output /= self.target_language
        self.title = self.config.get('title') or self.source.stem
        self.terms = self.mapping('terms')
        self.overrides = self.mapping('overrides')
        self.reviewed = self.mapping('reviewed')

    def resolve(self, value):
        path = Path(value).expanduser()
        return path if path.is_absolute() else self.root / path

    def mapping(self, name):
        value = self.config.get(name, {})
        if isinstance(value, dict):
            return value
        path = self.resolve(value)
        if path.suffix == '.tsv':
            return dict(line.split('\t', 1) for line in path.read_text().splitlines() if '\t' in line)
        if not path.exists():
            raise ValueError(f'Missing {name} file: {path}')
        return read_json(path)

    def extraction_signature(self):
        settings = {k:self.config.get(k) for k in ('format','source','pdf','epub')}
        sidecar = self.config.get('pdf', {}).get('text_source')
        if sidecar: settings['text_source_sha256'] = digest(self.resolve(sidecar))
        return key(json.dumps(settings, sort_keys=True))

    def manifest(self):
        result = read_json(self.work / 'manifest.json')
        if not result:
            raise ValueError('Run prepare first')
        if result.get('target_language', 'zh-CN') != self.target_language:
            raise ValueError('Target language changed; run prepare again')
        if result['source_sha256'] != digest(self.source):
            raise ValueError('Source changed; run prepare in a new work/cache directory')
        if result.get('extraction_signature') != self.extraction_signature():
            raise ValueError('Extraction settings changed; run prepare again')
        return result

    def cached(self, task):
        text = task['text']
        result = self.reviewed.get(task['key'], self.overrides.get(text))
        if result is None:
            data = read_json(self.cache / (task['key'] + '.json'))
            if data is None:
                return None
            if language_tag(data.get('target_language', 'zh-CN')) != self.target_language:
                raise ValueError(f"Cache target language mismatch: {task['key']}")
            if data.get('source') != text:
                raise ValueError(f"Cache source mismatch: {task['key']}")
            result = data.get('translation')
        validate(text, result)
        return result

    def save_manifest(self, tasks, **extra):
        result = dict(schema=1, format=self.format, target_language=self.target_language, source=str(self.source),
                      source_sha256=digest(self.source), extraction_signature=self.extraction_signature(), tasks=tasks, **extra)
        write_json(self.work / 'manifest.json', result)
        return result


def task(text, **locator):
    return dict(key=key(text), text=text, **locator)


def validate(source, translated):
    if not isinstance(translated, str) or (source.strip() and not translated.strip()):
        raise ValueError('Empty or invalid translation')
    if Counter(TOKEN.findall(source)) != Counter(TOKEN.findall(translated)):
        raise ValueError('Protected placeholder mismatch')


def status(project):
    manifest = project.manifest()
    tasks = {t['key']: t for t in manifest['tasks']}
    missing, invalid = [], []
    for t in tasks.values():
        try:
            if project.cached(t) is None:
                missing.append(t['key'])
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            invalid.append(dict(key=t['key'], error=str(exc)))
    return dict(format=project.format, target_language=project.target_language, tasks=len(manifest['tasks']), unique_tasks=len(tasks),
                ready=len(tasks)-len(missing)-len(invalid), missing=len(missing),
                invalid=invalid, needs_ocr=manifest.get('needs_ocr', []),
                complete=not missing and not invalid and not manifest.get('needs_ocr'))


