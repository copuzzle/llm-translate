import os
import concurrent.futures, json, re, time, urllib.request
from pathlib import Path
import pymupdf as fitz

ROOT = Path(__file__).resolve().parent
work = ROOT/'work'
work.mkdir(exist_ok=True)
source = Path(os.environ.get('LAWSON_SOURCE', ROOT/'input/source.pdf'))
model = 'demonbyron/HY-MT1.5-1.8B'
doc = fitz.open(source)
parts = {10:'第一部分　什么是设计', 59:'第二部分　问题与方案', 134:'第三部分　设计思维'}
chapters = dict(zip([11,25,39,60,70,90,119,135,151,165,187,206,226,239,271,293,311,318],
                    ['导论','设计师角色的变化','设计过程的路线图','设计问题的组成','测量、标准与判断','设计问题的模型','问题、方案与设计过程','思维的类型与风格','创造性思维','指导原则','设计策略','设计战术','设计陷阱','和他人一起设计','设计作为对话与感知','走向一个设计模型','参考文献','索引']))
pages = {}
illustrations = []
for number, page in enumerate(doc,1):
    blocks = []
    width = page.rect.width
    for x0,y0,x1,y1,raw,_,kind in page.get_text('blocks'):
        if kind != 0 or (number>9 and (x1<width*.11 or x0>width*.89)):
            continue
        raw = raw.replace('\u00ad','').strip()
        if number>4 and (re.fullmatch(r'\d+|[ivxlc]+',raw) or raw == 'HOW DESIGNERS THINK'):
            continue
        if number>=10 and raw == raw.upper() and x1-x0<16:
            continue
        lines = raw.splitlines()
        if number>=10 and number<312 and not re.match(r'(Figure|Table)\b',raw):
            raw = re.sub(r'(?<=[A-Za-z])-\n(?=[a-z])', '', raw)
            raw = re.sub(r'\n(?=[a-z,])',' ',raw)
            if len(lines)>2:
                raw = raw.replace('\n',' ')
        blocks.append(raw)
    pages[number] = '\n\n'.join(blocks)
    if page.get_image_info() or (number>=10 and len(page.get_drawings())>6):
        illustrations.append(number)
(work/'pages.json').write_text(json.dumps(pages,ensure_ascii=False))
(work/'illustrations.json').write_text(json.dumps(illustrations))
def translate(item):
    number, content = item
    target = work/f'{number:03}.txt'
    if target.exists():
        return
    if not content.strip():
        target.touch()
        return
    for attempt in range(3):
        try:
            prompt = '<｜hy_User｜>Translate the following segment into Chinese, without additional explanation.\n\n'+content+'<｜hy_Assistant｜>'
            body = dict(prompt=prompt, n_predict=2100, temperature=0.35, top_k=20,
                        top_p=0.75, repeat_penalty=1.05, cache_prompt=True)
            req = urllib.request.Request(os.environ.get('TRANSLATE_URL', 'http://127.0.0.1:18265/completion'),json.dumps(body).encode(),{'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=600) as response:
                result = json.load(response)
            translated = result['content'].strip()
            if (not translated or result.get('stopped_limit') or
                    len(content)>250 and len(re.findall(r'[\u3400-\u9fff]', translated)) < len(content)*0.07):
                raise ValueError(f'incomplete translation ({len(content)} → {len(translated)})')
            temporary = target.with_suffix('.tmp')
            temporary.write_text(translated)
            temporary.replace(target)
            print(f'Page {number}: {len(content)} → {len(translated)} ({result.get("timings", {}).get("predicted_per_second", 0):.1f} t/s)',flush=True)
            return
        except Exception as exc:
            print(f'Page {number}, attempt {attempt+1}: {exc}',flush=True)
            time.sleep(2)
    raise RuntimeError(f"Page {number}: all translation attempts failed")
if __name__ == '__main__':
    import sys
    if '--prepare' not in sys.argv:
        with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get("TRANSLATE_WORKERS", "10"))) as executor:
            list(executor.map(translate,pages.items()))

