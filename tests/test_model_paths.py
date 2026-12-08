"""Shared-store configuration must work outside the author's folder layout."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from benchmark import config


class ModelPathTests(unittest.TestCase):
    def test_home_and_explicit_models_directory_precedence(self):
        with patch.dict(os.environ, {'LLAMA_HOME': '/tmp/booktranslate-shared'}, clear=True):
            self.assertEqual(config.resolve_gguf('model.gguf'),
                             Path('/tmp/booktranslate-shared/models/model.gguf'))
            os.environ['LLAMA_MODELS_DIR'] = '/tmp/booktranslate-weights'
            self.assertEqual(config.resolve_gguf('model.gguf'),
                             Path('/tmp/booktranslate-weights/model.gguf'))
            self.assertEqual(config.resolve_gguf('/tmp/absolute.gguf'),
                             Path('/tmp/absolute.gguf'))
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(config.models_dir(), config.DEFAULT_MODELS_DIR)
