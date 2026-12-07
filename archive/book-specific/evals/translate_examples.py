from translate_book import *
import ast,tokenize,io
records=[];tasks={}
for name,t in documents():
 for i,e in enumerate(t.xpath('//*[local-name()="pre"]')):
  s=''.join(e.itertext());texts=[]
  try:
   a=ast.parse(s)
   for n in ast.walk(a):
    if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(re.findall('[A-Za-z]{2,}',n.value))>=4:texts.append(n.value.strip())
   try:
    for tk in tokenize.generate_tokens(io.StringIO(s).readline):
     if tk.type==tokenize.COMMENT and len(re.findall('[A-Za-z]{2,}',tk.string))>=2:texts.append(tk.string.lstrip('# ').strip())
   except tokenize.TokenError:pass
   kind='代码中的自然语言中文对照（供阅读，原始代码保持不变）'
  except SyntaxError:
   texts=[s];kind='示例文本中文对照（供阅读，保留原始英文示例）'
  texts=list(dict.fromkeys(texts));keys=[]
  for text in texts:
   key=hashlib.sha256(text.encode()).hexdigest()[:24];keys.append(key)
   tasks[key]=dict(key=key,text=text,name='example-text',index=len(tasks))
  if keys:records.append(dict(name=name,index=i,kind=kind,keys=keys))
(ROOT/'example-manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
print('EXAMPLE TEXTS',len(tasks),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(translate,tasks.values()))
