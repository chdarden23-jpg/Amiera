import ast
import base64
import hashlib
import io
from pathlib import Path
import tarfile

path = Path("aneira_golden_vault_payload.txt")
raw = base64.b64decode(path.read_text(encoding="ascii").strip(), validate=True)
engine = Path(".reality-check-v3-stage/reality_check_engine.py").read_bytes()
assert hashlib.sha256(engine).hexdigest() == "d415b17e3f91bb137f507c3e3c00464eef029b973b88eb0e5fcefe9bc0775da2"
name = "aneira_golden_vault/intelligence.py"
engine_name = "aneira_golden_vault/reality_check_engine.py"
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as old:
    members = old.getmembers()
    assert not any(m.name == engine_name for m in members)
    source_bytes = old.extractfile(name).read()
    source = source_bytes.decode("utf-8")
    tree = ast.parse(source)
    llm = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "LLM")
    method = next(n for n in llm.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "emotion_logic")
    start = method.body[0].lineno - 1
    end = method.end_lineno
    lines = source.splitlines(keepends=True)
    indent = " " * method.body[0].col_offset
    new_body = [
        'engine = RealityCheckEngine(',
        '    api_key=getattr(self, "key", None) or getattr(self, "_key", None),',
        '    model=getattr(self, "model", None) or getattr(self, "_model", None),',
        '    transport=getattr(self, "transport", None) or getattr(self, "_transport", None),',
        '    unavailable_exc=IntelligenceUnavailable,',
        ')',
        'return await engine.analyze(trigger=trigger, time_of_day=time_of_day)',
    ]
    patched = "".join(lines[:start] + [indent + line + "\n" for line in new_body] + lines[end:])
    assert patched.count("import httpx\n") == 1
    patched = patched.replace("import httpx\n", "import httpx\nfrom .reality_check_engine import RealityCheckEngine\n", 1)
    compile(patched, name, "exec")
    compile(engine, engine_name, "exec")
    new_tree = ast.parse(patched)
    new_llm = next(n for n in new_tree.body if isinstance(n, ast.ClassDef) and n.name == "LLM")
    for a,b in zip(llm.body,new_llm.body,strict=True):
        if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef)) and a.name == "emotion_logic":
            assert ast.dump(a.args) == ast.dump(b.args)
            continue
        assert ast.dump(a) == ast.dump(b)
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:xz", format=tarfile.PAX_FORMAT) as new:
        for m in members:
            if m.name == name:
                data = patched.encode("utf-8")
                m.size = len(data)
                new.addfile(m, io.BytesIO(data))
            elif m.isfile():
                new.addfile(m, old.extractfile(m))
            else:
                new.addfile(m)
        info = tarfile.TarInfo(engine_name)
        info.size = len(engine)
        info.mode = 0o644
        new.addfile(info, io.BytesIO(engine))
new_raw = out.getvalue()
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as before, tarfile.open(fileobj=io.BytesIO(new_raw), mode="r:xz") as after:
    assert set(after.getnames()) == set(before.getnames()) | {engine_name}
    for m in before.getmembers():
        if m.isfile() and m.name != name:
            assert before.extractfile(m.name).read() == after.extractfile(m.name).read(), m.name
    assert after.extractfile(engine_name).read() == engine
    print("VERIFIED_ARCHIVE_ONLY_INTELLIGENCE_AND_NEW_ENGINE", flush=True)
encoded = base64.b64encode(new_raw).decode("ascii")
path.write_text(encoded + "\n", encoding="ascii")
print("PACKED_SHA256=" + hashlib.sha256(path.read_bytes()).hexdigest())
print("PACKED_LENGTH=" + str(len(encoded)))
