"""Metrics: chrF / char-BLEU (vs reference) and reference-free term retention.

NOTE on reference bias: the corpus references are post-edited output of the
legacy model, so chrF/BLEU systematically favor the legacy model. The term-
retention metric is reference-free but penalizes legitimate acronym translation
(e.g. LLM -> 大语言模型). Both are reported for transparency; the blind judge
is the primary quality signal.
"""
import math
import re
from collections import Counter

ACRONYM = re.compile(r'\b[A-Z]{2,6}\b')
PROPER = ['LangChain', 'LlamaIndex', 'AutoGPT', 'Kappa', 'Cohen', 'Fleiss', 'RAG',
          'GPT', 'Bootstrap', 'Evals', 'Rowe', 'ChatGPT', 'ReAct', 'GPQA',
          'SQuAD', 'MMLU', 'TruthfulQA']


def _ngrams(text, n):
    text = text.replace(' ', '')
    return [text[i:i + n] for i in range(len(text) - n + 1)]


def chrF(ref, hyp, beta=2.0, max_n=6):
    if not ref or not hyp:
        return 0.0
    p, r = [], []
    for n in range(1, max_n + 1):
        rc, hc = Counter(_ngrams(ref, n)), Counter(_ngrams(hyp, n))
        common = sum((rc & hc).values())
        p.append(common / sum(hc.values()) if hc else 0)
        r.append(common / sum(rc.values()) if rc else 0)
    p, r = sum(p) / max_n, sum(r) / max_n
    return (1 + beta ** 2) * p * r / (beta ** 2 * p + r) if p + r else 0.0


def bleu(ref, hyp, max_n=4):
    if not ref or not hyp:
        return 0.0
    ps = []
    for n in range(1, max_n + 1):
        rc, hc = Counter(_ngrams(ref, n)), Counter(_ngrams(hyp, n))
        ps.append(sum((rc & hc).values()) / sum(hc.values()) if hc else 0)
    if any(x == 0 for x in ps):
        return 0.0
    bp = min(1.0, math.exp(1 - len(ref.replace(' ', '')) / max(1, len(hyp.replace(' ', '')))))
    return bp * math.exp(sum(math.log(x) for x in ps) / max_n)


def term_retention(src, hyp):
    terms = set(ACRONYM.findall(src)) | set(t for t in PROPER if t in src)
    return sum(1 for t in terms if t in hyp), len(terms)


def score(results, model_names):
    """Return per-model aggregate stats over a results list (list of rows)."""
    stats = {m: dict(chrf=[], bleu=[], ratio=[], ret=[], tot=[], lat=[]) for m in model_names}
    for row in results:
        ref = row['reference']
        for m in model_names:
            e = row.get(m, {})
            if 'translation' not in e:
                continue
            hyp = e['translation']
            stats[m]['chrf'].append(chrF(ref, hyp))
            stats[m]['bleu'].append(bleu(ref, hyp))
            stats[m]['ratio'].append(len(hyp.replace(' ', '')) / max(1, len(ref.replace(' ', ''))))
            ret, tot = term_retention(row['source'], hyp)
            stats[m]['ret'].append(ret)
            stats[m]['tot'].append(tot)
            if 'latency_ms' in e:
                stats[m]['lat'].append(e['latency_ms'])
    return stats


def mean(x):
    return sum(x) / len(x) if x else 0.0
