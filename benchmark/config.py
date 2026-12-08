"""Config: load the model registry and build model-specific requests."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = json.loads((Path(__file__).parent / 'models.json').read_text())

# Weights live outside the repo, in the shared llama.cpp model store, so several
# projects can reuse one copy. Registry entries hold the original upstream
# filename only; override the location with LLAMA_MODELS_DIR.
DEFAULT_MODELS_DIR = Path.home() / 'Documents/ChatGPT/llama/models'

INSTRUCTION = ('Translate the following text into Simplified Chinese. '
               'Only output the translated result, without any additional explanation.')


def models():
    return REGISTRY['models']


def model(name):
    return REGISTRY['models'][name]


def models_dir():
    home = Path(os.environ.get('LLAMA_HOME') or DEFAULT_MODELS_DIR.parent).expanduser()
    return Path(os.environ.get('LLAMA_MODELS_DIR') or home / 'models').expanduser()


def resolve_gguf(path):
    """Absolute path for a registry entry; bare names live in the shared store."""
    p = Path(path).expanduser()
    return p if p.is_absolute() else models_dir() / p


def url(name):
    m = model(name)
    if m['kind'] == 'completion':
        return f"http://127.0.0.1:{m['port']}/completion"
    return f"http://127.0.0.1:{m['port']}/v1/chat/completions"


def build_body(name, text, overrides=None):
    """Build the request JSON body for a model, with optional param overrides."""
    m = model(name)
    params = dict(m['params'])
    if overrides:
        params.update(overrides)
    if m['kind'] == 'completion':
        prompt = ('<｜hy_User｜>' + INSTRUCTION + '\n\n' + text + '<｜hy_Assistant｜>')
        return dict(prompt=prompt, **params)
    return dict(model=name, messages=[dict(role='user', content=INSTRUCTION + '\n\n' + text)], **params)
