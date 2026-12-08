"""Run with python -m booktranslate. All project paths are config-relative."""
import argparse
import importlib
import json
import sys
from pathlib import Path
from .languages import language_tag, language_name, font_family
from .core import Project, read_json, write_json, task, status, translate, validate


def adapter(project):return importlib.import_module('booktranslate.formats.'+project.format)


def main(argv=None):
    parser=argparse.ArgumentParser(description='PDF / EPUB / Markdown book translation workflows')
    sub=parser.add_subparsers(dest='command',required=True)
    sentence=sub.add_parser('text', help='Translate a sentence without creating a project')
    sentence.add_argument('text')
    sentence.add_argument('--target-language', default='zh-CN', type=language_tag, help='Target language tag, e.g. en, fr, ja (default: zh-CN)')
    sentence.add_argument('--kind', choices=['chat'], default='chat')
    sentence.add_argument('--url')
    sentence.add_argument('--model', dest='model_name')
    sentence.add_argument('--timeout', type=float, default=360)
    sentence.add_argument('--json', action='store_true', help='Emit a JSON object instead of plain text')
    init=sub.add_parser('init',help='Create a project from a PDF, EPUB or Markdown; source remains at its original path')
    init.add_argument('source');init.add_argument('--project',required=True);init.add_argument('--title');init.add_argument('--target-language',default='zh-CN',type=language_tag,help='Target language tag, e.g. en, fr, ja (default: zh-CN)')
    for name in ['prepare','translate','build','audit','status','import-cache','export-pdf']:
        command=sub.add_parser(name);command.add_argument('config')
        if name in {'build','audit','export-pdf'}:command.add_argument('--preview',action='store_true')
        if name=='translate':command.add_argument('--limit',type=int)
        if name=='import-cache':command.add_argument('--from',dest='origin',required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=='text':
            from .translation import translate_text
            cfg = dict(kind=args.kind, timeout=args.timeout)
            if args.url: cfg['url'] = args.url
            if args.model_name: cfg['name'] = args.model_name
            if args.timeout <= 0: raise ValueError('timeout must be positive')
            translated = translate_text(args.text, cfg, args.target_language)
            print(json.dumps({'translation': translated}, ensure_ascii=False) if args.json else translated)
            return 0
        if args.command=='init':
            source=Path(args.source).resolve()
            if not source.is_file():raise ValueError(f'Source does not exist: {source}')
            fmt=source.suffix.lower().lstrip('.')
            fmt = 'markdown' if fmt in {'md', 'markdown'} else fmt
            if fmt not in {'pdf','epub','markdown'}:raise ValueError('Source must be .pdf, .epub, .md or .markdown')
            root=Path(args.project).resolve();root.mkdir(parents=True,exist_ok=True)
            path=root/'project.json'
            if path.exists():raise ValueError(f'Project already exists: {path}')
            template=read_json(Path(__file__).resolve().parent/'templates'/f'{fmt}.json')
            template.update(source=str(source), target_language=args.target_language,
                            title=args.title or source.stem+' · '+language_name(args.target_language)+' Translation')
            write_json(path,template);result=dict(config=str(path),format=fmt)
        else:
            project=Project(args.config);fmt=adapter(project)
            if args.command=='prepare':
                result=fmt.prepare(project);result={k:v for k,v in result.items() if k in {'schema','format','source','source_sha256','needs_ocr','opf'}}
                result.update(status(project))
            elif args.command=='status':result=status(project)
            elif args.command=='translate':result=translate(project,args.limit)
            elif args.command=='build':result=fmt.build(project,args.preview)
            elif args.command=='audit':result=fmt.audit(project,args.preview)
            elif args.command=='import-cache':result=import_cache(project,Path(args.origin).resolve())
            elif args.command=='export-pdf':
                if project.format!='epub':raise ValueError('PDF projects use build directly')
                import os,subprocess
                source=project.output/('preview.epub' if args.preview else 'translated.epub')
                if not source.exists():raise ValueError('Run build first')
                target=source.with_suffix('.pdf')
                subprocess.run([os.environ.get('CALIBRE_BIN','/Applications/calibre.app/Contents/MacOS/ebook-convert'),str(source),str(target),'--paper-size','a4','--pdf-default-font-size','15','--pdf-mono-font-size','11','--pdf-serif-family',font_family(project.target_language).split(',')[0].strip(chr(34)),'--pdf-sans-family','sans-serif','--pdf-mono-family','monospace','--pdf-page-margin-left','48','--pdf-page-margin-right','48','--pdf-page-margin-top','48','--pdf-page-margin-bottom','48','--pdf-page-numbers','--chapter-mark','none'],check=True)
                result=dict(output=str(target),note='Render and visually inspect PDF before delivery')
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result.get('issues') or result.get('errors') or result.get('invalid'):return 2
        if args.command=='translate' and args.limit is None and not result['complete']:return 2
        return 0
    except Exception as exc:
        print(f'Error: {exc}',file=sys.stderr);return 2


def import_cache(project,origin):
    """Import matching source-text caches only. Never overwrite a current/reviewed translation."""
    tasks={t['key']:t for t in project.manifest()['tasks']};available={};skipped=[]
    if (origin/'pages.json').exists():
        for page,text in read_json(origin/'pages.json').items():
            path=origin/f'{int(page):03}.txt'
            if path.exists() and text.strip():available[task(text)['key']]=dict(source=text,translation=path.read_text())
    else:
        directory=origin/'cache' if (origin/'cache').is_dir() else origin
        for path in directory.glob('*.json'):
            try:
                data=read_json(path)
                if isinstance(data,dict) and isinstance(data.get('source'),str):available[task(data['source'])['key']]=data
            except (ValueError,OSError):skipped.append(str(path))
    count=0
    for key,t in tasks.items():
        if project.cached(t) is not None or key not in available:continue
        data=available[key]
        if language_tag(data.get('target_language','zh-CN')) != project.target_language:
            skipped.append(dict(key=key,error='Cache target language mismatch'));continue
        try:validate(t['text'],data.get('translation'))
        except ValueError as exc:skipped.append(dict(key=key,error=str(exc)));continue
        write_json(project.cache/(key+'.json'),data);count+=1
    result=dict(imported=count,skipped=skipped,**status(project))
    write_json(project.work/'import-report.json',result)
    return result


if __name__=='__main__':sys.exit(main())
