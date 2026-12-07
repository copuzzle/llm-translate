from translate_book import *
items={}
for name,tree in documents():
 for a in tree.xpath('//*[local-name()="a"]'):
  if a.get('data-type') in {'indexterm','noteref'}:continue
  if 'bibliography' in name:continue
  s=''.join(a.itertext()).strip()
  if not s or len(s)>230 or not re.search('[A-Za-z]{2}',s):continue
  if re.match(r'^(https?://|www\.)',s):continue
  if re.search(r'\b(?:19|20)\d\d[a-z]?\b',s):continue
  if ref_zh(s)!=s:continue
  key=hashlib.sha256(s.encode()).hexdigest()[:24]
  items[key]=dict(key=key,text=s,name='link-label',index=len(items))
z=zipfile.ZipFile(SRC);tree=E.fromstring(z.read('toc.ncx'))
for a in tree.xpath('//*[local-name()="navLabel"]/*[local-name()="text"]'):
 s=a.text or '';key=hashlib.sha256(s.encode()).hexdigest()[:24]
 items[key]=dict(key=key,text=s,name='toc-label',index=len(items))
print('LABELS',len(items),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(translate,items.values()))
