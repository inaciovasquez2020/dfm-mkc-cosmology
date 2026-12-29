import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import sympy
import mpmath

assert sympy.__version__ == "1.14.0"

pkg = Path(os.environ["PKG"])
out = Path(os.environ["D"])
A = Path(os.environ["A"])
B = Path(os.environ["B"])

def authenticate(path):
    subprocess.run(
        ["shasum", "-a", "256", "-c", "SHA256SUMS"],
        cwd=path, check=True
    )

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def functions(path):
    return {
        n.name for n in ast.parse(
            (path/"verify.py").read_text()
        ).body if isinstance(n, ast.FunctionDef)
    }

def semantic(record):
    result = json.loads(json.dumps(record))
    if isinstance(result, dict):
        result.pop("ELAPSED_SECONDS", None)
        result.pop("elapsed_seconds", None)
        if isinstance(result.get("status"), dict):
            result["status"].pop("ELAPSED_SECONDS", None)
            result["status"].pop("elapsed_seconds", None)
    return result

print("=== AUTHENTICATED SCALAR DEPENDENCIES ===", flush=True)

authenticate(A)
authenticate(B)

assert {"eliminate", "assemble_full"} <= functions(A)
assert {"inertia", "background"} <= functions(B)

previous = json.loads((A/"VERIFICATION.json").read_text())

reference = next(
    c for c in previous["cases"]
    if c["metrics"] == 2
    and c["massless_weight"] == "1/5"
    and c["wave"] == "1"
)

assert all(
    key in reference for key in (
        "kinetic_matrix",
        "velocity_field_matrix",
        "field_hessian"
    )
)

print("SCALAR_ACTION_BINDING := PASS")
print("BACKGROUND_BINDING := PASS")
print("REFERENCE_MATRIX_FIXTURE := PASS")

stages = [
    "spectral",
    "gap_atom",
    "atom_enclosure",
    "inverse_moments"
]

for stage in stages:
    authenticate(pkg/stage)

inputs = out/"inputs"
inputs.mkdir()

for name, path in (
    ("A", A),
    ("B", B),
    *((stage, pkg/stage) for stage in stages)
):
    shutil.copytree(path, inputs/name)

records = []

def save(status):
    (out/"REPLAY.json").write_text(
        json.dumps({
            "status": status,
            "stages": records,
            "sympy": sympy.__version__,
            "mpmath": mpmath.__version__,
            "runtime_metadata_excluded": [
                "ELAPSED_SECONDS",
                "elapsed_seconds"
            ],
            "physical_action_completeness": "OPEN",
            "spectral_instability": "CONDITIONAL",
            "merge_gate": "CLOSED"
        }, indent=2) + "\n"
    )

def replay(stage, name, bindings):
    work = out/name
    work.mkdir()

    original = inputs/stage
    source = work/"verify.py"

    shutil.copy2(original/"verify.py", source)

    expected = json.loads(
        (original/"VERIFICATION.json").read_text()
    )

    env = os.environ.copy()
    env.update({
        "R": str(work),
        "A": str(inputs/"A"),
        "B": str(inputs/"B"),
        **bindings
    })

    print("\n=== REPLAY", name, "===", flush=True)

    log = work/"replay.log"

    try:
        with log.open("w") as fp:
            run = subprocess.run(
                [sys.executable, "-u", str(source)],
                cwd=work,
                env=env,
                stdout=fp,
                stderr=subprocess.STDOUT,
                timeout=900
            )
    except subprocess.TimeoutExpired:
        print("RESOURCE_GUARD := INCOMPLETE")
        raise

    print(log.read_text()[-10000:], flush=True)

    if run.returncode in (124, -9):
        raise RuntimeError("RESOURCE_GUARD_INCOMPLETE")

    if run.returncode != 0:
        return False

    result = work/"VERIFICATION.json"

    if not result.is_file():
        return False

    actual = json.loads(result.read_text())

    if semantic(actual) != semantic(expected):
        print("CERTIFICATE_COMPARISON := DIFFERENT")
        return False

    print("MATHEMATICAL_CERTIFICATE_REPLAY := PASS")

    records.append({
        "stage": stage,
        "run": name,
        "status": "COMPUTATION_PASS",
        "source_sha256": digest(source),
        "mathematical_certificate_identical": True,
        "byte_identical": actual == expected,
        "bindings": bindings
    })

    save("PARTIAL")
    return True

for stage in stages[:3]:
    assert replay(stage, stage, {}), stage

print("\n=== INVERSE MOMENT SOURCE BINDING ===")

source = inputs/"inverse_moments"/"verify.py"

print("\n".join(source.read_text().splitlines()[:80]))

matches = []

for candidate in (
    "atom_enclosure",
    "gap_atom",
    "spectral"
):
    print("TESTING_AUTHENTICATED_BINDING :=", candidate)

    if replay(
        "inverse_moments",
        "inverse-moments-"+candidate,
        {"S": str(inputs/candidate)}
    ):
        matches.append(candidate)

assert len(matches) == 1, (
    "EXACT_INVERSE_MOMENT_BINDING_REQUIRED", matches
)

print("COMPATIBLE_INVERSE_MOMENT_BINDING :=", matches[0])

for stage in stages:
    authenticate(pkg/stage)
    authenticate(inputs/stage)

authenticate(A)
authenticate(B)

assert len(records) == 4

save("COMPUTATION_PASS")

print("\n=== FINAL STATUS ===")
print("SPECTRAL_FOUNDATION_REPLAY := PASS")
print("SPECTRAL_CERTIFICATES_REPRODUCED := 4")
print("CUMULATIVE_CERTIFICATES_REPRODUCED := 18")
print("PHYSICAL_COMPLETENESS := OPEN")
print("MERGE_GATE := CLOSED")
