"""Bounded Sleep Suite overlay; original application bundles and media remain intact."""
from pathlib import Path
import hashlib
import json

PACKAGE = Path(__file__).resolve().parent / 'sleep_optimization'
ALLOWED = frozenset({
    'sleep_suite/index.html', 'sleep_suite/router.py', 'sleep_suite/repository.py',
    'static/css/sleep_suite.css', 'static/js/sleep_suite_controller.js',
    'static/js/sleep_audio_engine.js', 'static/js/sleep_visual_engine.js',
})


def install_sleep_optimization(root: Path) -> None:
    """Apply exactly seven tested replacements before the bundled app is imported.

    Fail on source drift rather than overwriting concurrent changes. Validate all
    seven inputs and outputs before writing anything to the temporary runtime.
    """
    root = Path(root).resolve()
    manifest = json.loads((PACKAGE / 'manifest.json').read_text(encoding='utf-8'))
    if set(manifest) != ALLOWED:
        raise RuntimeError('Unexpected Sleep Suite overlay scope')
    pending = []
    for rel, expected in manifest.items():
        target = (root / rel).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise RuntimeError(f'Invalid Sleep Suite target: {rel}')
        candidate = (PACKAGE / 'overlay' / rel).read_bytes()
        digest = hashlib.sha256(candidate).hexdigest()
        if digest != expected['replacement_sha256']:
            raise RuntimeError(f'Sleep Suite replacement hash mismatch: {rel}')
        current = hashlib.sha256(target.read_bytes()).hexdigest()
        if current not in (expected['original_sha256'], digest):
            raise RuntimeError(f'Sleep Suite source drift: {rel}')
        if current != digest:
            pending.append((target, candidate))
    # Owner-approved environmental art and isolated narrated-session mixer.
    artwork = {
        'main-atlas.jpg': '4d30c2c76ae439800bee7a4efa3298454b814415b27f212ffecfee32d3aa0f3c',
        'affirmations-atlas.jpg': 'a091f2febb9580a23cd87d0ccbf11f8a25d3a56f8b5338538eb94dac8edd7d80',
    }
    art_bytes = {}
    for name, expected in artwork.items():
        payload = (PACKAGE / 'art' / name).read_bytes()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise RuntimeError(f'Sleep Suite original artwork hash mismatch: {name}')
        art_bytes[name] = payload
    adapter_name = 'spoken-session-gain-adapter.js'
    adapter_bytes = (PACKAGE / 'adapters' / adapter_name).read_bytes()
    if hashlib.sha256(adapter_bytes).hexdigest() != '75b61b1792c4a3899f7ccc65bbe571303fa895b298537401a4eaf7a310f64511':
        raise RuntimeError('Sleep Suite spoken-session gain adapter hash mismatch')
    from aneira_shared_sleep_audio import install_aneira_new_audio
    install_aneira_new_audio(root)
    (root / 'static' / 'js' / adapter_name).write_bytes(adapter_bytes)
    art_target = root / 'static' / 'sleep-art'
    art_target.mkdir(parents=True, exist_ok=True)
    for name, payload in art_bytes.items():
        (art_target / name).write_bytes(payload)
    for target, candidate in pending:
        temp = target.with_name(target.name + '.sleep-opt-tmp')
        temp.write_bytes(candidate)
        temp.replace(target)
