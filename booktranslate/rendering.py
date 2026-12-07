"""External PDF rendering integration."""
import os

def render_pdf(html_file, target, chrome=None):
    import subprocess
    import tempfile
    chrome = chrome or os.environ.get('CHROME_BIN', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    with tempfile.TemporaryDirectory(prefix='booktranslate-chrome-') as profile:
        subprocess.run([chrome, '--headless', '--disable-gpu', '--no-pdf-header-footer',
                        '--user-data-dir='+profile, '--print-to-pdf='+str(target.resolve()),
                        html_file.resolve().as_uri()], check=True, capture_output=True, timeout=180)
    if not target.is_file():
        raise ValueError('Chrome did not produce a PDF')
