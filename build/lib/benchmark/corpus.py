"""Corpus: build a stratified test set from the human-reviewed cache, and load it.

The corpus is the reusable evaluation input for future model iterations.
Source segments come from books/*/cache/*.json (source + human-reviewed
translation). Sampling is deterministic (seed) so results are reproducible.
"""
import json
import re
import random
from pathlib import Path

from . import config

TOKEN = re.compile(r'ZXQ\d{3,}QXZ')
CORPUS = Path(__file__).parent / 'corpus' / 'testset.jsonl'


def has_real_english(text):
    clean = TOKEN.sub('', text or '')
    return len(re.findall(r'[A-Za-z]{2,}', clean)) >= 3


def bucket(n):
    if n < 120:
        return 'short'
    if n < 300:
        return 'medium'
    return 'long'


def build(books_dir=None, seed=42, counts=None):
    """Sample source/reference pairs from books/*/cache/*.json."""
    books_dir = Path(books_dir) if books_dir else config.ROOT / 'books'
    counts = counts or dict(short=16, medium=16, long=8)
    random.seed(seed)
    records = []
    for book in sorted(books_dir.iterdir()):
        cache = book / 'cache'
        if not cache.is_dir():
            continue
        for f in sorted(cache.glob('*.json')):
            try:
                d = json.loads(f.read_text(encoding='utf-8'))
            except Exception:
                continue
            src, tgt = d.get('source', ''), d.get('translation', '')
            if not isinstance(src, str) or not isinstance(tgt, str):
                continue
            if not src.strip() or not tgt.strip() or not has_real_english(src):
                continue
            records.append(dict(book=book.name, source=src, reference=tgt))
    buckets = {'short': [], 'medium': [], 'long': []}
    for r in records:
        buckets[bucket(len(r['source']))].append(r)
    sample = []
    for name, items in buckets.items():
        sample.extend(random.sample(items, min(counts.get(name, 0), len(items))))
    random.shuffle(sample)
    for i, r in enumerate(sample, 1):
        r['id'] = i
    CORPUS.parent.mkdir(parents=True, exist_ok=True)
    with CORPUS.open('w', encoding='utf-8') as out:
        for r in sample:
            out.write(json.dumps(r, ensure_ascii=False) + '\n')
    return dict(candidates=len(records), sampled=len(sample),
                buckets={k: sum(1 for r in sample if bucket(len(r['source'])) == k) for k in buckets},
                path=str(CORPUS))


def load(path=None):
    path = Path(path) if path else CORPUS
    return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False, indent=2))
