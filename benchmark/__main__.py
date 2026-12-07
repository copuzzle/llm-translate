"""Benchmark CLI: reusable translation-model evaluation harness.

Commands:
  python -m benchmark corpus            rebuild the corpus from books cache
  python -m benchmark run A B --out DIR translate corpus with models A, B
  python -m benchmark judge A B         blind pairwise judge (position-corrected)
  python -m benchmark report DIR        aggregate metrics + judge tally
  python -m benchmark mem A B ...       record memory for running servers
"""
import argparse
import json
import sys
from pathlib import Path

from . import config, corpus, metrics, runner, judge, report, mem


def cmd_corpus(args):
    print(json.dumps(corpus.build(), ensure_ascii=False, indent=2))


def cmd_run(args):
    corpus_data = corpus.load()
    results = runner.run(args.models, corpus_data, args.out,
                         overrides={k: v for k, v in (args.override or [])})
    summary = report.summarize(results, args.models)
    (Path(args.out).parent / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    report.print_summary(summary)


def cmd_judge(args):
    results = json.loads(Path(args.results).read_text(encoding='utf-8'))
    tally, _ = judge.judge_pair(results, args.a, args.b, args.judge,
                                out_path=Path(args.results).parent / 'judge_verdicts.json')
    print('judge tally:', tally)


def cmd_report(args):
    results = json.loads(Path(args.results).read_text(encoding='utf-8'))
    names = [k for k in results[0] if k not in ('id', 'source', 'reference', 'book')]
    names = [n for n in names if 'translation' in results[0].get(n, {})]
    judge_file = Path(args.results).parent / 'judge_verdicts.json'
    tally = None
    if judge_file.exists():
        import collections
        t = collections.Counter(v['winner'] for v in json.loads(judge_file.read_text(encoding='utf-8')))
        tally = dict(t)
    summary = report.summarize(results, names, judge_tally=tally)
    report.print_summary(summary)


def cmd_mem(args):
    recs = [mem.measure(config.model(n)['port'], str(config.resolve_gguf(config.model(n)['gguf'])),
                        config.model(n)['label']) for n in args.models]
    for r in recs:
        print(json.dumps(r, ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(json.dumps(recs, ensure_ascii=False, indent=2), encoding='utf-8')


def main(argv=None):
    p = argparse.ArgumentParser(prog='benchmark', description='Translation model evaluation harness')
    sub = p.add_subparsers(dest='cmd', required=True)

    pc = sub.add_parser('corpus', help='rebuild corpus')
    pc.set_defaults(func=cmd_corpus)

    pr = sub.add_parser('run', help='translate corpus with models')
    pr.add_argument('models', nargs='+')
    pr.add_argument('--out', required=True)
    pr.add_argument('--override', nargs=2, action='append', metavar=('MODEL', 'JSON'),
                    help='param override, e.g. hy-mt3-7b \'{"temperature":0.15}\'')
    pr.set_defaults(func=cmd_run)

    pj = sub.add_parser('judge', help='blind pairwise judge')
    pj.add_argument('a')
    pj.add_argument('b')
    pj.add_argument('--judge', default='qwen3.5-9b-judge')
    pj.add_argument('--results', required=True)
    pj.set_defaults(func=cmd_judge)

    pp = sub.add_parser('report', help='aggregate report')
    pp.add_argument('results')
    pp.set_defaults(func=cmd_report)

    pm = sub.add_parser('mem', help='record memory of running servers')
    pm.add_argument('models', nargs='+')
    pm.add_argument('--out')
    pm.set_defaults(func=cmd_mem)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == '__main__':
    main()
