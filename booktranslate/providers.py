"""HTTP model adapters selected by explicit configuration, without format dependencies."""
import json
import os
import urllib.request


class HTTPTranslator:
    def __init__(self, config):
        self.config = config
        self.kind = config.get('kind', 'chat')
        if self.kind != 'chat':
            raise ValueError('model.kind must be chat; configure an OpenAI-compatible chat service')
        self.url = os.environ.get('TRANSLATE_URL', config.get(
            'url', 'http://127.0.0.1:18266/v1/chat/completions'))
        if self.url.rstrip('/').endswith('/completion'):
            raise ValueError('The completion endpoint is no longer supported; configure model.kind=chat, url and name')

    def complete(self, instruction, text):
        cfg = self.config
        body = dict(model=cfg.get('name', 'hy-mt3-7b'),
                    messages=[dict(role='user', content=instruction+'\n\n'+text)],
                    max_tokens=cfg.get('max_tokens', 2500),
                    temperature=cfg.get('temperature', 0.7), top_p=cfg.get('top_p', 0.6))
        headers = {'Content-Type': 'application/json'}
        token = os.environ.get(cfg.get('api_key_env', 'TRANSLATE_API_KEY'))
        if token:
            headers['Authorization'] = 'Bearer '+token
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=cfg.get('timeout', 360)) as response:
            data = json.load(response)
        choice = data['choices'][0]
        if choice.get('finish_reason') != 'stop':
            raise ValueError('Model output incomplete: '+str(choice.get('finish_reason')))
        return {'content': choice['message']['content']}
