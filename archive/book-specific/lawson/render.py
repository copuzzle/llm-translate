import os
import html, json, re, subprocess, sys
from pathlib import Path
import pymupdf as pdf
from translate import chapters, parts, source, work

out = Path(__file__).resolve().parent/'output'
out.mkdir(parents=True, exist_ok=True)
output = out / ('设计师如何思考（第四版）·简体中文译稿.pdf' if len(sys.argv)==1 else '设计师如何思考（第四版）·中文在译稿.pdf')
page_total = json.loads((work/'pages.json').read_text())
with pdf.open(source) as original:
    graphics = json.loads((work/'illustrations.json').read_text())
    entries = []
    parts_html = []
    for number in range(2,len(original)+1):
        target = work/f'{number:03}.txt'
        if not target.exists():
            if len(sys.argv)==1:
                raise RuntimeError(f'Missing source page {number}')
            break
        cn = target.read_text().strip().replace('\u200b','')
        label = f'原 PDF 第 {number} 页'
        if number>=10:
            if number in chapters:
                chapter = list(chapters).index(number)+1
                heading = (f'第 {chapter} 章　' if chapter<=16 else '')+chapters[number]
                entries.append((heading,number))
            else:
                heading = ''
            if number not in parts:
                label += f'　·　原书第 {number-(8 if number<=58 else 7 if number<=133 else 6 if number<=317 else 5)} 页'
        else:
            heading = {2:'扉页',3:'版权页',4:'目录',5:'序言',8:'致谢'}.get(number,'')
            if heading:
                entries.append((heading,number))
        if number in parts:
            heading = parts[number]
            entries.append((heading,number))
        if heading and number in parts:
            cn = ''
        paragraphs = re.split(r'\n\s*\n',cn)
        encoded = ''.join('<p>'+html.escape(p).replace('\n','<br>')+'</p>' for p in paragraphs if p.strip())
        image_note = '　·　原版图表见文末附录' if number in graphics else ''
        parts_html.append(f'<section id="src{number}"><div class="locator">{label}{image_note}</div>'
                          +(f'<h2>{heading}</h2>' if heading else '')+encoded+'</section>')
    last_source = max(int(re.search(r'id="src(\d+)', item).group(1)) for item in parts_html)
    toc = ''.join(f'<li><a href="#src{n}">{title}</a></li>' for title,n in entries)
    cover = '<header><div class="eyebrow">BRYAN LAWSON　／　第四版</div><h1>设计师如何思考</h1><div class="subtitle">揭秘设计过程</div><p>简体中文机器翻译稿</p><p class="note">按原 PDF 逐页编排。原版图表页面附在文末，图内标注保留原文。</p><h2>译稿导航</h2><ul>'+toc+'</ul></header>'
    styles = '''
    @page { size:A4; margin:18mm 22mm 19mm; }
    body { margin:0; color:#202a29; font:11pt/1.65 "PingFang SC","Songti SC",serif; }
    header, section { break-after:page; } header { padding-top:12mm; } section:last-child { break-after:auto; }
    h1,h2,.subtitle { font-family:"PingFang SC",sans-serif; } h1 { font-size:38pt; line-height:1.15;margin:0.3em 0; }
    h2 { margin:0 0 0.75em; font-size:17pt; } p { margin:0 0 0.7em; overflow-wrap:anywhere; }
    .subtitle { font-size:20pt; margin-bottom:1em; } .eyebrow,.locator { color:#376961; font-size:9pt; letter-spacing:0.06em; }
    .locator { border-bottom:0.6pt solid #bccbc8; padding-bottom:3mm; margin-bottom:5mm; }
    .note { color:#556562; font-size:10pt; } header h2 { margin-top:1.5em; } ul { columns:2; list-style:none; padding:0; } li { margin:0 0 0.4em; }
    a { color:#376961; text-decoration:none; } '''
    html_file = work/'book.html'
    html_file.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>设计师如何思考</title><style>'+styles+'</style>'+cover+''.join(parts_html)+(
        f'<section><div class="locator">附录</div><h2>原版图表页面</h2><p>按原 PDF 页序排列，共 {sum(2<=n<=last_source for n in graphics)} 页。</p></section>'
        if any(2<=n<=last_source for n in graphics) else ''))
    intermediate = work/'typeset.pdf'
    chrome = os.environ.get('CHROME_BIN', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    subprocess.run([chrome,'--headless','--disable-gpu','--no-pdf-header-footer','--user-data-dir='+str(work/'chrome'),
                    '--print-to-pdf='+str(intermediate),html_file.as_uri()],check=True, capture_output=True)
    with pdf.open(intermediate) as result:
        appendix = result.page_count
        for n in graphics:
            if not (2<=n<=last_source):
                continue
            result.insert_pdf(original,from_page=n-1,to_page=n-1)
        bookmarks = []
        for idx, current in enumerate(result):
            if idx >= appendix:
                break
            first_lines = current.get_text().splitlines()[:4]
            for title,n in entries:
                if any(re.match(fr'原 PDF 第 {n} 页', line) for line in first_lines):
                    bookmarks.append([1,title,idx+1])
            if any('原版图表页面' in line.strip() for line in first_lines):
                bookmarks.append([1,'原版图表页面',idx+1])
        for idx,n in enumerate((n for n in graphics if 2<=n<=last_source),appendix+1):
            bookmarks.append([2 if bookmarks else 1,f'原 PDF 第 {n} 页',idx])
        if bookmarks:
            result.set_toc(bookmarks)
        result.set_metadata({'title':'设计师如何思考（第四版）','author':'Bryan Lawson','subject':'简体中文机器翻译稿'})
        result.save(output,garbage=3,deflate=True)
        result[0].get_pixmap().save(work/'cover.png')
        result[min(4,appendix-1)].get_pixmap().save(work/'body.png')
        print(output, result.page_count, 'pages;', appendix,'typeset pages')
