import os
from pathlib import Path

VER = Path(os.environ["VER"])
R = Path(os.environ["R"])

source = (VER/"verify.py").read_text()

marker = 'print("\\n=== CALIBRATE AGAINST EXACT FINITE CERTIFICATES ===")'

assert source.count(marker) == 1

exec(
    compile(
        source.split(marker,1)[0],
        str(VER/"verify.py"),
        "exec"
    ),
    globals()
)

signal.alarm(1200)

print("\n=== VERIFIED SPECTRAL ENGINE RECOVERY ===")

tree = ast.parse((VER/"verify.py").read_text())

required = {
    "density",
    "density_quadrature",
    "reconstruct_star",
    "scale_ratios"
}

nodes = [
    node for node in tree.body
    if isinstance(node,ast.FunctionDef)
    and node.name in required
]

assert {node.name for node in nodes} == required

exec(
    compile(
        ast.Module(body=nodes,type_ignores=[]),
        str(VER/"verify.py"),
        "exec"
    ),
    globals()
)

previous = json.loads(
    (VER/"VERIFICATION.json").read_text()
)

assert previous["finite_reference_calibration"] == "3/3 PASS"

assert all(
    mp.mpf(row["raw_atom_margin"]) < 0
    for row in previous["results"]
)

print("VERIFIED_NUMERICAL_PREDECESSOR := PASS")

def build_background(N,cutoff):
    nodes,weights = density_quadrature(
        N,mp.mpf(cutoff)
    )

    masses,kinetic = reconstruct_star(
        nodes,weights
    )

    ys = scale_ratios(masses)

    return numeric_background(ys,kinetic)

def reduced_data(bg):
    data = [
        local_data(bg,leaf)
        for leaf in bg["leaves"]
    ]

    weights = [
        leaf["weight"]
        for leaf in bg["leaves"]
    ]

    e0 = Jet(p/2,3*p/2)
    H0 = Jet(mp.mpf(1),bg["Hd"])

    bs = [
        d["lam"]/(4*e0*H0)
        for d in data
    ]

    scalar = (
        mp.fsum(
            ki*d["t"].v
            for ki,d in zip(weights,data)
        )
        +bg["rho"]/2
    )

    diagonal = [
        mp.mpf(d["diagonal"])
        for d in data
    ]

    assert diagonal[0] < 0
    assert all(d > 0 for d in diagonal[1:])

    ts = [
        critical_mass/leaf["u"]
        for leaf in bg["leaves"]
    ]

    assert abs(ts[0]-1) < mp.mpf("1e-50")

    assert all(
        0 < t < 1 for t in ts[1:]
    )

    # Unweighted coefficient functions.
    functions = []

    for d,b in zip(data,bs):
        functions.append([
            b.v,
            d["r"].d-2*d["c"].v,
            d["r"].v,
            b.d
        ])

    J4 = mp.matrix([
        [-scalar,mp.mpf("0.5"),0,0],
        [mp.mpf("0.5"),0,0,0],
        [0,0,0,mp.mpf("0.5")],
        [0,0,mp.mpf("0.5"),0]
    ])

    return {
        "weights":weights,
        "diagonal":diagonal,
        "t":ts,
        "functions":functions,
        "J4":J4,
        "scalar":scalar
    }

def trial_matrix(data,orders):
    weights = data["weights"]
    diagonal = data["diagonal"]
    ts = data["t"]
    functions = data["functions"]
    J4 = data["J4"]

    # Coordinate zero is the isolated atom.
    # All remaining coordinates are continuous-band
    # polynomial trial coefficients.
    basis = [
        [mp.mpf(1)] + [
            mp.mpf(0) for _ in orders
        ]
    ]

    for t in ts[1:]:
        basis.append(
            [mp.mpf(0)]+[
                t**k for k in orders
            ]
        )

    dim = len(orders)+1

    Dtrial = mp.matrix(dim)
    coupling = mp.matrix(4,dim)

    for i in range(len(weights)):
        v = mp.matrix(basis[i])
        u = mp.matrix(functions[i])

        Dtrial += (
            weights[i]*diagonal[i]*v*v.T
        )

        coupling += weights[i]*u*v.T

    M = (
        Dtrial+coupling.T*J4*coupling
    )

    return (M+M.T)/2

def evaluate(M,coefficients):
    v = mp.matrix([
        mp.mpf(1),*coefficients
    ])

    return (v.T*M*v)[0]

print("\n=== CONSTRUCT SIMPLE NEGATIVE-ENERGY WITNESS ===")

bg96 = build_background(96,16)
data96 = reduced_data(bg96)

selected = None
best = None

DEN = 10000

# Prefer the simplest trial function.
# t^2 or higher suppresses large-mass contributions.

candidate_orders = [
    [k] for k in range(2,7)
] + [
    list(range(2,2+n))
    for n in range(2,6)
]

for orders in candidate_orders:
    M = trial_matrix(data96,orders)

    band = M[1:,1:]
    cross = M[1:,0]

    band_eigenvalues = mp.eigsy(
        band,eigvals_only=True
    )

    if min(band_eigenvalues) <= 0:
        print(
            "TRIAL_BAND_NONPOSITIVITY_CANDIDATE",
            orders
        )
        continue

    optimum = mp.lu_solve(
        band,-cross
    )

    # Rationalize only the trial coefficients,
    # not the action or spectral data.
    integers = [
        int(mp.nint(v*DEN))
        for v in optimum
    ]

    coefficients = [
        mp.mpf(v)/DEN
        for v in integers
    ]

    energy = evaluate(M,coefficients)

    print("TRIAL_ORDERS :=",orders)
    print("TRIAL_NUMERATORS :=",integers)
    print("TRIAL_ENERGY :=",mp.nstr(energy,24))

    candidate = {
        "orders":orders,
        "numerators":integers,
        "denominator":DEN,
        "energy":energy
    }

    if best is None or energy < best["energy"]:
        best = candidate

    if energy < -mp.mpf("0.1"):
        selected = candidate
        break

if selected is None:
    selected = best

assert selected is not None
assert selected["energy"] < 0, (
    "SIMPLE_NEGATIVE_WITNESS_NOT_FOUND"
)

orders = selected["orders"]
integers = selected["numerators"]

coefficients = [
    mp.mpf(v)/DEN for v in integers
]

witness = {
    "atom_amplitude":"1",
    "band_variable":"critical_mass / normalized_mass",
    "band_orders":orders,
    "band_coefficients":[
        str(q(v,DEN))
        for v in integers
    ],
    "classification":
        "EXPLICIT_RATIONAL_TRIAL_FUNCTION"
}

(R/"WITNESS.json").write_text(
    json.dumps(witness,indent=2)+"\n"
)

print("\n=== FREEZE RATIONAL TRIAL FUNCTION ===")
print(json.dumps(witness,indent=2))

print("\n=== INDEPENDENT WITNESS REPLAY ===")

results = []

for N,cutoff in (
    (32,8),
    (64,12),
    (96,16),
    (128,20)
):
    print("\nQUADRATURE_NODES :=",N,flush=True)
    print("DENSITY_CUTOFF :=",cutoff)

    if N == 96:
        data = data96
    else:
        data = reduced_data(
            build_background(N,cutoff)
        )

    M = trial_matrix(data,orders)

    energy = evaluate(M,coefficients)

    amplitudes = [mp.mpf(1)]

    for t in data["t"][1:]:
        amplitudes.append(
            mp.fsum(
                c*t**k
                for c,k in zip(
                    coefficients,orders
                )
            )
        )

    norm2 = mp.fsum(
        w*x*x
        for w,x in zip(
            data["weights"],amplitudes
        )
    )

    assert norm2 > 0

    rayleigh = energy/norm2

    result = {
        "quadrature_nodes":N,
        "density_cutoff":cutoff,
        "spatial_energy":mp.nstr(energy,50),
        "weighted_norm_squared":mp.nstr(norm2,50),
        "rayleigh_quotient":mp.nstr(rayleigh,50),
        "negative":bool(energy < 0)
    }

    results.append(result)

    print("FIXED_WITNESS_SPATIAL_ENERGY :=",
          result["spatial_energy"])

    print("FIXED_WITNESS_RAYLEIGH_QUOTIENT :=",
          result["rayleigh_quotient"])

    print(
        "NEGATIVE_WITNESS :=",
        "NUMERICAL_PASS" if energy < 0
        else "FAIL"
    )

    (R/"PARTIAL.json").write_text(
        json.dumps(results,indent=2)+"\n"
    )

assert all(row["negative"] for row in results), (
    "WITNESS_NOT_ROBUST_ACROSS_RESOLUTIONS"
)

report = {
    "classification":
        "EXPLICIT_CONTINUUM_INSTABILITY_CANDIDATE",
    "fixed_rational_witness":witness,
    "independent_numerical_replays":"4/4 NEGATIVE",
    "results":results,
    "rigorous_negative_energy_enclosure":"OPEN",
    "continuum_spatial_instability":
        "NUMERICAL_CANDIDATE",
    "continuum_spatial_stability":"OPEN",
    "physical_action_confirmation":"OPEN",
    "lean_verification":"NOT_RUN",
    "independent_review":"NOT_RUN",
    "repository_modification":"NONE",
    "codex_used":"NO"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("EXPLICIT_RATIONAL_WITNESS := FOUND")
print("FIXED_WITNESS_NUMERICAL_REPLAY := 4/4 NEGATIVE")
print("RIGOROUS_NEGATIVE_ENERGY_ENCLOSURE := OPEN")
print("CONTINUUM_INSTABILITY := NUMERICAL_CANDIDATE")

signal.alarm(0)
