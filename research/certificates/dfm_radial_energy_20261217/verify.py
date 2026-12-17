"""Replay the Mac certificate and check each theorem's kernel dependencies."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / "FinalAudit.lean"
if hashlib.sha256(source.read_bytes()).hexdigest() != "ec3e04eda976877d04ab9903294ebada3b088195cb8259953a4a2ecb6e872c09":
    raise SystemExit("Certificate checksum mismatch")
manifest = json.loads((root / "lake-manifest.json").read_text())
for package in manifest["packages"]:
    directory = root / ".lake" / "packages" / package["name"]
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory, text=True).strip()
    if rev != package["rev"] or (package["name"] == "mathlib" and rev != "05c4d64fa23b17a64c9ad4c53778102319544ac6"):
        raise SystemExit("Dependency mismatch " + package["name"])
version = subprocess.check_output(["lake", "env", "lean", "--version"], cwd=root, text=True)
print(version, flush=True)
if "714601baf118" not in version or "4.30.0-rc1" not in version:
    raise SystemExit("Lean version mismatch")
def audit(source, count):
    names = re.findall(r"^theorem (\w+)", source.read_text(), re.M)
    if len(set(names)) != count:
        raise SystemExit("Unexpected theorem inventory")
    result = subprocess.run(["lake", "env", "lean", "-j2", source.name], cwd=root,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout)
    result.check_returncode()
    if "sorryAx" in result.stdout or "declaration uses" in result.stdout:
        raise SystemExit("Incomplete declaration")
    for name in names:
        pattern = rf"'DFMMKC\.{name}'\s+depends on axioms:\s*\[([^\]]*)\]"
        matches = re.findall(pattern, result.stdout)
        if len(matches) != 1 or set(map(str.strip, matches[0].split(","))) - {
            "propext", "Classical.choice", "Quot.sound"
        }:
            raise SystemExit("Failed axiom audit " + name)
    print(f"PASS {count}/{count} axiom audits for {source.name}", flush=True)


audit(source, 11)
subprocess.run(["lake", "build", "FinalAudit"], cwd=root, check=True)
audit(root / "RadialCorollaries.lean", 2)
