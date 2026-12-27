"""Native member Sessions Hub and Freestyle visual layer only."""
from pathlib import Path
from hashlib import sha256
from shutil import copyfile

def install_journal_focus(root):
    root=Path(root)
    here=Path(__file__).resolve().parent
    html=root/'interactive_journal.html'
    source=html.read_text()
    marker='id="aneira-journal-focus"'
    if marker in source:return
    target=root/'static/journal-focus'
    target.mkdir(parents=True,exist_ok=True)
    for filename in ('journal_focus.css','journal_focus.js'):
        copyfile(here/filename,target/filename)
    version=sha256((here/'journal_focus.css').read_bytes()+(here/'journal_focus.js').read_bytes()).hexdigest()[:12]
    link=f'<link rel="stylesheet" {marker} href="/static/journal-focus/journal_focus.css?v={version}"><script defer src="/static/journal-focus/journal_focus.js?v={version}"></script>'
    if source.count('</head>')!=1:raise RuntimeError('Journal focus template changed')
    html.write_text(source.replace('</head>',link+'\n</head>',1))
