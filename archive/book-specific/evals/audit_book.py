from translate_book import *
from urllib.parse import unquote,urlsplit
from collections import Counter
from html import unescape
out=ROOT/'output'/'AI 工程师的评估实践：系统衡量与改进 AI 应用·简体中文译稿.epub'
if '--preview' in sys.argv:out=ROOT/'output'/'排版预览.epub'
a=zipfile.ZipFile(SRC);b=zipfile.ZipFile(out);issues=[];stats=Counter()
for name in a.namelist():
 if not name.endswith(('.html','.xhtml')):continue
 t1=E.fromstring(a.read(name));t2=E.fromstring(b.read(name))
 for kind in ['pre','code','math']:
  x1=t1.xpath('//*[local-name()="'+kind+'"]');x2=t2.xpath('//*[local-name()="'+kind+'"]')
  stats[kind]+=len(x1)
  if len(x1)!=len(x2):issues.append((name,kind,'count changed',len(x1),len(x2)))
  elif [''.join(e.itertext()) for e in x1]!=[''.join(e.itertext()) for e in x2]:issues.append((name,kind,'text changed'))
 ids1=set(t1.xpath('//@id'));ids2=set(t2.xpath('//@id'))
 if ids1-ids2:issues.append((name,'lost anchors',sorted(ids1-ids2)))
 stats['original_anchors']+=len(ids1)
 if re.search(r'ZXQ\d{3}QXZ',b.read(name).decode()):issues.append((name,'unresolved placeholder'))
 targets={n:E.fromstring(b.read(n)) for n in b.namelist() if n.endswith(('.html','.xhtml'))}
for name,t in targets.items():
 for href in t.xpath('//@href'):
  u=urlsplit(href)
  if u.scheme or u.netloc:continue
  p=unquote(u.path);anchor=unquote(u.fragment)
  import posixpath
  target=posixpath.normpath(posixpath.join(posixpath.dirname(name),p)) if p else name
  if target not in b.namelist():issues.append((name,'missing local target',href));continue
  if anchor and target in targets and anchor not in targets[target].xpath('//@id'):issues.append((name,'missing anchor',href))
report={'epub':str(out),'stats':dict(stats),'issues':issues}
(ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False)[:2500])
# Separate heuristic queue; numeric checks are review flags rather than proof of error.
flags=[]
for f in CACHE.glob('*.json'):
 d=json.loads(f.read_text());s=re.sub(r'ZXQ\d{3}QXZ','',d['source']);tr=re.sub(r'ZXQ\d{3}QXZ','',d['translation'])
 sn=Counter(re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)?',s));tn=Counter(re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)?',tr))
 if sn-tn:flags.append({'key':f.stem,'missing_numbers':dict(sn-tn),'source':d['source'],'translation':d['translation']})
(ROOT/'numeric-review.json').write_text(json.dumps(flags,ensure_ascii=False,indent=2));print('Numeric review flags:',len(flags))

if issues:sys.exit(2)
