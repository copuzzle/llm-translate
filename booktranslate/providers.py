"""HTTP model adapters selected by explicit configuration, without format dependencies."""
import json
import os
import urllib.request


class HTTPTranslator:
    def __init__(self, config):
        self.config = config
        self.kind = config.get('kind', 'completion' if config.get('url', '').rstrip('/').endswith('/completion') else 'chat')
        if self.kind not in {'completion', 'chat'}:
            raise ValueError('model.kind must be completion or chat')
        default = ('http://127.0.0.1:18265/completion' if self.kind == 'completion'
                   else 'http://127.0.0.1:18266/v1/chat/completions')
        self.url = os.environ.get('TRANSLATE_URL', config.get('url', default))

    def complete(self, instruction, text):
        cfg = self.config
        params = dict(temperature=cfg.get('temperature', 0.7 if self.kind == 'chat' else 0.15), top_p=cfg.get('top_p', 0.6 if self.kind == 'chat' else 0.75))
        if self.kind == 'completion':
            body = dict(prompt='<｜hy_User｜>'+instruction+'\n\n'+text+'<｜hy_Assistant｜>',
                        n_predict=cfg.get('max_tokens', 2500), top_k=20,
                        repeat_penalty=1.05, cache_prompt=True, **params)
        else:
            body = dict(model=cfg.get('name', 'hy-mt3-7b'),
                        messages=[dict(role='user', content=instruction+'\n\n'+text)],
                        max_tokens=cfg.get('max_tokens', 2500), **params)
        headers = {'Content-Type': 'application/json'}
        token = os.environ.get(cfg.get('api_key_env', 'TRANSLATE_API_KEY'))
        if token:
            headers['Authorization'] = 'Bearer '+token
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=cfg.get('timeout', 360)) as response:
            data = json.load(response)
        if self.kind == 'completion':
            if data.get('stopped_limit'):
                raise ValueError('Model output truncated')
            return data
        choice = data['choices'][0]
        if choice.get('finish_reason') != 'stop':
            raise ValueError('Model output incomplete: '+str(choice.get('finish_reason')))
        return {'content': choice['message']['content']}
