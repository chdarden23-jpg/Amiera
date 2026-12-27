#!/usr/bin/env python3
"""Install ANEIRA AAI into an existing local checkout of chdarden23-jpg/Amiera.

Defaults to read-only validation. `--apply` makes only the documented goal-page
edits and adds the aneira_aai package. No migrations or deployment actions.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil
import tempfile

HERE = Path(__file__).resolve().parent


class InstallationError(RuntimeError):
    pass


def exactly_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise InstallationError(f"Anchor changed for {label}: expected once, found {count}")
    return text.replace(old, new, 1)


def patch_goal_tracker(source: str) -> str:
    if "from aneira_aai.bridge import install_achievement_intelligence" in source:
        raise InstallationError("AAI is already installed; refusing a partial reinstallation")
    source = exactly_once(
        source,
        "if asset not in ('tracker.css','tracker.js'):raise HTTPException(404)",
        "if asset not in ('tracker.css','tracker.js','aai.css','aai.js'):raise HTTPException(404)",
        "Goal Tracker approved assets",
    )
    source = exactly_once(
        source,
        "    @router.get('/goals/{asset}',include_in_schema=False)",
        "    @router.get('/goals/approved-art/{asset}',include_in_schema=False)\n"
        "    def original_routines_art(asset:str,req:Request):\n"
        "        member(req)\n"
        "        if asset not in ('banner','footer','lotus','manage','template','history'):\n"
        "            raise HTTPException(404)\n"
        "        from fastapi.responses import Response\n"
        "        from aneira_aai.art import approved_routines_art\n"
        "        return Response(approved_routines_art(asset),media_type='image/webp')\n"
        "\n    @router.get('/goals/{asset}',include_in_schema=False)",
        "Reuse original approved Routines banner, lotus and footer",
    )
    source = exactly_once(
        source,
        "    owners,old=target[0]",
        "    from aneira_aai.bridge import install_achievement_intelligence\n"
        "    install_achievement_intelligence(router, storage, member, protect, record)\n"
        "\n    owners,old=target[0]",
        "Goal Tracker route installer",
    )
    # Keep the three visible focused actions; do not silently demote a fourth
    # explicitly activated goal to a different status/tab.
    source = exactly_once(
        source,
        "            if g.status==GoalStatus.ACTIVE and g.goal_id not in {c.goal_id for c in cards}:\n"
        "                # Existing active records remain editable in the drawer, without rewriting their saved status.\n"
        "                section='someday'\n"
        "            else:section=g.status.value",
        "            section='someday' if raw.get('status')=='paused' else g.status.value",
        "Non-destructive active-goal visibility",
    )
    source = exactly_once(
        source,
        "'status':('paused' if p.status=='paused' else state.status.value)",
        "'status':(p.status.value if isinstance(p.status,GoalStatus) else p.status)",
        "Honor explicitly selected status; no forced three-goal demotion",
    )
    return source


def patch_goal_html(source: str) -> str:
    if 'id="aai-intelligence"' in source:
        raise InstallationError("AAI HTML already present")
    source = exactly_once(source,
        '<link rel="stylesheet" href="/goals/tracker.css">',
        '<link rel="stylesheet" href="/goals/tracker.css">'
        '<link rel="stylesheet" href="/goals/aai.css">',
        'Approved Goals stylesheet order')
    source = exactly_once(source,
        '<script src="/goals/tracker.js" defer></script>',
        '<script src="/goals/tracker.js" defer></script>'
        '<script src="/goals/aai.js" defer></script>',
        'Same-origin CSP-compliant scripts')
    source = exactly_once(source, '<body><main>',
        '<body class="aai-match"><div class="aai-approved-banner" aria-label="ANEIRA Daily Tools">'
        '<a href="/dashboard/" class="aai-home-button">Home</a></div><main>',
        'Original ANEIRA Daily Routines header without new art')

    source = exactly_once(source,
        '<h1>My Goals &amp; Progress</h1>',
        '<h1>My Goals &amp; Progress</h1>'
        '<section class="aai-progress-hero" aria-label="Your goal progress">'
        '<img src="/goals/approved-art/lotus" alt="" class="aai-original-lotus">'
        '<div class="aai-progress-copy"><h2>Today\'s Achievement</h2>'
        '<p id="aai-total-progress" aria-live="polite">Your goals, routines &amp; daily check-in</p>'
        '<div class="aai-progress-track"><div id="aai-progress-fill"></div></div></div></section>'
        '<nav class="aai-integrated-navigation" aria-label="Integrated daily tools">'
        '<a href="/dashboard/" data-aai-tool="routines">Daily Routines</a>'
        '<a href="/dashboard/" data-aai-tool="checkin">Daily Check-In</a></nav>',
        'Existing Goals heading; approved progress and integrated navigation')
    source = exactly_once(source,
        '<section id="goals" aria-label="Your goals"></section>',
        '<section id="aai-today" aria-label="Today\'s priority actions"></section>'
        '<section id="goals" aria-label="Your goals"></section>'
        '<details class="panel" id="aai-intelligence">'
        '<summary>Achievement Intelligence</summary>'
        '<p id="aai-message" role="status" aria-live="polite"></p>'
        '<div id="aai-content"></div></details>',
        'Existing goal page with progressive achievement controls')
    source = exactly_once(source, '</body></html>',
        '<div class="aai-approved-footer" aria-hidden="true"></div></body></html>',
        'Original ANEIRA Routines footer artwork')
    return source


def build_changes(repository: Path) -> dict[Path, bytes]:
    main = repository / 'aneira_goal_tracker_live.py'
    html = repository / 'goal_program' / 'index.html'
    needed = [main, html,
              repository / 'goal_program' / 'tracker.css',
              repository / 'goal_program' / 'tracker.js',
              repository / 'aneira_goal_engine' / 'engine.py',
              repository / 'aneira_routines_luxe.css',
              repository / 'aneira_routines_design_assets.base64.txt',
              repository / 'static' / 'checkin-master' / 'approved.css']
    absent = [str(p.relative_to(repository)) for p in needed if not p.is_file()]
    if absent:
        raise InstallationError('ANEIRA existing source contract missing: ' + ', '.join(absent))
    existing = [repository / 'aneira_aai' / 'core.py',
                repository / 'aneira_aai' / 'bridge.py',
                repository / 'aneira_aai' / 'art.py',
                repository / 'goal_program' / 'aai.css',
                repository / 'goal_program' / 'aai.js']
    if any(p.exists() for p in existing):
        raise InstallationError('AAI files already exist. Inspect or update deliberately; never overwrite silently.')
    updates = {
        main: patch_goal_tracker(main.read_text(encoding='utf-8')).encode('utf-8'),
        html: patch_goal_html(html.read_text(encoding='utf-8')).encode('utf-8'),
    }
    for rel in ('aneira_aai/__init__.py', 'aneira_aai/core.py', 'aneira_aai/bridge.py', 'aneira_aai/art.py',
                'goal_program/aai.css', 'goal_program/aai.js'):
        updates[repository / rel] = (HERE / rel).read_bytes()
    return updates


def install(repository: Path, apply: bool, backup_dir: Path | None) -> dict:
    repository = repository.resolve()
    updates = build_changes(repository)
    changed = [str(p.relative_to(repository)) for p in updates]
    if not apply:
        return {'status': 'validated_read_only', 'changed_files_if_applied': changed}
    if backup_dir is None:
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        backup_dir = repository.parent / f'.aneira-aai-backup-{stamp}'
    backup_dir = backup_dir.resolve()
    if backup_dir == repository or repository in backup_dir.parents:
        raise InstallationError('Backups must live outside the repository')
    backup_dir.mkdir(parents=True, exist_ok=False)
    original: dict[Path, bytes | None] = {}
    for dest in updates:
        original[dest] = dest.read_bytes() if dest.exists() else None
        if original[dest] is not None:
            saved = backup_dir / dest.relative_to(repository)
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(original[dest])
    updated: list[Path] = []
    try:
        for dest, data in updates.items():
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Same-directory temporary files preserve atomic rename on one filesystem.
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
                temp.write(data)
                temp_path = Path(temp.name)
            try:
                temp_path.replace(dest)
            finally:
                temp_path.unlink(missing_ok=True)
            updated.append(dest)
    except Exception:
        for dest in reversed(updated):
            value = original[dest]
            if value is None:
                dest.unlink(missing_ok=True)
            else:
                dest.write_bytes(value)
        raise
    return {'status': 'installed_to_local_checkout', 'changed_files': changed,
            'backup_directory': str(backup_dir), 'deployed': False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repository', type=Path, help='Local ANEIRA repo checkout')
    ap.add_argument('--apply', action='store_true', help='Apply validated changes to the local checkout; publication is a separate ordinary release step')
    ap.add_argument('--backup-dir', type=Path, default=None)
    args = ap.parse_args()
    import json
    print(json.dumps(install(args.repository, args.apply, args.backup_dir), indent=2))


if __name__ == '__main__':
    main()
