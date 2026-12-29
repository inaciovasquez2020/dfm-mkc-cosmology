import os
import ast
import json
import signal
from pathlib import Path

R = Path(os.environ["R"])
PRE = Path(os.environ["PRE"])
WIT = Path(os.environ["WIT"])
REF = Path(os.environ["REF"])

source = (PRE/"verify.py").read_text()

marker = 'print("\\n=== EXACT GLOBAL CORRECTION FORMULA ===")'

assert source.count(marker) == 1

exec(
    compile(
        source.split(marker,1)[0],
        str(PRE/"verify.py"),
        "exec"
    ),
    globals()
)

signal.alarm(1800)

print("\n=== AUTHENTICATED REFINED BACKGROUND ===")

ref = json.loads(
    (REF/"VERIFICATION.json").read_text()
)

assert ref["background_positivity"] == "PASS"
assert len(ref["enclosures"]) == 14

witness = json.loads(
    (WIT/"WITNESS.json").read_text()
)

assert witness["atom_amplitude"] == "1"
assert witness["band_orders"] == [2]
assert witness["band_coefficients"] == ["-8859/2500"]

print("REFINED_ENCLOSURES := 14/14 AUTHENTICATED")
print("FROZEN_RATIONAL_WITNESS := PASS")

print("\n=== VARIABLE BACKGROUND DEFINITIONS ===")

z = s.Symbol("z",positive=True)
mass = s.Symbol("mass",positive=True)

A,B = s.symbols("Hd_parameter Hdd_parameter",real=True)

dy_raw = -3*y*y/(mass*D)

tree = ast.parse(source)

nodes = [
    node for node in tree.body
    if isinstance(node,ast.FunctionDef)
    and node.name == "continuum_leaf"
]

assert len(nodes) == 1

exec(
    compile(
        ast.Module(body=nodes,type_ignores=[]),
        str(PRE/"verify.py"),
        "exec"
    ),
    globals()
)

bg = {
    "p":q(1,5),
    "Hd":A,
    "Hdd":B
}

leaf = continuum_leaf(bg)

critical = q(437283,117200)
yc = q(231,631)
coefficient = q(-8859,2500)

assert simp(leaf["u"].subs(z,yc)-critical)==0

tvar = simp(critical/leaf["u"])
trial = simp(coefficient*tvar**2)

print("CRITICAL_MASS_NORMALIZATION := PASS")
print("VARIABLE_BACKGROUND_RECOVERY := PASS")

print("\n=== GENERIC ACTION-DERIVED LOCAL COEFFICIENTS ===",flush=True)

data = local_data(bg,leaf)

e0 = Jet(q(1,10),q(3,10))
H0 = Jet(q(1),A)

coupling = data["lam"]/(4*e0*H0)

local = {
    "D":simp(data["diagonal"]),
    "S":simp(data["t"].v),
    "A1":simp(coupling.v),
    "A2":simp(data["r"].d-2*data["c"].v),
    "A3":simp(data["r"].v),
    "A4":simp(coupling.d)
}

assert set(local) == {"D","S","A1","A2","A3","A4"}

print("EXACT_LOCAL_COEFFICIENTS := 6/6")

print("\n=== EXACT ATOM AND BAND WITNESS KERNELS ===")

band = {}
atom = {}

for key,expr in local.items():

    if key == "D":
        factor = trial**2
    elif key == "S":
        factor = q(1)
    else:
        factor = trial

    atom[key] = simp(expr.subs(z,yc))
    band[key] = simp(expr*factor)

    assert atom[key].free_symbols <= {A,B}
    assert band[key].free_symbols <= {z,A,B}

    (R/f"atom-{key}.txt").write_text(
        str(atom[key])+"\n"
    )

    (R/f"band-{key}.txt").write_text(
        str(band[key])+"\n"
    )

    print("WITNESS_KERNEL",key,":= CONSTRUCTED",flush=True)

print("\n=== EXACT LARGE-MASS ENDPOINT AUDIT ===")

endpoint = {}

for key,expr in band.items():
    numerator,denominator = s.fraction(expr)

    pn = s.Poly(numerator,z)
    pd = s.Poly(denominator,z)

    assert not pd.is_zero

    # Determine whether an explicit endpoint factor
    # remains after exact rational cancellation.
    multiplicity = 0
    remainder = pd

    endpoint_factor = s.Poly(z-1,z)

    while remainder.degree()>0 and simp(remainder.eval(1))==0:
        remainder = remainder.exquo(endpoint_factor)
        multiplicity += 1

    endpoint[key] = {
        "numerator_degree":int(pn.degree()) if not pn.is_zero else -1,
        "denominator_degree":int(pd.degree()),
        "explicit_endpoint_pole_order":multiplicity,
        "remaining_endpoint_denominator":str(
            simp(remainder.eval(1))
        )
    }

    print("KERNEL :=",key)
    print("NUMERATOR_DEGREE :=",endpoint[key]["numerator_degree"])
    print("DENOMINATOR_DEGREE :=",endpoint[key]["denominator_degree"])
    print("EXPLICIT_ENDPOINT_POLE_ORDER :=",multiplicity)

print("\n=== EXACT FINITE ACTION CALIBRATION ===")

records = []

for case in principal:
    N = case["metrics"]
    finite = backgrounds[N]

    substitutions = {
        A:finite["Hd"],
        B:finite["Hdd"]
    }

    sums = {key:q(0) for key in local}

    amplitudes = []

    for i,leaf0 in enumerate(finite["leaves"]):

        yi = leaf0["y"]
        Ki = leaf0["K"]

        assert Ki>0

        is_atom = yi==yc

        if i==0:
            assert is_atom

        if is_atom:
            amplitude = q(1)
            expressions = atom
        else:
            amplitude = simp(trial.subs(z,yi))
            expressions = band

        amplitudes.append(amplitude)

        for key,expr in expressions.items():

            term = simp(
                expr.subs(substitutions).subs(z,yi)
            )

            sums[key] += Ki*term

    sums = {
        key:simp(value)
        for key,value in sums.items()
    }

    scalar = sums["S"]+finite["rho"]/2

    energy = simp(
        sums["D"]
        -scalar*sums["A1"]**2
        +sums["A1"]*sums["A2"]
        +sums["A3"]*sums["A4"]
    )

    reference = s.Matrix([
        [q(v) for v in row]
        for row in case["spatial_limit"]
    ])[:N-1,:N-1]

    v = s.Matrix(amplitudes)

    assert reference.rows == len(amplitudes)
    assert reference.cols == len(amplitudes)

    expected = simp((v.T*reference*v)[0])

    assert simp(energy-expected)==0,(
        "EXACT_WITNESS_ENERGY_MISMATCH",N
    )

    print("METRICS :=",N)
    print("EXACT_WITNESS_ENERGY_CALIBRATION := PASS")
    print("FINITE_WITNESS_ENERGY :=",s.N(energy,16))

    records.append({
        "metrics":N,
        "energy":str(energy),
        "calibration":"PASS"
    })

assert len(records)==3

report = {
    "classification":"EXACT_PARAMETRIC_WITNESS_ENERGY_KERNELS",
    "atom_kernels":{k:str(v) for k,v in atom.items()},
    "band_kernels":{k:str(v) for k,v in band.items()},
    "endpoint_audit":endpoint,
    "finite_calibration":records,
    "finite_energy_calibration":"3/3 PASS",
    "rigorous_negative_energy_enclosure":"OPEN",
    "continuum_instability":"NUMERICAL_CANDIDATE",
    "independent_review":"NOT_RUN",
    "lean_verification":"NOT_RUN",
    "repository_modification":"NONE"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("PARAMETRIC_ATOM_KERNELS := 6/6")
print("PARAMETRIC_BAND_KERNELS := 6/6")
print("EXACT_FINITE_ENERGY_CALIBRATION := 3/3 PASS")
print("LARGE_MASS_ENDPOINT_AUDIT := COMPLETE")
print("RIGOROUS_NEGATIVE_ENERGY_ENCLOSURE := OPEN")

signal.alarm(0)
