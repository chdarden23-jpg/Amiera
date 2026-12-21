"""Install a phone navigator on the existing Emotion-Led Interactives."""
from pathlib import Path
from hashlib import sha256

def install_emotions_mobile(root):
    runtime = Path(root) / 'emotions'
    assets = Path(__file__).with_name('dv_emotional_mobile')
    index = runtime / 'index.html'
    markup = index.read_text(encoding='utf-8')
    if '/emotions/phone-layout.js' in markup:
        return
    if markup.count('</head>') != 1 or 'data-aneira-layout="emotions-index"' not in markup:
        raise RuntimeError('Unexpected Emotion-Led Interactives source')
    includes = []
    for name, tag in (('phone-layout.css', '<link rel="stylesheet" href="{url}">'),
                      ('phone-layout.js', '<script defer src="{url}"></script>')):
        data = (assets / name).read_bytes()
        (runtime / name).write_bytes(data)
        includes.append(tag.format(url=f'/emotions/{name}?v={sha256(data).hexdigest()[:12]}'))
    index.write_text(markup.replace('</head>', ''.join(includes) + '</head>', 1), encoding='utf-8')
