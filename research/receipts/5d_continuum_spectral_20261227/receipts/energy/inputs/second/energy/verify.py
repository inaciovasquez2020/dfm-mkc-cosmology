import os
import json
import signal
from pathlib import Path
from fractions import Fraction as Q
from collections import defaultdict
from itertools import product
from math import comb
import sympy as s

R = Path(os.environ["R"])
REF = Path(os.environ["REF"])
KER = Path(os.environ["KER"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(1800)

assert s.__version__ == "1.14.0"

ref = json.loads(
    (REF/"VERIFICATION.json").read_text()
)

ker = json.loads(
    (KER/"VERIFICATION.json").read_text()
)

assert ref["background_positivity"] == "PASS"
assert ker["finite_energy_calibration"] == "3/3 PASS"

print("AUTHENTICATED_BACKGROUND := PASS")
print("AUTHENTICATED_ENERGY_KERNELS := PASS")

class I:
    def __init__(self,a,b=None):
        self.L = Q(str(a))
        self.U = Q(str(a if b is None else b))
        assert self.L<=self.U

    @staticmethod
    def cv(x):
        return x if isinstance(x,I) else I(x)

    def __add__(self,x):
        x=self.cv(x)
        return I(self.L+x.L,self.U+x.U)

    __radd__=__add__

    def __neg__(self):
        return I(-self.U,-self.L)

    def __sub__(self,x):
        return self+(-self.cv(x))

    def __rsub__(self,x):
        return self.cv(x)+(-self)

    def __mul__(self,x):
        x=self.cv(x)
        values=[
            self.L*x.L,self.L*x.U,
            self.U*x.L,self.U*x.U
        ]
        return I(min(values),max(values))

    __rmul__=__mul__

    def __truediv__(self,x):
        x=self.cv(x)
        assert x.U<0 or x.L>0,"INTERVAL_POLE"
        return self*I(1/x.U,1/x.L)

    def square(self):
        return I(
            0 if self.L<=0<=self.U
            else min(self.L**2,self.U**2),
            max(self.L**2,self.U**2)
        )

    def record(self):
        return {
            "lower":str(self.L),
            "upper":str(self.U),
            "lower_approx":float(self.L),
            "upper_approx":float(self.U)
        }

    def show(self,name):
        print(name,":=",float(self.L),float(self.U),flush=True)

def get(name):
    x=ref["enclosures"][name]
    return I(x["lower"],x["upper"])

Hd=get("Hd")
Hdd=get("Hdd")
rho=get("rho")
Kstar=get("atom_weight")
Kband=I(Q(4,5))-Kstar

assert Kstar.L>0
assert Kband.L>0

moments={0:I(Q(4,5))}

for j in range(1,7):
    moments[j]=get("inverse_moment_"+str(j))

z=s.Symbol("z",positive=True)

A,B=s.symbols(
    "Hd_parameter Hdd_parameter",
    real=True
)

t=s.Symbol("t")

variables=(z,A,B)
symbols={str(v):v for v in variables}

band={
    k:s.sympify(v,locals=symbols)
    for k,v in ker["band_kernels"].items()
}

atom={
    k:s.sympify(v,locals=symbols)
    for k,v in ker["atom_kernels"].items()
}

keys=("D","S","A1","A2","A3","A4")

assert set(band)==set(atom)==set(keys)

for expr in band.values():
    assert expr.free_symbols<=set(variables)

for expr in atom.values():
    assert expr.free_symbols<={A,B}

box=[
    (Q(2,3),Q(1)),
    (Hd.L,Hd.U),
    (Hdd.L,Hdd.U)
]

def sr(x):
    return s.Rational(x.numerator,x.denominator)

def transform_axis(data,axis,degree,L,U):
    width=U-L
    out=defaultdict(Q)

    coefficients={}

    for j in range(degree+1):
        coefficients[j]=[
            sum(
                (
                    Q(comb(j,k)*comb(i,k),comb(degree,k))
                    *L**(j-k)*width**k
                    for k in range(min(j,i)+1)
                ),
                Q(0)
            )
            for i in range(degree+1)
        ]

    for indices,value in data.items():
        if not value:
            continue

        for i,c in enumerate(coefficients[indices[axis]]):
            if c:
                new=list(indices)
                new[axis]=i
                out[tuple(new)]+=value*c

    return dict(out)

def bernstein(expr):
    poly=s.Poly(expr,*variables,domain=s.QQ)

    if poly.is_zero:
        return [I(0)]

    degrees=[
        int(poly.degree(v))
        for v in variables
    ]

    data={
        powers:Q(str(c))
        for powers,c in poly.terms()
    }

    for axis,(L,U) in enumerate(box):
        data=transform_axis(
            data,axis,degrees[axis],L,U
        )

    result=[]

    for i in range(degrees[0]+1):
        values=[
            data.get((i,j,k),Q(0))
            for j,k in product(
                range(degrees[1]+1),
                range(degrees[2]+1)
            )
        ]

        result.append(I(min(values),max(values)))

    return result

def split(coeff):
    work=list(coeff)
    left=[work[0]]
    right=[work[-1]]

    while len(work)>1:
        work=[
            (a+b)*Q(1,2)
            for a,b in zip(work,work[1:])
        ]

        left.append(work[0])
        right.append(work[-1])

    return left,list(reversed(right))

def hull(coeff):
    return I(
        min(c.L for c in coeff),
        max(c.U for c in coeff)
    )

def rational_range(expr,depth=5):
    expr=s.cancel(expr)

    numerator,denominator=s.fraction(expr)

    bn=bernstein(numerator)
    bd=bernstein(denominator)

    stack=[(bn,bd,0)]
    results=[]

    while stack:
        n,d,level=stack.pop()

        ni=hull(n)
        di=hull(d)

        denominator_safe=di.L>0 or di.U<0

        if level>=depth and denominator_safe:
            results.append(ni/di)
            continue

        if level>=10:
            raise ArithmeticError(
                "DENOMINATOR_SIGN_UNRESOLVED"
            )

        nl,nr=split(n)
        dl,dr=split(d)

        stack.append((nl,dl,level+1))
        stack.append((nr,dr,level+1))

    return I(
        min(r.L for r in results),
        max(r.U for r in results)
    )

print("\n=== EXACT BERNSTEIN ENGINE SELF-TEST ===")

xrange=rational_range(z,depth=2)

assert xrange.L==Q(2,3)
assert xrange.U==1

arange=rational_range(A,depth=2)

assert arange.L==Hd.L
assert arange.U==Hd.U

brange=rational_range(B,depth=2)

assert brange.L==Hdd.L
assert brange.U==Hdd.U

const=rational_range(s.Rational(7,3))

assert const.L==const.U==Q(7,3)

print("EXACT_BERNSTEIN_SELF_TEST := 4/4 PASS")

print("\n=== NORMALIZED SPECTRAL VARIABLE ===")

critical=s.Rational(437283,117200)

P=(
    3*(1-z)
    -6*(1-z)**2
    +s.Rational(631,200)*(1-z)**3
)

ty=s.cancel(critical*P/(3*z))

yc=s.Rational(231,631)

assert s.cancel(ty.subs(z,yc)-1)==0

print("ATOM_SPECTRAL_NORMALIZATION := PASS")

center={
    A:sr((Hd.L+Hd.U)/2),
    B:sr((Hdd.L+Hdd.U)/2)
}

print("\n=== EXACT RATIONAL KERNEL INTEGRATION ===")

integrals={}
certificates={}

for key in keys:

    print("\nKERNEL :=",key,flush=True)

    # Certify the canceled rational kernels are bounded
    # over the complete background box.
    atom_range=rational_range(atom[key],depth=0)
    band_range=rational_range(band[key])

    atom_range.show("ATOM_KERNEL_RANGE")
    band_range.show("BAND_KERNEL_RANGE")

    candidates=[
        Kstar*atom_range+Kband*band_range
    ]

    details=[{
        "method":"DIRECT_RANGE",
        "integral":candidates[0].record()
    }]

    central=s.cancel(band[key].subs(center))

    for degree in range(1,7):

        locations=[
            s.Rational(2,3)
            +s.Rational(j,3*degree)
            for j in range(degree+1)
        ]

        pairs=[
            (
                s.cancel(ty.subs(z,v)),
                s.cancel(central.subs(z,v))
            )
            for v in locations
        ]

        assert len({a for a,b in pairs})==degree+1

        approximation=s.interpolate(pairs,t)

        residual=s.cancel(
            band[key]-approximation.subs(t,ty)
        )

        error=rational_range(residual,depth=5)

        approximation_poly=s.Poly(
            approximation,t,domain=s.QQ
        )

        total=I(0)

        for (j,),c in approximation_poly.terms():
            total+=I(c)*moments[j]

        atom_correction=(
            atom_range-I(approximation.subs(t,1))
        )

        interval=(
            total
            +Kstar*atom_correction
            +Kband*error
        )

        candidates.append(interval)

        details.append({
            "degree":degree,
            "polynomial":str(approximation),
            "residual":error.record(),
            "integral":interval.record()
        })

        print("DEGREE :=",degree,flush=True)
        error.show("CERTIFIED_RESIDUAL")
        interval.show("CERTIFIED_KERNEL_INTEGRAL")

    lower=max(v.L for v in candidates)
    upper=min(v.U for v in candidates)

    assert lower<=upper,(
        "INCONSISTENT_EXACT_INTEGRALS",key
    )

    integrals[key]=I(lower,upper)

    certificates[key]={
        "intersection":integrals[key].record(),
        "candidates":details
    }

    integrals[key].show("FINAL_KERNEL_ENCLOSURE")

    (R/"PARTIAL.json").write_text(
        json.dumps(certificates,indent=2)+"\n"
    )

print("\n=== EXACT WITNESS ENERGY ENCLOSURE ===")

D=integrals["D"]
S=integrals["S"]+rho*Q(1,2)

A1=integrals["A1"]
A2=integrals["A2"]
A3=integrals["A3"]
A4=integrals["A4"]

term1=D
term2=-S*A1.square()
term3=A1*A2
term4=A3*A4

energy=term1+term2+term3+term4

term1.show("LOCAL_ENERGY_TERM")
term2.show("GLOBAL_QUADRATIC_TERM")
term3.show("FIRST_CROSS_TERM")
term4.show("SECOND_CROSS_TERM")

energy.show("RIGOROUS_ENERGY_ENCLOSURE")

negative=energy.U<0

classification=(
    "CONDITIONAL_RIGOROUS_NEGATIVE_ENERGY"
    if negative else
    "NEGATIVE_SIGN_UNRESOLVED"
)

report={
    "classification":classification,
    "kernel_certificates":certificates,
    "energy":energy.record(),
    "rigorous_negative_energy_enclosure":(
        "PASS_CONDITIONAL" if negative else "OPEN"
    ),
    "continuum_instability":(
        "CONDITIONAL_NEGATIVE_QUADRATIC_FORM"
        if negative else "NUMERICAL_CANDIDATE"
    ),
    "physical_action_confirmation":"OPEN",
    "operator_domain_confirmation":"OPEN",
    "joint_mass_momentum_limit":"OPEN",
    "independent_review":"NOT_RUN",
    "lean_verification":"NOT_RUN",
    "novelty":"NOT_ESTABLISHED"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("EXACT_KERNEL_INTEGRATIONS := 6/6 PASS")
print("RIGOROUS_NEGATIVE_ENERGY_ENCLOSURE :=",
      report["rigorous_negative_energy_enclosure"])

print("CLASSIFICATION :=",classification)

signal.alarm(0)
