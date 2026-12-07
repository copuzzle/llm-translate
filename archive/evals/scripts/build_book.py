from translate_book import *
from html import escape
from urllib.parse import unquote
OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
TITLE='AI 工程师的评估实践：系统衡量与改进 AI 应用·简体中文译稿'
X='http://www.w3.org/1999/xhtml'
REVIEWED=json.loads((ROOT/'reviewed-overrides.json').read_text())
OVERRIDES=dict(line.split('\t',1) for line in (ROOT/'heading-overrides.tsv').read_text().splitlines() if '\t' in line)
def cached(s):
 key=hashlib.sha256(s.encode()).hexdigest()[:24]
 if key in REVIEWED:return REVIEWED[key]
 if s in OVERRIDES:return OVERRIDES[s]
 p=CACHE/(hashlib.sha256(s.encode()).hexdigest()[:24]+'.json')
 return json.loads(p.read_text())['translation'] if p.exists() else None

def label(s):
 s=' '.join(s.split())
 if s in OVERRIDES:return OVERRIDES[s]
 r=ref_zh(s)
 return r if r!=s else cached(s) or s

def normalize(s):
 # Apply limited contextual terminology normalization; never touch protected code.
 s=s.replace('海湾','鸿沟')
 for a,b in [('痕迹','执行轨迹'),('注释者','标注者'),('注释项目','标注项目'),('二进制标签','二元标签'),('二进制式','二元'),('人类标签','人工标签'),('LLM 法官','大模型评委'),('LLM法官','大模型评委')]:s=s.replace(a,b)
 for a,b in [('LLM代理','LLM智能体'),('LLM 代理','LLM 智能体'),('大语言模型代理','大语言模型智能体'),('大型语言模型代理','大型语言模型智能体'),('LLM-as-judge','大模型评委（LLM-as-judge）')]:s=s.replace(a,b)
 return s

bs=list(blocks());trees={};missing=[];changed=0
for b in bs:
 trees[b['name']]=b['el'].getroottree().getroot()
 s=cached(b['text'])
 if s is None:missing.append((b['name'],b['index']));continue
 s=escape(normalize(s))
 for i,raw in enumerate(b['protected']):
  e=E.fromstring(raw.encode())
  if tag(e)=='a' and e.get('data-type')!='noteref' and not len(e):
   e.text=label(e.text or '')
  s=s.replace(f'ZXQ{i:03}QXZ',E.tostring(e,encoding='unicode'))
 # Every original invisible index anchor remains a link target.
 s=''.join('<span id="'+escape(i,quote=True)+'"></span>' for i in b['ids'])+s
 wrapper=E.fromstring(('<div xmlns="'+X+'">'+s+'</div>').encode())
 el=b['el'];tail=el.tail
 for c in list(el):el.remove(c)
 el.text=wrapper.text
 for c in list(wrapper):wrapper.remove(c);el.append(c)
 el.tail=tail;changed+=1

if missing and '--preview' not in sys.argv:raise RuntimeError(f'{len(missing)} untranslated blocks')
notes=json.loads((ROOT/'figure-notes.json').read_text())
heading_map={}
for name,tree in trees.items():
 tree.set('lang','zh-CN');tree.set('{http://www.w3.org/XML/1998/namespace}lang','zh-CN')
 for h in tree.xpath('//*[local-name()="h1" or local-name()="h2" or local-name()="h3"]'):
  txt=''.join(h.itertext()).strip()
  for a in h.iterancestors():
   if a.get('id'):heading_map[(name,a.get('id'))]=txt;break
 for e in tree.xpath('//*[@data-pdf-bookmark]'):e.set('data-pdf-bookmark',label(e.get('data-pdf-bookmark')))
 for img in list(tree.xpath('//*[local-name()="img"]')):
  key=Path(img.get('src','')).name
  if key in notes:
   p=E.Element('{'+X+'}p',{'class':'translator-figure-note'});p.text='译者附注｜'+notes[key]
   # Put annotations after the image container, outside a hyperlink if present.
   container=img.getparent()
   if tag(container)=='a':container=container.getparent()
   container.addnext(p)
 for title in tree.xpath('//*[local-name()="head"]/*[local-name()="title"]'):title.text=TITLE

# Add Chinese reading copies of prompts, comments, and natural-language literals.
example_missing=[]
if (ROOT/'example-manifest.json').exists():
 for rec in json.loads((ROOT/'example-manifest.json').read_text()):
  if rec['name'] not in trees:continue
  pres=trees[rec['name']].xpath('//*[local-name()="pre"]')
  if rec['index']>=len(pres):continue
  box=E.Element('{'+X+'}div',{'class':'translation-example'})
  head=E.SubElement(box,'{'+X+'}p',{'class':'translation-example-title'});head.text='译者附注｜'+rec['kind']
  for key in rec['keys']:
   f=CACHE/(key+'.json')
   if not f.exists():example_missing.append(key);continue
   d=json.loads(f.read_text());txt=cached(d['source'])
   para=E.SubElement(box,'{'+X+'}p');para.text=normalize(txt)
  if len(box)>1:pres[rec['index']].addnext(box)
if example_missing and '--preview' not in sys.argv:raise RuntimeError(f'{len(example_missing)} missing example translations')

# Add a clear provenance and scope note to the existing title page.
name='EPUB/titlepage01.html'
if name in trees:
 body=trees[name].find('h:body',NS)
 note=E.fromstring(('''<section xmlns="'''+X+'''" class="translation-note"><h1>译稿说明</h1><p>本书作者：Shreya Shankar、Hamel Husain。本文件基于用户提供的英文 EPUB 制作，是供个人学习使用的非官方机器辅助简体中文译稿，未经过逐句人工校对。版权及原书出版信息归原权利人所有。</p><p>正文按原书段落翻译。代码块、内联代码、公式和数值保留原文；参考文献条目保留原文，便于检索。原图保留，图下“译者附注”为中文阅读辅助，并非原书正文。目录、脚注和章节链接沿用原书结构。</p><p>代码中的英文注释、字符串及提示词保留，以免改变可执行行为；其自然语言内容另附中文阅读对照。书中工具和模型名称反映原书版本，不代表当前推荐。原书索引按英文条目顺序保留，中文翻译后未重新按拼音排序。</p><p>制作日期：2026 年 12 月 1 日。建议在实际使用公式、统计方法或代码时对照英文原文核实。</p></section>''').encode())
 body.append(note)

z=zipfile.ZipFile(SRC);updates={}
for name,tree in trees.items():updates[name]=E.tostring(tree,encoding='utf-8',xml_declaration=True)
opf=E.fromstring(z.read('content.opf'));dc={'d':'http://purl.org/dc/elements/1.1/'}
opf.find('.//d:title',dc).text=TITLE
opf.find('.//d:language',dc).text='zh-CN'
opf.find('.//d:description',dc).text='基于用户提供的英文原书制作的非官方机器辅助中文译稿。正文翻译，代码与参考文献保留原文，原图附中文说明。'
updates['content.opf']=E.tostring(opf,encoding='utf-8',xml_declaration=True)
ncx=E.fromstring(z.read('toc.ncx'));ncx.set('{http://www.w3.org/XML/1998/namespace}lang','zh-CN')
for np in ncx.xpath('//*[local-name()="navPoint"]'):
 tx=np.find('{*}navLabel/{*}text');content=np.find('{*}content')
 if tx is None:continue
 src=unquote(content.get('src','')) if content is not None else ''
 file,_,anchor=src.partition('#')
 tx.text=heading_map.get((file,anchor)) or label(tx.text or '')
for tx in ncx.xpath('//*[local-name()="docTitle"]/*[local-name()="text"]'):tx.text=TITLE
updates['toc.ncx']=E.tostring(ncx,encoding='utf-8',xml_declaration=True)
CSS='''
/* Chinese reading layout */
body, body.calibre {font-family:"Songti SC","Noto Serif CJK SC",serif !important;font-size:1em;line-height:1.75;color:#222;}
p {line-height:1.75;orphans:2;widows:2;}
h1,h2,h3,h4,h5,h6 {font-family:"Heiti SC","PingFang SC",sans-serif !important;line-height:1.4;page-break-after:avoid;}
h1 {margin-top:1.5em;margin-bottom:0.8em;}
pre,pre *,code,code * {font-family:Menlo,monospace !important;line-height:1.4 !important;}
pre {white-space:pre-wrap !important;overflow-wrap:anywhere;word-wrap:break-word;font-size:0.73em !important; padding:0.8em;background:#f5f5f5;page-break-inside:auto;}
code {overflow-wrap:anywhere;}
table {width:100% !important;table-layout:auto;font-size:0.82em;border-collapse:collapse;}
th,td {padding:0.4em !important;vertical-align:top;line-height:1.5;word-wrap:break-word;}
tr {page-break-inside:avoid;}
img {max-width:100% !important;height:auto !important;}
figure {page-break-inside:auto;}
.translator-figure-note {font-family:"Heiti SC",sans-serif;font-size:0.79em;line-height:1.6;color:#435366;background:#f4f7fa;padding:0.7em;border-left:2px solid #8aa6bf;margin:0.7em 0 1.2em;}
.translation-example {border-left:2px solid #8aa6bf;padding:0.5em 0.8em;margin:1em 0;background:#f6f8fa;font-size:0.82em;line-height:1.65;}
.translation-example p {white-space:pre-wrap;line-height:1.65;}
.translation-example-title {font-weight:bold;color:#435366;}
.translation-note {page-break-before:always;}
.translation-note p {font-size:0.9em;}
'''
updates['stylesheet.css']=z.read('stylesheet.css')+CSS.encode()
filename=('排版预览' if '--preview' in sys.argv else TITLE)+'.epub'
target=OUT/filename
with zipfile.ZipFile(target,'w') as w:
 w.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
 for info in z.infolist():
  if info.filename=='mimetype':continue
  w.writestr(info.filename,updates.get(info.filename,z.read(info.filename)),compress_type=zipfile.ZIP_DEFLATED)
report={'translated_blocks':changed,'total_blocks':len(bs),'missing_blocks':missing,'figure_notes':len(notes)}
(ROOT/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(target,report['translated_blocks'],'/',report['total_blocks'],flush=True)
