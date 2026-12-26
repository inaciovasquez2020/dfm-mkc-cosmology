import ast
import os
import json
import signal
from pathlib import Path
import sympy as s

signal.alarm(120)

R = Path(os.environ["R"])
Ppath = Path(os.environ["P"])
Fpath = Path(os.environ["F"])
Cpath = Path(os.environ["C"])

q = s.Rational
simp = s.cancel

# Independent exact first-order differentiation.
class Jet:
    def __init__(self, v, d=0):
        self.v = simp(v)
        self.d = simp(d)

    @staticmethod
    def cv(x):
        return x if isinstance(x, Jet) else Jet(x)

    def __add__(self, other):
        other = self.cv(other)
        return Jet(self.v+other.v, self.d+other.d)

    __radd__ = __add__

    def __neg__(self):
        return Jet(-self.v, -self.d)

    def __sub__(self, other):
        return self + (-self.cv(other))

    def __rsub__(self, other):
        return self.cv(other) - self

    def __mul__(self, other):
        other = self.cv(other)
        return Jet(
            self.v*other.v,
            self.d*other.v+self.v*other.d
        )

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = self.cv(other)
        assert other.v != 0
        return Jet(
            self.v/other.v,
            (self.d*other.v-self.v*other.d)
            /other.v**2
        )

    def __rtruediv__(self, other):
        return self.cv(other)/self

    def __pow__(self, n):
        return Jet(
            self.v**n,
            n*self.v**(n-1)*self.d
        ) if n else Jet(1)

print("=== EXACT ACTION SOURCE RECOVERY ===")

tree = ast.parse((Fpath/"verify.py").read_text())

start = next(
    i for i,node in enumerate(tree.body)
    if isinstance(node,ast.Assign)
    and isinstance(node.targets[0],ast.Tuple)
    and [
        getattr(x,"id",None)
        for x in node.targets[0].elts
    ] == ["y","n","H"]
)

end = next(
    i for i,node in enumerate(tree.body)
    if isinstance(node,ast.FunctionDef)
    and node.name=="background"
)

nodes = tree.body[start:end] + [
    node for node in tree.body
    if isinstance(node,ast.FunctionDef)
    and node.name in {"background","local_jet"}
]

exec(
    compile(
        ast.Module(body=nodes,type_ignores=[]),
        str(Fpath/"verify.py"),
        "exec"
    ),
    globals()
)

print("VERIFIED_ACTION_DEFINITIONS := RECOVERED")

print("=== EXACT SHIFT SQUARE IDENTITY ===")

ae, he, vv, kk, ss, S = s.symbols(
    "ae he vv kk ss S",
    nonzero=True
)

aa = 2*ae/3

lhs = (
    aa*(vv-kk*ss)**2
    +S**2/(24*ae*he**2)
    -kk*S*ss/(3*he)
)

rhs = (
    aa*(vv-kk*ss+S/(4*ae*he))**2
    -vv*S/(3*he)
)

assert simp(lhs-rhs)==0

print("SHIFT_SQUARE_IDENTITY := PASS")

spectral = json.loads(
    (Cpath/"VERIFICATION.json").read_text()
)

certificates = json.loads(
    (Ppath/"VERIFICATION.json").read_text()
)["cases"]

backgrounds = {}

for case in spectral["cases"]:
    N = case["metrics"]
    if N not in backgrounds:
        backgrounds[N] = background(
            q(1,5),
            [q(z) for z in case["rational_scale_ratios"]],
            [q(z) for z in case["rational_kinetic_weights"]]
        )

def reconstructed_spatial(bg):
    leaves = bg["leaves"]
    m = len(leaves)
    dim = 2*m

    Z = s.zeros(dim)
    Zd = s.zeros(dim)

    def unit(i):
        return [
            Jet(int(j==i))
            for j in range(dim)
        ]

    def scale(vector,c):
        return [x*c for x in vector]

    def add(*vectors):
        return [
            sum(v[i] for v in vectors)
            for i in range(dim)
        ]

    def square(c,vector):
        nonlocal Z,Zd
        c = Jet.cv(c)

        u = s.Matrix([x.v for x in vector])
        ud = s.Matrix([x.d for x in vector])

        Z += c.v*u*u.T
        Zd += (
            c.d*u*u.T+
            c.v*(ud*u.T+u*ud.T)
        )

    data = []

    for leaf in leaves:
        K = leaf["K"]
        W = leaf["W"]

        def local(expr,power=0,derivative=False):
            return local_jet(
                expr,power,bg,leaf,derivative
            )

        e = local(K*y**3/(2*n),3)
        f = local(K*n*y/2,1)
        Hl = local(H*n/y)

        w = local(
            W*y*y*J/(2*(n+y)),5
        )

        I = local(W*n*y*JP,3)

        A0 = 6*e*Hl**2+I
        B0 = 4*f/3

        h = A0/(4*e*Hl)
        j = B0/(4*e*Hl)
        mu = A0/(3*Hl)

        tau0 = y*y*(-K*H+W*JP/(3*H))
        tauk = 2*K*y*y/(9*H)

        dtau0 = local(tau0,3,True)
        dtauk = local(tauk,1,True)

        U = (
            local(W*spatial.coeff_monomial(T**2),3)
            -3*e*Hl**2
            -dtau0/2
        )

        V = local(
            W*spatial.coeff_monomial(E*T),3
        )

        lam = local(W*y*J,3)

        den = (
            w*j*j
            +2*f/9
            -dtauk/2
        )

        assert den.v != 0, "DEGENERATE_TRACE_DENOMINATOR"

        data.append({
            "w":w,
            "h":h,
            "j":j,
            "mu":mu,
            "U":U,
            "V":V,
            "lam":lam,
            "den":den
        })

    # Zeroth-order root stationary solution:
    # L0 = 0, k*b0 = -Bglobal.
    e0 = Jet(bg["p"]/2,3*bg["p"]/2)
    H0 = Jet(1,bg["Hd"])

    Bglobal = add(*[
        scale(
            unit(m+i),
            d["lam"]/(4*e0*H0)
        )
        for i,d in enumerate(data)
    ])

    diagonals = []
    denominators = []

    for i,d in enumerate(data):
        w,h,j,mu,U,V,den = [
            d[z] for z in
            ("w","h","j","mu","U","V","den")
        ]

        vel = unit(i)
        field = unit(m+i)

        X = add(
            vel,
            scale(field,h),
            Bglobal
        )

        Y = add(
            scale(X,w*j),
            scale(vel,-mu/2),
            scale(field,U+V/2)
        )

        square(w,X)
        square(-1/den,Y)

        # Local diagonal contribution with the
        # global root functional set to zero.
        av = w*j-mu/2
        ae = w*j*h+U+V/2

        Mlocal = w*h-av*ae/den
        Plocal = w*h*h-ae*ae/den

        diagonals.append(
            simp(Mlocal.d-Plocal.v)
        )

        denominators.append(den.v)

    square(
        Jet(bg["rho"]/2,bg["rho"]),
        Bglobal
    )

    Mdot = Zd[:m,m:]
    P1 = Z[m:,m:]

    Csp = (Mdot-P1).applyfunc(simp)

    local_diag = s.diag(*diagonals)
    correction = (Csp-local_diag).applyfunc(simp)

    return Csp,diagonals,denominators,correction

results = []

print("=== EXACT PRINCIPAL SPATIAL REPLAY ===")

for case in certificates:
    N = case["metrics"]
    print("METRICS :=",N,flush=True)

    computed,diagonal,dens,correction = (
        reconstructed_spatial(backgrounds[N])
    )

    reference = s.Matrix([
        [q(z) for z in row]
        for row in case["spatial_limit"]
    ])[:N-1,:N-1]

    assert computed == reference, (
        "SPATIAL_REDUCTION_MISMATCH",N
    )

    assert computed == computed.T

    rank = correction.rank()

    assert rank <= 4

    local_positive = sum(int(bool(z>0)) for z in diagonal)
    local_zero = sum(int(bool(z==0)) for z in diagonal)
    local_negative = sum(int(bool(z<0)) for z in diagonal)

    print("EXACT_SPATIAL_REPLAY := PASS")
    print("SPATIAL_SYMMETRY := PASS")
    print("GLOBAL_CORRECTION_RANK :=",rank)
    print("POSITIVE_LOCAL_COEFFICIENTS :=",local_positive)
    print("ZERO_LOCAL_COEFFICIENTS :=",local_zero)
    print("NEGATIVE_LOCAL_COEFFICIENTS :=",local_negative)
    print("NONZERO_TRACE_DENOMINATORS :=",len(dens))

    results.append({
        "metrics":N,
        "exact_spatial_replay":True,
        "correction_rank":rank,
        "local_diagonal":[str(z) for z in diagonal],
        "trace_denominators":[str(z) for z in dens]
    })

assert {r["metrics"] for r in results} == {4,6,9}

(R/"VERIFICATION.json").write_text(
    json.dumps(results,indent=2)+"\n"
)

print("EXACT_STRUCTURED_SPATIAL_REPLAY := 3/3")
print("FINITE_RANK_BOUND := PASS")
print("CONTINUUM_SPATIAL_POSITIVITY := OPEN")

signal.alarm(0)
