"""Scoped native presentation of Sessions Hub, Guided and Gratitude only."""
import json
from pathlib import Path
from hashlib import sha256
from shutil import copyfile

def install_sessions_native(root):
    root=Path(root);here=Path(__file__).resolve().parent
    html=root/'interactive_journal.html';source=html.read_text()
    marker='id="aneira-sessions-native"'
    if source.count('id="aneira-journal-focus"')!=1 or source.count('</head>')!=1:
        raise RuntimeError('Sessions presentation contract changed')
    target=root/'static/sessions-native';target.mkdir(parents=True,exist_ok=True)
    if marker not in source:
        for filename in ('sessions_native.css','sessions_native.js'):
            copyfile(here/filename,target/filename)
        version=sha256((here/'sessions_native.css').read_bytes()+(here/'sessions_native.js').read_bytes()).hexdigest()[:12]
        link=f'<link rel="stylesheet" {marker} href="/static/sessions-native/sessions_native.css?v={version}"><script defer src="/static/sessions-native/sessions_native.js?v={version}"></script>'
        source=source.replace('</head>',link+'\n</head>',1)
    zen_marker='id="aneira-sessions-zen"'
    if zen_marker not in source:
        assets=here/'sessions_zen'
        manifest=json.loads((assets/'manifest.json').read_text())
        music=assets/'zen-reflection.mp3'
        music_hash=sha256(music.read_bytes()).hexdigest()
        if music_hash!=manifest['sha256']:
            raise RuntimeError('Original Zen music asset hash mismatch')
        for filename in ('zen.js','zen-reflection.mp3'):
            copyfile(assets/filename,target/filename)
        version=sha256((assets/'zen.js').read_bytes()+music_hash.encode()).hexdigest()[:12]
        script=f'<script defer {zen_marker} src="/static/sessions-native/zen.js?v={version}" data-audio-src="/static/sessions-native/zen-reflection.mp3?v={music_hash[:12]}"></script>'
        source=source.replace('</head>',script+'\n</head>',1)
    if source!=html.read_text():
        html.write_text(source)
