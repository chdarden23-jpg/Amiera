"""Read the sanitized runtime ZIP in verified sequential binary parts."""
from pathlib import Path
from hashlib import sha256
PARTS = [('part-01.bin', 10124937, '8addded3cd58e099f417d4e7a52868e2229cc1e8ae728109e56b5e3b58bcd219'), ('part-02.bin', 10124937, 'e8fb66751c1fa6f3bffa2412ab8c88a5aa1aee093e67fac1e68a86b341124c26'), ('part-03.bin', 10124936, '6ddc766cc064a337e20daaa965a9ed4bbbf40457878a113dbfe2f60cecb79e19')]
def write_runtime_archive(destination):
    root=Path(__file__).resolve().parent/"runtime_payload"
    for name,size,digest in PARTS:
        path=root/name
        h=sha256()
        count=0
        with path.open("rb") as source:
            while chunk:=source.read(65536):
                count+=len(chunk);h.update(chunk);destination.write(chunk)
        if count!=size or h.hexdigest()!=digest:
            raise RuntimeError("Runtime archive part integrity mismatch: "+name)
