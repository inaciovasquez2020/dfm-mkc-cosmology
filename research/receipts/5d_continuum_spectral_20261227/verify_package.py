import ast
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
expected = {}

for line in (root/"SHA256SUMS").read_text().splitlines():
    sha, name = line.split("  ", 1)
    path = root/name
    assert root in path.resolve().parents
    assert name not in expected
    assert not path.is_symlink()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
    expected[name] = sha

actual = {
    p.relative_to(root).as_posix()
    for p in root.rglob("*")
    if p.is_file() and p != root/"SHA256SUMS"
}

assert actual == set(expected)

for path in root.rglob("*.py"):
    ast.parse(path.read_text())

status = json.loads((root/"STATUS.json").read_text())

assert status["archived_reproduced_certificates"] == 18
assert status["spectral_instability"] == "CONDITIONAL"
assert status["physical_action_completeness"] == "OPEN"
assert status["lean_verification"] == "NOT_RUN"

print("PACKAGE_INTEGRITY := PASS")
print("EVIDENCE_CLASSIFICATION := PASS")
print("ARCHIVED_REPRODUCED_CERTIFICATES := 18")
