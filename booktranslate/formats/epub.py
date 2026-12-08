"""Package-aware EPUB translation preserving code, math, links and original assets."""
from pathlib import PurePosixPath
from collections import Counter
from copy import deepcopy
from html import escape
from urllib.parse import unquote,urlsplit
import ast
import io
import posixpath
import re
import tokenize
import zipfile
from lxml import etree as E
from ..project import task, write_json, TOKEN
from ..languages import has_letters, direction, notice, font_family

BLOCK={'p','h1','h2','h3','h4','h5','h6','caption','figcaption','dt','dd','th','td','li'}
SKIP={'pre','code','math','svg','script','style'}
X='http://www.w3.org/1999/xhtml'


def tag(el):return E.QName(el).localname if isinstance(el.tag,str) else ''


def parse(data):return E.fromstring(data,E.XMLParser(resolve_entities=False,no_network=True))


def relative(name,href):return posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(href)))


def package(project):
    with zipfile.ZipFile(project.source) as z:
        container=parse(z.read('META-INF/container.xml'))
        roots=container.xpath('//*[local-name()="rootfile"]/@full-path')
        if not roots:raise ValueError('EPUB container has no OPF rootfile')
        opf_name=roots[0];opf=parse(z.read(opf_name))
        items={e.get('id'):e for e in opf.xpath('//*[local-name()="manifest"]/*[local-name()="item"]')}
        docs={};ncxs=[];navs=[]
        for item in items.values():
            name=relative(opf_name,item.get('href',''));media=item.get('media-type','')
            if media=='application/xhtml+xml':docs[name]=parse(z.read(name))
            if media=='application/x-dtbncx+xml':ncxs.append(name)
            if 'nav' in item.get('properties','').split():navs.append(name)
        spine=[relative(opf_name,items[e.get('idref')].get('href')) for e in opf.xpath('//*[local-name()="spine"]/*[local-name()="itemref"]') if e.get('idref') in items]
        return dict(opf_name=opf_name,opf=opf,docs=docs,ncxs=ncxs,navs=navs,spine=spine)


def ref_zh(text):
    for en,cn in [('Chapter','第{}章'),('Figure','图{}'),('Table','表{}'),('Example','示例{}')]:
        text=re.sub(en+r'[\s\xa0]+([\d-]+)',lambda m:cn.format(m[1]),text)
    return text


def serialize(el, localize=True):
    protected=[];ids=[]
    def walk(e):
        parts=[e.text or '']
        for c in e:
            if not isinstance(c.tag,str):
                raw=deepcopy(c);raw.tail=None
                parts.append(f'ZXQ{len(protected):03}QXZ');protected.append(E.tostring(raw,encoding='unicode'))
            elif c.get('data-type')=='indexterm':
                if c.get('id'):ids.append(c.get('id'))
            elif tag(c) in SKIP or tag(c)=='sup' or (tag(c)=='a' and c.get('href')) or c.get('translate')=='no':
                raw=deepcopy(c);raw.tail=None
                if localize and tag(raw)=='a' and raw.get('data-type')=='xref':
                    for n in raw.iter():
                        if n.text:n.text=ref_zh(n.text)
                        if n.tail:n.tail=ref_zh(n.tail)
                parts.append(f'ZXQ{len(protected):03}QXZ');protected.append(E.tostring(raw,encoding='unicode'))
            else:
                if c.get('id'):ids.append(c.get('id'))
                parts.append(walk(c))
            parts.append(c.tail or '')
        return ''.join(parts)
    return re.sub(r'\s+',' ',walk(el)).strip(),protected,ids


def plan(project,pkg):
    cfg=project.config.get('epub',{});tasks=[];examples=[]
    preserve=cfg.get('preserve_documents',[])
    with zipfile.ZipFile(project.source) as z:
        for name,tree in pkg['docs'].items():
            body=tree.find('{*}body')
            if body is None:continue
            kept=any(re.search(pattern,name) for pattern in preserve)
            selected=[]
            for el in body.iter():
                if tag(el) not in BLOCK or any(tag(a) in SKIP or a.get('translate')=='no' for a in [el,*el.iterancestors()]):continue
                if any(tag(c) in BLOCK for c in el.iterdescendants()):continue
                if kept and tag(el) not in {'h1','h2','h3'}:continue
                text,protected,ids=serialize(el,cfg.get('localize_references',True) and project.target_language == 'zh-CN')
                if not text:continue
                selected.append(el)
                tasks.append(task(text,kind='block',name=name,xpath=tree.getroottree().getpath(el),protected=protected,ids=ids))
            # Cover text outside terminal blocks, including EPUB3 nav labels and mixed-content parents.
            # Protected links inside a selected block need separate label translations.
            for el in body.iter():
                if not isinstance(el.tag,str):continue
                if kept:continue
                for field in ('text','tail'):
                    text=getattr(el,field)
                    if not text or not has_letters(text):continue
                    # Tail is outside its element, so use the parent's protection context.
                    context=el if field=='text' else el.getparent()
                    if context is None:continue
                    if any(tag(a) in SKIP or a.get('translate')=='no' for a in [context,*context.iterancestors()]):continue
                    inside=any(a in selected for a in [context,*context.iterancestors()])
                    link=next((a for a in [context,*context.iterancestors()] if tag(a)=='a'),None)
                    if inside and link is None:continue
                    if link is not None and link.get('data-type') in {'noteref','indexterm'}:continue
                    if re.match(r'^\s*(https?://|www\.)',text):continue
                    stripped=' '.join(text.split())
                    tasks.append(task(stripped,kind='label' if inside else 'text',name=name,xpath=tree.getroottree().getpath(el),field=field))
            if cfg.get('example_notes',False) and not kept:
                for i,pre in enumerate(tree.xpath('//*[local-name()="pre"]')):
                    code=''.join(pre.itertext());texts=[]
                    try:
                        parsed=ast.parse(code)
                        texts += [n.value.strip() for n in ast.walk(parsed) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(re.findall('[A-Za-z]{2,}',n.value))>=4]
                        try:texts += [t.string.lstrip('# ').strip() for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type==tokenize.COMMENT and len(re.findall('[A-Za-z]{2,}',t.string))>=2]
                        except tokenize.TokenError:pass
                    except SyntaxError:texts=[code]
                    ts=[task(s,kind='example',name=name) for s in dict.fromkeys(texts) if s.strip()]
                    tasks.extend(ts)
                    if ts:examples.append(dict(name=name,index=i,keys=[t['key'] for t in ts]))
        for name in pkg['ncxs']:
            tree=parse(z.read(name))
            for el in tree.xpath('//*[local-name()="navLabel"]/*[local-name()="text"]'):
                if el.text:tasks.append(task(el.text,kind='ncx',name=name,xpath=tree.getroottree().getpath(el)))
    return tasks,examples


def prepare(project):
    pkg=package(project);tasks,examples=plan(project,pkg)
    return project.save_manifest(tasks,examples=examples,opf=pkg['opf_name'],spine=pkg['spine'])


def build(project,preview=False):
    manifest=project.manifest();pkg=package(project);cfg=project.config.get('epub',{})
    updates={};missing=[];changed=0
    with zipfile.ZipFile(project.source) as z:
        trees={**pkg['docs'],**{n:parse(z.read(n)) for n in pkg['ncxs']}}
        # Translate labels before protecting/reinserting links; do not lose translated link text.
        ordered=sorted(manifest['tasks'],key=lambda t:0 if t['kind'] in {'label','text','ncx'} else 1)
        for t in ordered:
            translated=project.cached(t)
            if translated is None:missing.append(t['key']);continue
            if t['kind']=='example':continue
            tree=trees[t['name']];matches=tree.xpath(t['xpath'])
            if not matches:raise ValueError(f"Stale locator: {t['name']} {t['xpath']}")
            el=matches[0]
            if t['kind']!='block':
                field=t.get('field','text');old=getattr(el,field) or ''
                setattr(el,field,(' ' if old[:1].isspace() else '')+translated+(' ' if old[-1:].isspace() else ''))
            else:
                # Re-serialize now to include already translated link labels.
                _,protected,_=serialize(el,cfg.get('localize_references',True) and project.target_language == 'zh-CN')
                s=escape(translated)
                for i,raw in enumerate(protected):s=s.replace(f'ZXQ{i:03}QXZ',raw)
                s=''.join('<span xmlns="'+X+'" id="'+escape(i,quote=True)+'"></span>' for i in t['ids'])+s
                wrapper=parse(('<div xmlns="'+X+'">'+s+'</div>').encode())
                for child in list(el):el.remove(child)
                el.text=wrapper.text
                for child in list(wrapper):wrapper.remove(child);el.append(child)
            changed+=1
        if missing and not preview:raise ValueError(f'{len(set(missing))} missing translations; run translate or build --preview')
        for rec in manifest.get('examples',[]):
            pre=trees[rec['name']].xpath('//*[local-name()="pre"]')[rec['index']]
            box=E.Element('{'+X+'}div',{'class':'translation-example'})
            E.SubElement(box,'{'+X+'}p').text=('译者附注｜代码阅读对照' if project.target_language.startswith('zh') else 'Translator note | Code reading guide')
            for key in rec['keys']:
                t=next(t for t in manifest['tasks'] if t['key']==key)
                text=project.cached(t)
                if text is not None:E.SubElement(box,'{'+X+'}p').text=text
            if len(box)>1:pre.addnext(box)
        notes=project.mapping('figure_notes')
        for name,tree in pkg['docs'].items():
            tree.set('lang',project.target_language);tree.set('{http://www.w3.org/XML/1998/namespace}lang',project.target_language)
            tree.set('dir',direction(project.target_language))
            for image in tree.xpath('//*[local-name()="img"]'):
                text=notes.get(PurePosixPath(image.get('src','')).name)
                if text:
                    p=E.Element('{'+X+'}p',{'class':'translator-figure-note'});p.text=('译者附注｜' if project.target_language.startswith('zh') else 'Translator note | ')+text
                    container=image
                    if tag(container.getparent())=='a':container=container.getparent()
                    container.addnext(p)
            # Inject an independent stylesheet; never assume stylesheet.css or overwrite source assets.
            head=tree.find('{*}head')
            if head is not None:
                E.SubElement(head,'{'+X+'}style').text=CSS.replace('"Songti SC","Noto Serif CJK SC",serif',font_family(project.target_language))
        first=next((name for name in pkg['spine'] if name in pkg['docs']),None)
        if first:
            body=pkg['docs'][first].find('{*}body')
            if body is not None:
                note=E.Element('{'+X+'}aside',{'class':'translation-example'})
                note.text=notice(project.target_language,preview)
                body.insert(0,note)
        for name,tree in trees.items():updates[name]=E.tostring(tree,encoding='utf-8',xml_declaration=True)
        metadata=pkg['opf'].find('{*}metadata')
        if metadata is None:raise ValueError('OPF metadata missing')
        for local,value in [('title',project.title),('language',project.target_language)]:
            node=metadata.find('{http://purl.org/dc/elements/1.1/}'+local)
            if node is None:node=E.SubElement(metadata,'{http://purl.org/dc/elements/1.1/}'+local)
            node.text=value
        spine=pkg['opf'].find('{*}spine')
        if spine is not None and pkg['opf'].get('version','').startswith('3'):
            spine.set('page-progression-direction',direction(project.target_language))
        updates[pkg['opf_name']]=E.tostring(pkg['opf'],encoding='utf-8',xml_declaration=True)
        project.output.mkdir(parents=True,exist_ok=True)
        target=project.output/('preview.epub' if preview else 'translated.epub')
        with zipfile.ZipFile(target,'w') as dest:
            dest.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
            for info in z.infolist():
                if info.filename!='mimetype':dest.writestr(info.filename,updates.get(info.filename,z.read(info.filename)),compress_type=zipfile.ZIP_DEFLATED)
    result=dict(output=str(target),preview=preview,changed=changed,missing=len(set(missing)))
    write_json(project.work/('preview-build.json' if preview else 'build.json'),result)
    return result


CSS='''body{font-family:"Songti SC","Noto Serif CJK SC",serif;line-height:1.75}p{line-height:1.75}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.8em}code{overflow-wrap:anywhere}img{max-width:100%;height:auto}td,th{vertical-align:top;overflow-wrap:anywhere}.translation-example,.translator-figure-note{border-left:2px solid #8aa6bf;background:#f6f8fa;padding:.7em;font-size:.85em}.translation-example p{white-space:pre-wrap}'''


def audit(project,preview=False):
    target=project.output/('preview.epub' if preview else 'translated.epub');issues=[];stats=Counter()
    with zipfile.ZipFile(project.source) as src,zipfile.ZipFile(target) as dest:
        original=package(project)['docs']
        trees={n:parse(dest.read(n)) for n in original}
        for name,tree in original.items():
            output=trees[name]
            for kind in ['pre','code','math','svg']:
                a=tree.xpath('//*[local-name()="'+kind+'"]');b=output.xpath('//*[local-name()="'+kind+'"]')
                stats[kind]+=len(a)
                if [''.join(e.itertext()) for e in a]!=[''.join(e.itertext()) for e in b]:issues.append([name,kind,'content changed'])
            lost=set(tree.xpath('//@id'))-set(output.xpath('//@id'))
            if lost:issues.append([name,'lost anchors',sorted(lost)])
            stats['anchors']+=len(tree.xpath('//@id'))
            if TOKEN.search(dest.read(name).decode()):issues.append([name,'unresolved placeholders'])
        for name in dest.namelist():
            if name.endswith('.ncx'):trees[name]=parse(dest.read(name))
        for name,tree in trees.items():
            for href in tree.xpath('//@href | //*[local-name()="content"]/@src | //*[local-name()="img"]/@src'):
                url=urlsplit(href)
                if url.scheme or url.netloc:continue
                path=relative(name,url.path) if url.path else name
                if path not in dest.namelist():issues.append([name,'missing target',href]);continue
                if url.fragment and path in trees and unquote(url.fragment) not in trees[path].xpath('//@id'):issues.append([name,'missing anchor',href])
        # Untouched image and font bytes must stay identical.
        for name in src.namelist():
            if name.lower().endswith(('.png','.jpg','.jpeg','.gif','.svg','.ttf','.otf','.woff','.woff2')) and src.read(name)!=dest.read(name):issues.append([name,'asset changed'])
    flags=[]
    tasks={t['key']:t for t in project.manifest()['tasks']}
    for t in tasks.values():
        translated=project.cached(t)
        if translated is None:continue
        a=Counter(re.findall(r'\d+(?:\.\d+)?',TOKEN.sub('',t['text'])))
        b=Counter(re.findall(r'\d+(?:\.\d+)?',TOKEN.sub('',translated)))
        if a-b:flags.append(dict(key=t['key'],missing_numbers=dict(a-b)))
    write_json(project.work/'numeric-review.json',flags)
    result=dict(output=str(target),stats=dict(stats),issues=issues,numeric_review=len(flags))
    write_json(project.work/('preview-audit.json' if preview else 'audit.json'),result)
    return result
