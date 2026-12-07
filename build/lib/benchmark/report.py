"""Report: aggregate metrics + judge tally into a single summary JSON/text."""
import json

from . import metrics


def summarize(results, model_names, judge_tally=None):
    stats = metrics.score(results, model_names)
    out = {}
    for m in model_names:
        s = stats[m]
        out[m] = dict(
            n=len(s['chrf']),
            chrF=round(metrics.mean(s['chrf']), 4),
            charBLEU=round(metrics.mean(s['bleu']), 4),
            len_ratio=round(metrics.mean(s['ratio']), 3),
            term_retention=round(sum(s['ret']) / max(1, sum(s['tot'])), 4),
            latency_median_ms=round(sorted(s['lat'])[len(s['lat']) // 2], 1) if s['lat'] else None,
            latency_mean_ms=round(metrics.mean(s['lat']), 1) if s['lat'] else None,
        )
    if judge_tally:
        out['judge'] = judge_tally
    return out


def print_summary(summary):
    model_names = [k for k in summary if k != 'judge']
    print('=' * 92)
    print(f'{"model":<16} {"n":>3} {"chrF*":>8} {"BLEU*":>8} {"lenRatio":>9} {"termRet*":>9} {"latMed":>8} {"latMean":>8}')
    print('-' * 92)
    for m in model_names:
        d = summary[m]
        latm = f"{d['latency_median_ms']:>7.0f}ms" if d['latency_median_ms'] else '      N/A'
        lata = f"{d['latency_mean_ms']:>7.0f}ms" if d['latency_mean_ms'] else '      N/A'
        print(f'{m:<16} {d["n"]:>3} {d["chrF"]:>8.4f} {d["charBLEU"]:>8.4f} {d["len_ratio"]:>9.3f} '
              f'{d["term_retention"]:>9.1%} {latm} {lata}')
    print('-' * 92)
    print('* chrF/BLEU biased (reference = legacy model post-edit); termRet penalizes acronym translation.')
    if 'judge' in summary:
        print('blind-judge tally:', summary['judge'])
    print('=' * 92)
