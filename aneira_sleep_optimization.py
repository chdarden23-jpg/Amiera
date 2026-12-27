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
    from aneira_shared_sleep_audio import install_aneira_new_audio
    install_aneira_new_audio(root)
    for target, candidate in pending:
        temp = target.with_name(target.name + '.sleep-opt-tmp')
        temp.write_bytes(candidate)
        temp.replace(target)
