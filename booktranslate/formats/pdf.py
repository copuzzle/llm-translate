"""Text-layer PDF → page translations → HTML/PDF with original figure appendix."""
from ..rendering import render_pdf
from ..languages import direction, notice, font_family
import html
import re
import pymupdf as fitz
from ..project import task, write_json, read_json


def prepare(project):
    cfg = project.config.get('pdf', {})
    crop = cfg.get('crop', [0, 0, 1, 1])
    if len(crop)!=4 or not (0<=crop[0]<crop[2]<=1 and 0<=crop[1]<crop[3]<=1):
        raise ValueError('pdf.crop must be [left, top, right, bottom] normalized to 0..1')
    tasks, pages, figures, needs_ocr = [], [], [], []
    sidecar = read_json(project.resolve(cfg['text_source'])) if cfg.get('text_source') else None
    skip = set(cfg.get('skip_pages', []))
    with fitz.open(project.source) as source:
        for number, page in enumerate(source, 1):
            texts = []
            width, height = page.rect.width, page.rect.height
            left, top, right, bottom = cfg.get('crop', [0, 0, 1, 1])
            for x0,y0,x1,y1,raw,_,kind in page.get_text('blocks'):
                if kind != 0 or x1 < width*left or x0 > width*right or y1 < height*top or y0 > height*bottom:
                    continue
                raw = raw.replace('\u00ad', '').strip()
                if any(re.fullmatch(pattern, raw) for pattern in cfg.get('ignore_patterns', [])):
                    continue
                if cfg.get('join_lines', True):
                    raw = re.sub(r'(?<=[A-Za-z])-\n(?=[a-z])', '', raw)
                    raw = re.sub(r'\s*\n\s*', ' ', raw)
                if raw: texts.append(raw)
            text = '\n\n'.join(texts)
            if sidecar is not None:
                if str(number) not in sidecar:raise ValueError(f'Missing sidecar text for page {number}')
                text = sidecar[str(number)]
            if page.get_image_info() or len(page.get_drawings()) > cfg.get('drawing_threshold', 6):
                figures.append(number)
            if not text.strip() and number not in skip:
                needs_ocr.append(number)
            record = dict(page=number, skipped=number in skip, key=None)
            if text.strip() and number not in skip:
                t = task(text, kind='page', page=number)
                tasks.append(t);record['key']=t['key']
            pages.append(record)
    write_json(project.work/'extracted-pages.json', {str(p['page']):next((t['text'] for t in tasks if t['page']==p['page']), '') for p in pages})
    return project.save_manifest(tasks, pages=pages, figures=[n for n in figures if n not in skip], needs_ocr=needs_ocr)


def build(project, preview=False):
    manifest = project.manifest(); cfg = project.config.get('pdf', {})
    if manifest['needs_ocr'] and not preview:
        raise ValueError(f"Pages without text require OCR or explicit skip_pages: {manifest['needs_ocr']}")
    sections, missing = [], []
    chinese = project.target_language.startswith('zh')
    chapters = cfg.get('headings', {})
    for t in manifest['tasks']:
        text = project.cached(t)
        if text is None:
            missing.append(t['page']); text = ('[未翻译 / untranslated]' if chinese else '[untranslated]')+'\n\n'+t['text']
        heading = chapters.get(str(t['page']))
        content = ''.join('<p>'+html.escape(p).replace('\n','<br>')+'</p>' for p in re.split(r'\n\s*\n',text))
        locator = f'原 PDF 第 {t["page"]} 页' if chinese else f'Source PDF page {t["page"]}'
        sections.append(f'<section><div class="locator">{locator}</div>'+
                        (f'<h2>{html.escape(heading)}</h2>' if heading else '')+content+'</section>')
    if missing and not preview:
        raise ValueError(f'{len(missing)} untranslated pages')
    for number in manifest['needs_ocr']:
        heading = f'原 PDF 第 {number} 页' if chinese else f'Source PDF page {number}'
        pending = '本页无可提取文字，待 OCR 或人工确认。' if chinese else 'No extractable text; OCR or manual confirmation required.'
        sections.append(f'<section><h2>{heading}</h2><p>{pending}</p></section>')
    css = '''@page{size:A4;margin:18mm 22mm}body{font:11pt/1.75 "Songti SC","Noto Serif CJK SC",serif;color:#202a29}h1,h2{font-family:"PingFang SC",sans-serif}section{break-before:page}p{overflow-wrap:anywhere}.locator{font:9pt sans-serif;color:#376961;border-bottom:1px solid #bccbc8;padding-bottom:8px}'''
    css = css.replace('"Songti SC","Noto Serif CJK SC",serif',font_family(project.target_language))
    note = notice(project.target_language,preview)
    document = '<!doctype html><html lang="'+project.target_language+'" dir="'+direction(project.target_language)+'"><meta charset="utf-8"><title>'+html.escape(project.title)+'</title><style>'+css+'</style><h1>'+html.escape(project.title)+'</h1><p>'+note+'</p>'+''.join(sections)+'</html>'
    project.output.mkdir(parents=True,exist_ok=True);project.work.mkdir(parents=True,exist_ok=True)
    stem = 'preview' if preview else 'translated'
    html_file = project.output/(stem+'.html');html_file.write_text(document,encoding='utf-8')
    intermediate = project.work/(stem+'-typeset.pdf');render_pdf(html_file,intermediate,cfg.get('chrome'))
    target = project.output/(stem+'.pdf')
    appendix = manifest['figures'] if cfg.get('figure_appendix',True) else []
    with fitz.open(intermediate) as result, fitz.open(project.source) as source:
        count=result.page_count
        for number in appendix:result.insert_pdf(source,from_page=number-1,to_page=number-1)
        bookmarks=[[1,'原版图表页面' if chinese else 'Original figure pages',count+1]] if appendix else []
        bookmarks += [[2,f'原 PDF 第 {n} 页' if chinese else f'Source PDF page {n}',count+i+1] for i,n in enumerate(appendix)]
        if bookmarks:result.set_toc(bookmarks)
        result.xref_set_key(result.pdf_catalog(), 'Lang', '('+project.target_language+')')
        result.set_metadata({'title':project.title,'subject':'Machine-assisted translation ('+project.target_language+')'})
        result.save(target,garbage=3,deflate=True)
    report=dict(output=str(target),preview=preview,missing_pages=missing,needs_ocr=manifest['needs_ocr'],
                translated_layout_pages=count,appendix_pages=appendix)
    write_json(project.work/('preview-build.json' if preview else 'build.json'),report)
    return report


def audit(project, preview=False):
    target=project.output/('preview.pdf' if preview else 'translated.pdf')
    manifest=project.manifest();issues=[]
    report_file=project.work/('preview-build.json' if preview else 'build.json')
    from ..project import read_json
    report=read_json(report_file,{})
    with fitz.open(target) as doc:
        count=doc.page_count
        expected=report.get('translated_layout_pages',0)+len(report.get('appendix_pages',[]))
        if count!=expected:issues.append('PDF page count differs from build report')
        if not doc[0].get_text().strip():issues.append('Cover has no text')
    if not preview and manifest['needs_ocr']:issues.append('Pages still require OCR')
    result=dict(output=str(target),pages=count,issues=issues,note='Visual review and semantic review are still required')
    write_json(project.work/('preview-audit.json' if preview else 'audit.json'),result)
    return result
