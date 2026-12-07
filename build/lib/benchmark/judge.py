"""Blind pairwise judge with a neutral LLM, position-bias corrected.

Two passes with swapped A/B order per segment. A model wins a segment only if
the judge picks it in BOTH passes (i.e. independent of presentation order).
"""
import json
import re
import urllib.request

from . import config

PROMPT = """你是一位专业的翻译质量评估员。请比较下面两个中文翻译，判断哪个更好。

评判标准：
1. 忠实度：是否准确、完整地传达英文原文的意思，无错译、漏译、增译，术语处理恰当。
2. 流畅度：中文是否自然通顺，符合中文表达习惯，无翻译腔。

英文原文：
{source}

翻译 A：
{a}

翻译 B：
{b}

请只输出一行 JSON，格式：{{"winner":"A"或"B"或"tie","reason":"一句话理由"}}"""


def _ask(judge, source, a, b):
    m = config.model(judge)
    content = PROMPT.format(source=source, a=a, b=b)
    # Thinking control is per-model in the registry: old Qwen3 uses the /no_think
    # soft switch, Qwen3.5+ takes enable_thinking through the chat template.
    if m.get('no_think'):
        content += '/no_think'
    body = dict(model=judge, messages=[dict(role='user', content=content)],
                temperature=0.0, max_tokens=512)
    if m.get('chat_template_kwargs'):
        body['chat_template_kwargs'] = m['chat_template_kwargs']
    req = urllib.request.Request(config.url(judge), json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.load(resp)['choices'][0]['message']['content']


def _parse(content):
    m = re.search(r'"winner"\s*:\s*"([^"]+)"', content)
    if m:
        return m.group(1)
    m = re.search(r'\b(A|B|tie)\b', content)
    return m.group(1) if m else None


def judge_pair(results, a_name, b_name, judge='qwen3.5-9b-judge', out_path=None, seed=7):
    """Two-pass blind judging. Returns tally + verdict list."""
    import random
    random.seed(seed)
    verdicts = []
    for row in results:
        a = row[a_name].get('translation', '')
        b = row[b_name].get('translation', '')
        if not a or not b:
            continue
        picks = []
        for swap in (False, True):
            # swap=True -> show b as A
            sa, sb = (b, a) if swap else (a, b)
            shown_a_is = b_name if swap else a_name
            try:
                raw = _ask(judge, row['source'], sa, sb)
            except Exception as e:
                raw = f'ERROR {e}'
            w = _parse(raw)
            model_winner = None
            if w == 'A':
                model_winner = shown_a_is
            elif w == 'B':
                model_winner = b_name if shown_a_is == a_name else a_name
            elif w == 'tie':
                model_winner = 'tie'
            picks.append(model_winner)
        # consistent only if both passes agree on the same model
        if picks[0] == picks[1] and picks[0] in (a_name, b_name):
            winner = picks[0]
        elif picks[0] == picks[1] == 'tie':
            winner = 'tie'
        else:
            winner = 'inconclusive'
        verdicts.append(dict(id=row['id'], winner=winner, pass1=picks[0], pass2=picks[1]))
        print(f"id={row['id']} winner={winner} ({picks[0]} / {picks[1]})", flush=True)

    tally = {a_name: 0, b_name: 0, 'tie': 0, 'inconclusive': 0}
    for v in verdicts:
        tally[v['winner']] += 1
    if out_path:
        from pathlib import Path
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        json.dump(verdicts, out_path.open('w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return tally, verdicts
