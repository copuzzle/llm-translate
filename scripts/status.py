"""Compatibility helper: report one project, or discover supplied example configs."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from booktranslate.core import Project,status,read_json
root=Path(__file__).resolve().parents[1]
paths=[Path(p) for p in sys.argv[1:]] or [p for p in sorted((root/'examples').glob('*.json')) if read_json(p,{}).get('format') in {'pdf','epub'}]
results=[]
for path in paths:
 try:results.append(dict(config=str(path),**status(Project(path))))
 except Exception as exc:results.append(dict(config=str(path),error=str(exc)))
print(json.dumps(results,ensure_ascii=False,indent=2))
if any(r.get('error') or r.get('invalid') for r in results):sys.exit(2)
