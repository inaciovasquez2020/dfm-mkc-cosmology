import ast
import json
import os
import signal
import time
from pathlib import Path

import sympy as s

start = time.monotonic()

R = Path(os.environ["R"])
PKG = Path(os.environ["PKG"])

q = s.Rational
simp = s.cancel

assert s.__version__ == "1.14.0"

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE", flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM, timeout)
signal.alarm(1200)

checks = 0
records = []

def check(name, condition):
    global checks
    assert bool(condition), name
    checks += 1
    print(name, ":= PASS", flush=True)

print("SYMPY_VERSION :=", s.__version__)
print("\n=== RECOVER EXACT ACTION DEFINITIONS ===")

spatial_source = PKG / "spatial/verify.py"
action_source = PKG / "action/verify.py"

st = ast.parse(spatial_source.read_text())

jet_nodes = [
    node for node in st.body
    if isinstance(node, ast.ClassDef)
    and node.name == "Jet"
]

check("EXACT_JET_CLASS", len(jet_nodes) == 1)

exec(
    compile(
        ast.Module(body=jet_nodes, type_ignores=[]),
        str(spatial_source),
        "exec"
    ),
    globals()
)

at = ast.parse(action_source.read_text())

begin = next(
    i for i, node in enumerate(at.body)
    if isinstance(node, ast.Assign)
    and isinstance(node.targets[0], ast.Tuple)
    and [
        getattr(x, "id", None)
        for x in node.targets[0].elts
    ] == ["y", "n", "H"]
)

end = next(
    i for i, node in enumerate(at.body)
    if isinstance(node, ast.FunctionDef)
    and node.name == "background"
)

nodes = at.body[begin:end] + [
    node for node in at.body
    if isinstance(node, ast.FunctionDef)
    and node.name in {"background", "local_jet"}
]

exec(
    compile(
        ast.Module(body=nodes, type_ignores=[]),
        str(action_source),
        "exec"
    ),
    globals()
)

check("ACTION_BACKGROUND_RECOVERY", callable(background))
check("ACTION_TIME_DERIVATIVE_RECOVERY", callable(local_jet))

def local_data(bg, leaf):
    K = leaf["K"]
    W = leaf["W"]

    def local(expr, power=0, derivative=False):
        return local_jet(
            expr, power, bg, leaf, derivative
        )

    e = local(K*y**3/(2*n), 3)
    f = local(K*n*y/2, 1)
    Hl = local(H*n/y)

    w = local(
        W*y*y*J/(2*(n+y)), 5
    )

    I = local(W*n*y*JP, 3)

    A0 = 6*e*Hl**2 + I
    B0 = 4*f/3

    h = A0/(4*e*Hl)
    j = B0/(4*e*Hl)
    mu = A0/(3*Hl)

    tau0 = y*y*(-K*H + W*JP/(3*H))
    tauk = 2*K*y*y/(9*H)

    dtau0 = local(tau0, 3, True)
    dtauk = local(tauk, 1, True)

    U = (
        local(W*spatial.coeff_monomial(T**2), 3)
        - 3*e*Hl**2
        - dtau0/2
    )

    V = local(
        W*spatial.coeff_monomial(E*T), 3
    )

    lam = local(W*y*J, 3)
    den = w*j*j + 2*f/9 - dtauk/2

    assert den.v != 0

    av = w*j - mu/2
    ae = w*j*h + U + V/2

    Mlocal = w*h - av*ae/den
    Plocal = w*h*h - ae*ae/den

    diagonal = simp(Mlocal.d - Plocal.v)

    # Global velocity-field and spatial couplings.
    r = w - av*w*j/den
    c = w*h - ae*w*j/den
    t = w - (w*j)**2/den

    return {
        "diagonal": diagonal,
        "den": den.v,
        "r": r,
        "c": c,
        "t": t,
        "lam": lam
    }

spectral = json.loads(
    (PKG/"spectral/VERIFICATION.json").read_text()
)

principal = json.loads(
    (PKG/"principal/VERIFICATION.json").read_text()
)["cases"]

localization = json.loads(
    (PKG/"localization/VERIFICATION.json").read_text()
)

backgrounds = {}

for case in spectral["cases"]:
    N = case["metrics"]

    if N not in backgrounds:
        backgrounds[N] = background(
            q(1,5),
            [q(x) for x in case["rational_scale_ratios"]],
            [q(x) for x in case["rational_kinetic_weights"]]
        )

def positive_ldl(A):
    assert A == A.T

    M = A.copy()
    pivots = []

    for i in range(M.rows):
        d = simp(M[i,i])
        pivots.append(d)

        if d <= 0:
            return False, pivots

        for j in range(i+1, M.rows):
            for k in range(j, M.rows):
                v = simp(
                    M[j,k] - M[j,i]*M[k,i]/d
                )
                M[j,k] = v
                M[k,j] = v

    return True, pivots

print("\n=== EXACT GLOBAL CORRECTION FORMULA ===")

for case in principal:
    N = case["metrics"]
    bg = backgrounds[N]

    print("METRICS :=", N, flush=True)

    data = [
        local_data(bg, leaf)
        for leaf in bg["leaves"]
    ]

    e0 = Jet(bg["p"]/2, 3*bg["p"]/2)
    H0 = Jet(1, bg["Hd"])

    B = [
        d["lam"]/(4*e0*H0)
        for d in data
    ]

    b = s.Matrix([v.v for v in B])
    bd = s.Matrix([v.d for v in B])

    rv = s.Matrix([d["r"].v for d in data])
    rd = s.Matrix([d["r"].d for d in data])
    cv = s.Matrix([d["c"].v for d in data])

    scalar = simp(
        sum(d["t"].v for d in data)
        + bg["rho"]/2
    )

    Dloc = s.diag(*[
        d["diagonal"] for d in data
    ])

    correction = (
        rd*b.T
        + rv*bd.T
        - cv*b.T
        - b*cv.T
        - scalar*b*b.T
    ).applyfunc(simp)

    C = (Dloc + correction).applyfunc(simp)

    reference = s.Matrix([
        [q(v) for v in row]
        for row in case["spatial_limit"]
    ])[:N-1,:N-1]

    check(
        f"ACTION_DERIVED_SPATIAL_REPLAY_{N}",
        C == reference
    )

    check(
        f"EXACT_SPATIAL_SYMMETRY_{N}",
        C == C.T
    )

    rank = correction.rank()

    check(
        f"GLOBAL_CORRECTION_RANK_BOUND_{N}",
        rank <= 4
    )

    negative = [
        i for i, d in enumerate(data)
        if d["diagonal"] < 0
    ]

    check(
        f"UNIQUE_NEGATIVE_LOCAL_MODE_{N}",
        len(negative) == 1
    )

    atom = negative[0]

    band = [
        i for i in range(N-1)
        if i != atom
    ]

    Cband = C.extract(band, band)
    coupling = C.extract(band, [atom])

    band_positive, pivots = positive_ldl(Cband)

    check(
        f"FINITE_BAND_BLOCK_POSITIVITY_{N}",
        band_positive
    )

    margin = simp(
        C[atom,atom]
        - (coupling.T*Cband.inv()*coupling)[0]
    )

    check(
        f"FINITE_ATOM_SCHUR_POSITIVITY_{N}",
        margin > 0
    )

    print("GLOBAL_CORRECTION_RANK :=", rank)
    print("ATOM_SCHUR_MARGIN_APPROX :=", s.N(margin, 12))

    records.append({
        "metrics": N,
        "global_correction_rank": rank,
        "finite_atom_schur_margin": str(margin),
        "finite_atom_schur_positive": True,
        "finite_band_positive": True
    })

print("\n=== CONTINUOUS SCALE-RATIO SYMBOLIC REDUCTION ===")

z = s.Symbol("z", positive=True)
mass = s.Symbol("mass", positive=True)

lo = q(2,3)
hi = q(1)

# The derivative is taken at fixed physical mass.
dy_raw = -3*y*y/(mass*D)

def continuum_leaf(bg):
    u = simp(3*z/P.subs(y,z))

    dy = simp(
        dy_raw.subs(y,z).subs(mass,u)
    )

    ddy = simp(
        s.diff(dy_raw,y)
        .subs(y,z)
        .subs(mass,u) * dy
    )

    hd = 2*bg["Hd"]
    hdd = 2*bg["Hdd"] + hd**2/2

    yd = simp(dy*hd)
    ydd = simp(ddy*hd**2 + dy*hdd)

    ni = simp(z + yd)
    nd = simp(yd + ydd - yd*bg["Hd"])

    return {
        "y": z,
        "yd": yd,
        "ydd": ydd,
        "n": ni,
        "nd": nd,
        "K": q(1),
        "W": u,
        "u": u
    }

def polynomial_certificate(expr):
    expr = simp(expr)

    num, den = s.fraction(expr)

    pn = s.Poly(num,z,domain=s.QQ)
    pd = s.Poly(den,z,domain=s.QQ)

    if pn.is_zero:
        return {
            "classification": "IDENTICALLY_ZERO"
        }

    # z=1 is excluded from the finite-mass domain.
    endpoint_factor = s.Poly(z-1,z,domain=s.QQ)

    def remove_upper_endpoint(poly):
        while poly.degree() > 0 and poly.eval(hi) == 0:
            poly = poly.exquo(endpoint_factor)
        return poly

    pn0 = remove_upper_endpoint(pn)
    pd0 = remove_upper_endpoint(pd)

    nr = int(pn0.count_roots(lo,hi))
    dr = int(pd0.count_roots(lo,hi))

    midpoint = (lo+hi)/2
    sample = simp(expr.subs(z,midpoint))

    if nr == 0 and dr == 0:
        classification = (
            "STRICTLY_POSITIVE"
            if sample > 0
            else "STRICTLY_NEGATIVE"
        )
    else:
        classification = "ROOT_OR_POLE_PRESENT"

    return {
        "classification": classification,
        "numerator_degree": int(pn.degree()),
        "denominator_degree": int(pd.degree()),
        "numerator_roots_on_band": nr,
        "denominator_roots_on_band": dr,
        "exact_midpoint_value": str(sample)
    }

for record in records:
    N = record["metrics"]
    bg = backgrounds[N]

    print("\nBACKGROUND_METRICS :=", N, flush=True)

    leaf = continuum_leaf(bg)

    # Confirm symbolic continuation agrees with the
    # finite leaf data when evaluated at its scale ratio.
    reference_leaf = bg["leaves"][0]
    y0 = reference_leaf["y"]

    for key in ("u","yd","ydd","n","nd"):
        check(
            f"SYMBOLIC_BACKGROUND_REPLAY_{N}_{key}",
            simp(
                leaf[key].subs(z,y0)
                - reference_leaf[key]
            ) == 0
        )

    lapse = polynomial_certificate(leaf["n"])

    print(
        "CONTINUOUS_LEAF_LAPSE :=",
        lapse["classification"],
        flush=True
    )

    if lapse["classification"] != "STRICTLY_POSITIVE":
        record["band_lapse"] = lapse
        record["continuous_band"] = "INCOMPLETE"

        (R/"PARTIAL.json").write_text(
            json.dumps(records,indent=2)+"\n"
        )

        raise SystemExit("CONTINUOUS_LAPSE_GATE_FAILED")

    d = local_data(bg,leaf)

    exact_local = local_data(bg,reference_leaf)

    check(
        f"UNIT_WEIGHT_SPATIAL_REPLAY_{N}",
        simp(
            d["diagonal"].subs(z,y0)
            * reference_leaf["K"]
            - exact_local["diagonal"]
        ) == 0
    )

    (R/f"local-diagonal-{N}.txt").write_text(
        str(d["diagonal"])+"\n"
    )

    (R/f"trace-denominator-{N}.txt").write_text(
        str(d["den"])+"\n"
    )

    den_result = polynomial_certificate(d["den"])
    diag_result = polynomial_certificate(d["diagonal"])

    record["band_lapse"] = lapse
    record["band_trace_denominator"] = den_result
    record["band_local_spatial"] = diag_result

    print(
        "CONTINUOUS_TRACE_DENOMINATOR :=",
        den_result["classification"]
    )

    print(
        "CONTINUOUS_LOCAL_SPATIAL :=",
        diag_result["classification"]
    )

    print(
        "SPATIAL_NUMERATOR_ROOTS :=",
        diag_result.get("numerator_roots_on_band")
    )

    print(
        "SPATIAL_DENOMINATOR_ROOTS :=",
        diag_result.get("denominator_roots_on_band")
    )

    (R/"PARTIAL.json").write_text(
        json.dumps(records,indent=2)+"\n"
    )

    if den_result["classification"] not in {
        "STRICTLY_POSITIVE",
        "STRICTLY_NEGATIVE"
    }:
        raise SystemExit(
            "TRACE_DENOMINATOR_NONDEGENERACY_NOT_ESTABLISHED"
        )

    if diag_result["classification"] != "STRICTLY_POSITIVE":
        raise SystemExit(
            "CONTINUOUS_LOCAL_POSITIVITY_NOT_ESTABLISHED"
        )

    check(
        f"FULL_SCALE_RATIO_INTERVAL_POSITIVITY_{N}",
        True
    )

result = {
    "status": {
        "exact_checks": checks,
        "finite_action_derived_spatial_replay": "3/3 PASS",
        "finite_atom_schur_positivity": "3/3 PASS",
        "local_continuous_band_positivity":
            "PASS_AT_THREE_FIXED_RATIONAL_BACKGROUNDS",
        "actual_continuum_background": "OPEN",
        "continuum_global_correction_positivity": "OPEN",
        "continuum_atom_schur_positivity": "OPEN",
        "continuum_spatial_stability": "OPEN",
        "joint_mass_momentum_limit": "OPEN",
        "independent_physical_action_confirmation": "OPEN",
        "nonlinear_ghost_freedom": "OPEN",
        "lean_verification": "NOT_RUN",
        "independent_review": "NOT_RUN",
        "novelty": "NOT_ESTABLISHED",
        "repository_modification": "NONE",
        "codex_used": "NO"
    },
    "records": records
}

(R/"VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("\n=== FINAL VERIFICATION ===")

for key,value in result["status"].items():
    print(key.upper(),":=",value)

print("ELAPSED_SECONDS :=", round(time.monotonic()-start,3))

signal.alarm(0)
