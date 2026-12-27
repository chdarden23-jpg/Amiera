"""Scoped journaling presentation and owner-authorized reply playback removal."""
import json
from pathlib import Path
from hashlib import sha256
from shutil import copyfile


def _remove_unapproved_reply_playback(root, source):
    """Remove the visible Listen feature and browser TTS from Interactive Journaling.

    Saved voice preferences and backend provider code are preserved, so this
    does not overwrite member data or affect breathing, hypnosis or sleep audio.
    """
    marker = 'data-aneira-reply-playback="off"'
    if marker in source:
        return source
    js_path = root / 'interactive_journal.js'
    js = js_path.read_text(encoding='utf-8')

    def cut_between(text, start, end, replacement=""):
        if text.count(start) != 1:
            raise RuntimeError("Journal voice removal anchor changed: " + start[:80])
        a = text.index(start)
        b = text.index(end, a + len(start))
        return text[:a] + replacement + text[b:]

    # Keep the conversation preferences and all non-audio functionality.
    js = cut_between(js, 'let voiceEnabled=false;', 'function persistFreestylePrefs(change){', 'let freestylePrefs={};\n')
    js = cut_between(js, 'function rankedVoices(){', 'async function loadFreestylePrefs(){', 'function stopSpeech(){}\n')
    js = cut_between(js, "  try{const capability=await api('/api/interactive-journaling/freestyle/voice-capabilities');", '\n}\nasync function openMemoryReview(){')
    js = cut_between(js, 'function updateVoiceSourceUI(){', 'function showDelete(id){')
    js = cut_between(js, "      if(t.role!=='member'&&(voiceSupported()||neuralAvailable)){", '      content.append(meta);')
    js = cut_between(js, '  if(voiceSupported()){\n    window.speechSynthesis.addEventListener', "  $('freestyle-style').onchange")
    js = cut_between(js, "  $('freestyle-voice').onchange=e=>{", "  $('portrait-open').onclick")
    if 'speechSynthesis' in js or 'freestyle-listen' in js or 'listenTo(' in js:
        raise RuntimeError("Unapproved journal reply playback survived")

    start='        <div class="freestyle-voice-control">'
    end='      </div>\n      </details>'
    source=cut_between(source,start,end)
    source=source.replace('<body', '<body '+marker,1)
    js_path.write_text(js,encoding='utf-8')
    return source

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
    source=_remove_unapproved_reply_playback(root,source)
    if source!=html.read_text():
        html.write_text(source)
