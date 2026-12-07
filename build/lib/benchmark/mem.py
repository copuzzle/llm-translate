"""Memory measurement for a running llama-server process.

Records, for a given port (and the model it serves):
- model file size on disk (deterministic)
- RSS / VSZ (ps)
- physical footprint + peak (vmmap -summary)

On Apple Silicon, llama.cpp mmaps the GGUF; physical footprint from vmmap is the
closest single number to "RAM actually held". Report all three so the trade-off
is visible.
"""
import json
import re
import subprocess


def pid_of_port(port):
    out = subprocess.run(['lsof', '-tiTCP:%d' % port, '-sTCP:LISTEN'],
                         capture_output=True, text=True).stdout.strip()
    return int(out.split()[0]) if out else None


def ps_mem(pid):
    rss = subprocess.run(['ps', '-o', 'rss=', '-p', str(pid)],
                         capture_output=True, text=True).stdout.strip()
    vsz = subprocess.run(['ps', '-o', 'vsz=', '-p', str(pid)],
                         capture_output=True, text=True).stdout.strip()
    return dict(rss_kb=int(rss) if rss else None, vsz_kb=int(vsz) if vsz else None)


def footprint(pid):
    out = subprocess.run(['vmmap', '-summary', str(pid)],
                         capture_output=True, text=True).stdout
    m = re.search(r'Physical footprint:\s+(\S+)', out)
    p = re.search(r'Physical footprint \(peak\):\s+(\S+)', out)
    def to_mb(x):
        if not x:
            return None
        if x.endswith('G'):
            return float(x[:-1]) * 1024
        if x.endswith('M'):
            return float(x[:-1])
        if x.endswith('K'):
            return float(x[:-1]) / 1024
        return None
    return dict(footprint_mb=to_mb(m.group(1) if m else None),
                peak_mb=to_mb(p.group(1) if p else None))


def measure(port, model_file=None, label=None):
    pid = pid_of_port(port)
    if not pid:
        return dict(port=port, error='no listener')
    rec = dict(port=port, pid=pid, label=label)
    if model_file:
        import os
        rec['model_file'] = model_file
        rec['model_file_mb'] = round(os.path.getsize(model_file) / 1e6, 1)
    rec.update(ps_mem(pid))
    rec.update(footprint(pid))
    return rec


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--model-file')
    p.add_argument('--label')
    a = p.parse_args()
    print(json.dumps(measure(a.port, a.model_file, a.label), ensure_ascii=False, indent=2))
