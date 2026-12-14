#!/usr/bin/env python3
"""Read-only source inventory for ANEIRA Repair #3 (preview branch only).
Never reads member records or connects to production.
"""
import ast
import base64
import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "repair3" / "evidence"
SOURCE = EVIDENCE / "source"
EVIDENCE.mkdir(parents=True, exist_ok=True)

def literal(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for item in tree.body:
        if isinstance(item, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == name for t in item.targets):
                return ast.literal_eval(item.value)
    raise ValueError(f"Expected base85 payload {name} missing from {path}")

def inspect():
    first = literal(ROOT / "aneira_embedded_bundle.py", "PAYLOAD_PART_ONE")
    second = literal(ROOT / "aneira_assets.py", "PAYLOAD_PART_TWO")
    match = re.compile(r"(daily[_-]?check|check[_-]?in|checkin|pattern|dashboard/router|dashboard/index|affirmation|toolbox/reflection|^storage\.py$|^membership\.py$|dashboard/grief_hub\.py|dashboard/toolbox\.py|interactive_journal_routes\.py|dashboard/member_home\.(css|js))", re.I)
    evidence_paths = []
    source_matches = []
    with tempfile.TemporaryFile("w+b") as handle:
        for segment in (first, second):
            for start in range(0, len(segment), 65535):
                handle.write(base64.b85decode(segment[start:start + 65535]))
        handle.seek(0)
        with zipfile.ZipFile(handle) as archive:
            names = sorted(archive.namelist())
            for entry in names:
                if entry.endswith("/") or not entry.endswith((".py", ".html", ".js", ".css")):
                    continue
                if ".." in Path(entry).parts or entry.startswith("/"):
                    raise ValueError("Unsafe archive path")
                info = archive.getinfo(entry)
                if info.file_size > 400000:
                    continue
                data = archive.read(entry)
                content = data.decode("utf-8", errors="replace")
                is_match = bool(match.search(entry))
                if "checkin" in content.lower() or "check-in" in content.lower():
                    hits = []
                    for index, line in enumerate(content.splitlines(), 1):
                        if re.search(r"check.?in|daily_check|checkin", line, re.I):
                            hits.append({"line":index, "excerpt":line[:400]})
                    source_matches.append({"path":entry, "count":len(hits), "lines":hits[:28]})
                if is_match:
                    p = SOURCE / entry
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(data)
                    evidence_paths.append({"path":entry,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
            report={
                "source": "ANEIRA embedded asset ZIP on aneira-postgres-migration",
                "archive_files": len(names),
                "extracted_source_paths": evidence_paths,
                "checkin_references": source_matches,
                "main_wrapper_sha256": hashlib.sha256((ROOT/"main.py").read_bytes()).hexdigest()
            }
    (EVIDENCE/"inventory.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Extracted source files:",len(evidence_paths))
    print("Check-in references:",len(source_matches))
    print("Paths:",[p["path"] for p in evidence_paths])
    print("Candidates:",[(x["path"],x["count"]) for x in source_matches[:45]])

if __name__=="__main__":
    inspect()
