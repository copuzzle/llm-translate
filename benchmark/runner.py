"""Runner: translate the corpus with one or more models, record output + latency."""
import json
import time
import urllib.request
from pathlib import Path

from . import config


def request(model, text, overrides=None):
    body = config.build_body(model, text, overrides)
    req = urllib.request.Request(config.url(model), json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.load(resp)
    if config.model(model)['kind'] == 'completion':
        return data['content'].strip()
    return data['choices'][0]['message']['content'].strip()


def run(models, corpus, out_path, overrides=None):
    """Translate every corpus record with every model. Returns per-model stats."""
    overrides = overrides or {}
    results = []
    for i, rec in enumerate(corpus, 1):
        row = dict(id=rec['id'], source=rec['source'], reference=rec['reference'], book=rec['book'])
        for name in models:
            t0 = time.time()
            try:
                row[name] = dict(translation=request(name, rec['source'], overrides.get(name)),
                                 latency_ms=round((time.time() - t0) * 1000, 1))
            except Exception as exc:
                row[name] = dict(error=f'{type(exc).__name__}: {exc}')
        results.append(row)
        print(f"[{i}/{len(corpus)}] id={rec['id']} " +
              ' '.join(f"{name}={row[name].get('latency_ms', 'ERR')}ms" for name in models), flush=True)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    json.dump(results, out_path.open('w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return results
