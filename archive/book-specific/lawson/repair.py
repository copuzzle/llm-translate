from translate import pages,work
from concurrent.futures import ThreadPoolExecutor
import urllib.request,json,re,os
def run(text):
    prompt = '<｜hy_User｜>Translate the following segment into Chinese, without additional explanation.\n\n'+text+'<｜hy_Assistant｜>'
    body=dict(prompt=prompt,n_predict=1800,temperature=0.25,top_k=20,top_p=0.75,repeat_penalty=1.05)
    req=urllib.request.Request(os.environ.get('TRANSLATE_URL', 'http://127.0.0.1:18265/completion'),json.dumps(body).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as resp:
        result=json.load(resp)
    assert result['content'].strip() and not result.get('stopped_limit')
    return result['content'].strip()
with ThreadPoolExecutor(max_workers=8) as executor:
    source=pages[320].splitlines()
    chunks=['\n'.join(source[i:i+20]).strip() for i in range(0,len(source),20)]
    rendered=list(executor.map(run,[c for c in chunks if c]))
    (work/'320.txt').write_text('\n\n'.join(rendered))
    print('Completed index page',sum(map(len,rendered)),flush=True)
p=work/'141.txt'
current=p.read_text()
if not current.startswith('呈现'):
    p.write_text('呈现出某些此前被视为人类所独有的特征，例如「目的」和「洞察」。这有可能揭开思维过程研究的一部分神秘面纱，因为它表明，一连串极其基本的信息转换，或许就能解释复杂问题是怎样被成功解决的。当然，人类思维是否真的以这类简单过程为基础，仍很值得怀疑。遗憾的是，这类计算机程序作为模型，其用处也有限，因为它们很快就会变得与所模拟的过程一样复杂。\n\n'+current)
