import os
from pathlib import Path

R = Path(os.environ["R"])
PKG = Path(os.environ["PKG"])
PRE = Path(os.environ["PRE"])
WIT = Path(os.environ["WIT"])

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

print("\n=== AUTHENTICATED RATIONAL WITNESS ===")

witness = json.loads(
    (WIT/"WITNESS.json").read_text()
)

assert witness["atom_amplitude"] == "1"
assert witness["band_orders"] == [2]
assert witness["band_coefficients"] == ["-8859/2500"]

print("FROZEN_WITNESS := PASS")

print("\n=== EXACT CONTINUUM BACKGROUND KERNELS ===")

p = q(1,5)
yc = q(231,631)
critical = q(437283,117200)

u = simp(3*y/P)

check(
    "CRITICAL_MASS_IDENTITY",
    u.subs(y,yc) == critical
)

mass = s.Symbol("mass",positive=True)

# Differentiate at fixed physical mass before
# substituting its background relation.
dy_fixed = -3*y*y/(mass*D)

dy = simp(dy_fixed.subs(mass,u))

ddy = simp(
    s.diff(dy_fixed,y).subs(mass,u)*dy
)

kernels = {
    "F":simp(u*(P+Q)),
    "Fp":simp(u*s.diff(P+Q,y)*dy),
    "Fpp":simp(
        u*(
            s.diff(P+Q,y,2)*dy**2
            +s.diff(P+Q,y)*ddy
        )
    )
}

t = s.Symbol("t")
ty = simp(critical/u)

lo = q(2,3)
hi = q(1)

for key,expr in kernels.items():
    print("KERNEL",key,":=",expr)

    (R/f"kernel-{key}.txt").write_text(
        str(expr)+"\n"
    )

print("\n=== EXACT BACKGROUND REPLAY ===")

for N,bg in sorted(backgrounds.items()):
    sums = {}

    for key,expr in kernels.items():
        sums[key] = simp(sum(
            leaf["K"]*expr.subs(y,leaf["y"])
            for leaf in bg["leaves"]
        ))

    F = 1+sums["F"]/(3*p)
    Fp = 1+sums["Fp"]/(3*p)
    Fpp = sums["Fpp"]/(3*p)

    response = simp(F/Fp)
    hd = -3*response
    Hd = hd/2

    hdd = -3*(
        Hd*response
        +(1-F*Fpp/Fp**2)*hd
    )

    Hdd = simp(hdd/2-hd**2/4)

    check(
        f"EXACT_RHO_REPLAY_{N}",
        simp(3*p*F-bg["rho"]) == 0
    )

    check(
        f"EXACT_HD_REPLAY_{N}",
        simp(Hd-bg["Hd"]) == 0
    )

    check(
        f"EXACT_HDD_REPLAY_{N}",
        simp(Hdd-bg["Hdd"]) == 0
    )

print("\n=== AUTHENTICATED INVERSE MOMENT BOUNDS ===")

mom = json.loads(
    (Path(os.environ["MOM"])/"VERIFICATION.json")
    .read_text()
)

class I:
    def __init__(self,a,b=None):
        self.L = q(a)
        self.U = q(a if b is None else b)
        assert self.L <= self.U

    @staticmethod
    def cv(x):
        return x if isinstance(x,I) else I(x)

    def __add__(self,other):
        o = self.cv(other)
        return I(self.L+o.L,self.U+o.U)

    __radd__ = __add__

    def __neg__(self):
        return I(-self.U,-self.L)

    def __sub__(self,other):
        return self + (-self.cv(other))

    def __rsub__(self,other):
        return self.cv(other) + (-self)

    def __mul__(self,other):
        o = self.cv(other)

        values = [
            self.L*o.L,self.L*o.U,
            self.U*o.L,self.U*o.U
        ]

        return I(min(values),max(values))

    __rmul__ = __mul__

    def __truediv__(self,other):
        o = self.cv(other)

        assert o.U < 0 or o.L > 0, (
            "INTERVAL_DIVISION_CONTAINS_ZERO"
        )

        return self*I(1/o.U,1/o.L)

    def __rtruediv__(self,other):
        return self.cv(other)/self

    def __pow__(self,n):
        assert isinstance(n,int) and n >= 0

        if n == 0:
            return I(1)

        if n % 2 == 0:
            upper = max(abs(self.L),abs(self.U))**n

            lower = (
                q(0)
                if self.L <= 0 <= self.U
                else min(abs(self.L),abs(self.U))**n
            )

            return I(lower,upper)

        return I(self.L**n,self.U**n)

    def record(self):
        return {
            "lower":str(self.L),
            "upper":str(self.U),
            "lower_approx":str(s.N(self.L,16)),
            "upper_approx":str(s.N(self.U,16)),
            "width":str(self.U-self.L)
        }

Kstar = I(
    mom["atom_weight_lower"],
    mom["atom_weight_upper"]
)

Kband = I(1-p)-Kstar

assert Kband.L > 0

moments = {0:I(1-p)}

for row in mom["inverse_moments"]:
    moments[row["order"]] = I(
        row["lower"],row["upper"]
    )

check(
    "SIX_INVERSE_MOMENT_ENCLOSURES",
    set(moments) == set(range(7))
)

def strictly_positive_polynomial(expr):
    poly = s.Poly(expr,y,domain=s.QQ)

    if poly.is_zero:
        return False

    if poly.eval(lo) <= 0:
        return False

    if poly.eval(hi) <= 0:
        return False

    return poly.count_roots(lo,hi) == 0

def certify_rational_error(expr,approx):
    residual = simp(
        expr-approx.subs(t,ty)
    )

    if residual == 0:
        return q(0)

    numerator,denominator = s.fraction(residual)

    denpoly = s.Poly(
        denominator,y,domain=s.QQ
    )

    midpoint = (lo+hi)/2

    if denpoly.eval(midpoint) < 0:
        numerator = -numerator
        denominator = -denominator

    assert strictly_positive_polynomial(
        denominator
    ), "RATIONAL_KERNEL_POLE_UNRESOLVED"

    # Samples propose an error bound only.
    # Exact Sturm root counting certifies it.
    samples = [
        lo+(hi-lo)*q(j,64)
        for j in range(65)
    ]

    maximum = max(
        abs(q(residual.subs(y,v)))
        for v in samples
    )

    error = max(
        2*maximum,
        q(1,10**12)
    )

    for _ in range(20):
        upper = s.expand(
            error*denominator-numerator
        )

        lower = s.expand(
            error*denominator+numerator
        )

        if (
            strictly_positive_polynomial(upper)
            and strictly_positive_polynomial(lower)
        ):
            return error

        error *= 2

    raise AssertionError(
        "EXACT_POLYNOMIAL_ERROR_BOUND_UNRESOLVED"
    )

def enclose_integral(expr,degree):
    if degree == 0:
        locations = [(lo+hi)/2]
    else:
        locations = [
            lo+(hi-lo)*q(j,degree)
            for j in range(degree+1)
        ]

    pairs = [
        (
            simp(ty.subs(y,v)),
            simp(expr.subs(y,v))
        )
        for v in locations
    ]

    assert len({a for a,b in pairs}) == len(pairs)

    approx = s.interpolate(pairs,t)

    error = certify_rational_error(
        expr,approx
    )

    coefficients = s.Poly(
        approx,t,domain=s.QQ
    )

    integral = I(0)

    for (k,),c in coefficients.terms():
        integral += I(c)*moments[k]

    # The moment enclosure includes the atom.
    # Replace its polynomial value by the exact
    # kernel value at the isolated atom.
    atom_correction = simp(
        expr.subs(y,yc)-approx.subs(t,1)
    )

    integral += Kstar*I(atom_correction)

    integral += I(
        -error*Kband.U,
        error*Kband.U
    )

    return {
        "degree":degree,
        "polynomial":str(approx),
        "uniform_error":str(error),
        "integral":integral
    }

print("\n=== RIGOROUS MOMENT-BASED BACKGROUND ENCLOSURE ===")

bounds = {}
certificates = {}

for key,expr in kernels.items():
    print("\nBACKGROUND_KERNEL :=",key,flush=True)

    candidates = []

    for degree in range(7):
        c = enclose_integral(expr,degree)

        interval = c["integral"]

        print("DEGREE :=",degree)
        print("UNIFORM_ERROR_BOUND :=",
              s.N(q(c["uniform_error"]),12))
        print("INTEGRAL_LOWER :=",
              s.N(interval.L,16))
        print("INTEGRAL_UPPER :=",
              s.N(interval.U,16))

        candidates.append(c)

    # Independent certified enclosures may be
    # intersected rather than choosing one.
    lower = max(
        c["integral"].L for c in candidates
    )

    upper = min(
        c["integral"].U for c in candidates
    )

    assert lower <= upper

    bounds[key] = I(lower,upper)

    best = min(
        candidates,
        key=lambda c:
            c["integral"].U-c["integral"].L
    )

    certificates[key] = {
        "intersection":bounds[key].record(),
        "best_degree":best["degree"],
        "candidates":[
            {
                "degree":c["degree"],
                "polynomial":c["polynomial"],
                "uniform_error":c["uniform_error"],
                "integral":c["integral"].record()
            }
            for c in candidates
        ]
    }

    print("CERTIFIED_KERNEL_INTEGRAL := PASS")

    print(json.dumps(
        bounds[key].record(),indent=2
    ))

F = I(1)+bounds["F"]/(3*p)
Fp = I(1)+bounds["Fp"]/(3*p)
Fpp = bounds["Fpp"]/(3*p)

report = {
    "classification":
        "CONDITIONAL_EXACT_CONTINUUM_BACKGROUND_ENCLOSURE",
    "kernel_certificates":certificates,
    "F":F.record(),
    "Fp":Fp.record(),
    "Fpp":Fpp.record(),
    "atom_weight":Kstar.record(),
    "negative_energy_enclosure":"OPEN",
    "continuum_spatial_stability":"OPEN",
    "lean_verification":"NOT_RUN",
    "independent_review":"NOT_RUN",
    "codex_used":"NO"
}

if F.L > 0 and Fp.L > 0:
    response = F/Fp

    hd = -3*response
    Hd = hd/2

    hdd = -3*(
        Hd*response
        +(I(1)-F*Fpp/Fp**2)*hd
    )

    Hdd = hdd/2-hd**2/4

    rho = 3*p*F

    report.update({
        "background_positivity":"PASS",
        "Hd":Hd.record(),
        "Hdd":Hdd.record(),
        "rho":rho.record()
    })

    print("\nCONTINUUM_BACKGROUND_POSITIVITY := PASS")

    for key,interval in (
        ("F",F),("Fp",Fp),("Fpp",Fpp),
        ("Hd",Hd),("Hdd",Hdd),("rho",rho)
    ):
        print(key+"_ENCLOSURE :=",
              json.dumps(interval.record()))

else:
    report["background_positivity"] = "INCOMPLETE"
    print("CONTINUUM_BACKGROUND_POSITIVITY := INCOMPLETE")

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("KERNEL_INTEGRAL_ENCLOSURES := 3/3 PASS")
print("BACKGROUND_ENCLOSURE := CONDITIONAL")
print("RIGOROUS_NEGATIVE_ENERGY_ENCLOSURE := OPEN")

signal.alarm(0)
