"""Scoped native presentation of Sessions Hub, Guided and Gratitude only."""
from pathlib import Path
from hashlib import sha256
from shutil import copyfile

def install_sessions_native(root):
    root=Path(root);here=Path(__file__).resolve().parent
    html=root/'interactive_journal.html';source=html.read_text()
    marker='id="aneira-sessions-native"'
    if marker in source:return
    if source.count('id="aneira-journal-focus"')!=1 or source.count('</head>')!=1:
        raise RuntimeError('Sessions presentation contract changed')
    target=root/'static/sessions-native';target.mkdir(parents=True,exist_ok=True)
    for filename in ('sessions_native.css','sessions_native.js'):
        copyfile(here/filename,target/filename)
    version=sha256((here/'sessions_native.css').read_bytes()+(here/'sessions_native.js').read_bytes()).hexdigest()[:12]
    link=f'<link rel="stylesheet" {marker} href="/static/sessions-native/sessions_native.css?v={version}"><script defer src="/static/sessions-native/sessions_native.js?v={version}"></script>'
    html.write_text(source.replace('</head>',link+'\n</head>',1))
