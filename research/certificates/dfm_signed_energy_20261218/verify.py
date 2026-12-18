from pathlib import Path
import hashlib
import re
import subprocess

root = Path(__file__).resolve().parent

for line in (root / "SHA256SUMS").read_text().splitlines():
    expected, filename = line.split(maxsplit=1)
    actual = hashlib.sha256(
        (root / filename.strip()).read_bytes()
    ).hexdigest()
    assert actual == expected, filename

print("SOURCE_CHECKSUMS := PASS", flush=True)

subprocess.run(
    ["lake", "build", "SignedEnergyFinal"],
    cwd=root,
    check=True,
    timeout=2400,
)

modules = """
FinalAudit
DependencyAudit
SignedFlux
NegativeFlux
PositiveFlux
QuarticExclusion
ZeroQuarticExclusion
FluxConvergence
IntegralCorrection
IntegralPrimitive
QuarticIntegrability
AmplitudeSublinear
WeightedAmplitudeDecay
CorrectedEnergy
EnergyCoercivity
EnergyDifferentialBound
EnergyIntegratingFactor
EnergyContradictionAlgebra
EnergyTailContradiction
BackwardPropagation
SignedEnergyFinal
""".split()

allowed = {
    "propext",
    "Classical.choice",
    "Quot.sound",
}

audits = {}

for module in modules:
    result = subprocess.run(
        ["lake", "env", "lean", module + ".lean"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=600,
    )

    output = result.stdout + result.stderr

    if result.returncode != 0:
        print(output)
        raise SystemExit("COMPILER_FAILURE: " + module)

    assert "sorryAx" not in output, module
    assert "declaration uses 'sorry'" not in output, module

    for name, raw in re.findall(
        r"'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]",
        output,
    ):
        axioms = {
            x.strip()
            for x in raw.split(",")
            if x.strip()
        }
        assert axioms <= allowed, (name, axioms)
        audits[name] = axioms

    print("MODULE_PASS := " + module, flush=True)

expected = {
    "DFMMKC.radial_signed_energy_negative_mass_nonexistence",
    "DFMMKC.radial_signed_energy_nonexistence",
}

assert expected <= audits.keys()
assert len(audits) == 54, len(audits)

print("PRODUCTION_MODULES := 21/21 PASS")
print("DISTINCT_AUDITED_DECLARATIONS := 54")
print("FINAL_AXIOM_AUDIT := 2/2 PASS")
print("RESULT := PASS")
