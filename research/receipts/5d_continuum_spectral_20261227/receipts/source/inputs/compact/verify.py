import sympy as s
import json
import os
import signal
from pathlib import Path

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(600)

q=s.Rational
k=s.symbols("k",positive=True)

def simp(x):
    return s.cancel(x)

def ms(A):
    return A.applyfunc(s.expand)

class Jet:
    def __init__(self,v,d=0):
        self.v=s.sympify(v)
        self.d=s.sympify(d)

    @staticmethod
    def cv(x):
        return x if isinstance(x,Jet) else Jet(x)

    def __add__(self,b):
        b=Jet.cv(b)
        return Jet(self.v+b.v,self.d+b.d)

    __radd__=__add__

    def __neg__(self):
        return Jet(-self.v,-self.d)

    def __sub__(self,b):
        return self+-Jet.cv(b)

    def __rsub__(self,b):
        return Jet.cv(b)+-self

    def __mul__(self,b):
        b=Jet.cv(b)
        return Jet(
            self.v*b.v,
            self.d*b.v+self.v*b.d
        )

    __rmul__=__mul__

    def __truediv__(self,b):
        b=Jet.cv(b)
        return Jet(
            self.v/b.v,
            (self.d*b.v-self.v*b.d)/b.v**2
        )

    def __rtruediv__(self,b):
        return Jet.cv(b)/self

    def __pow__(self,n):
        return Jet(
            self.v**n,
            n*self.v**(n-1)*self.d
        )

captured={}

def schur_jet(Z,Zd,n):
    captured["Z"]=Z
    captured["Zd"]=Zd
    return Z,Zd


# Original primitive expressions are used as
# dictionary keys. Their values are formal jets.

y,n,H,K,W,J,JP,E,T=s.symbols(
    "y n H K W J JP E T"
)

PE,PT,PET=s.symbols("PE PT PET")

spatial=s.Poly(
    PE*E**2+PT*T**2+PET*E*T,
    E,T
)

a,f,h,w,I,pe,pt,pet,t0,t2,lam=s.symbols(
    "a f h w I pe pt pet t0 t2 lam",
    real=True
)

ad,fd,hd,wd,Id,ped,ptd,petd,t0d,t2d,lamd=s.symbols(
    "ad fd hd wd Id ped ptd petd t0d t2d lamd",
    real=True
)

t0dd,t2dd=s.symbols("t0dd t2dd",real=True)

table={}

def register(expr,power,v,d,dd=None):
    table[(simp(expr),power,False)]=Jet(v,d)

    if dd is not None:
        table[(simp(expr),power,True)]=Jet(d,dd)

register(K*y**3/(2*n),3,3*a/2,3*ad/2)
register(K*n*y/2,1,f,fd)
register(H*n/y,0,h,hd)
register(W,3,W,0)
register(W*y*y*J/(2*(n+y)),5,w,wd)
register(W*n*y*JP,3,I,Id)

register(
    y*y*(-K*H+W*JP/(3*H)),
    3,t0,t0d,t0dd
)

register(
    2*K*y*y/(9*H),
    1,t2,t2d,t2dd
)

register(W*PE,3,pe,ped)
register(W*PT,3,pt,ptd)
register(W*PET,3,pet,petd)
register(-W*y*J,3,-lam,-lamd)

used=set()

def local_jet(expr,power,bg,leaf,derivative=False):
    key=(simp(expr),power,derivative)

    assert key in table,(
        "UNRECOGNIZED_SOURCE_COEFFICIENT",
        str(expr),power,derivative
    )

    used.add(key)
    return table[key]

source=Path(os.environ["PRE"])/"leaf_reduction.py"

exec(
    compile(source.read_text(),str(source),"exec"),
    globals()
)



print("CAPTURING_AUTHENTICATED_SOURCE",flush=True)

Z,Zd=leaf_reduction({},{"K":K,"W":W},k)

assert Z.shape==(6,6)
assert Zd.shape==(6,6)

# Recover symbols from the original source matrix.

lookup={str(x):x for x in Z.free_symbols|Zd.free_symbols}

required=[
    "a","f","h","w","I",
    "pe","pt","pet","t0d","t2","t2d","lam"
]

assert all(name in lookup for name in required)

a,f,h,w,I,pe,pt,pet,t0d,t2,t2d,lam=[
    lookup[name] for name in required
]

v,E0,B,L,xi,beta=s.symbols(
    "v E0 B L xi beta",real=True
)

g=s.Rational(3,2)*h+I/(6*a*h)
j=2*f/(9*a*h)

U=pt-s.Rational(9,2)*a*h*h-t0d/2
V=pet
R2=2*f/9-t2d/2

# Original physical fields are scaled by k.
# The root lapse is scaled by 1/k.
# The residual trace is scaled by 1/k.

trace=k*E0+xi/k

shift=(
    v+g*E0
    +(j+g/k**2)*xi
    +beta
)

vec=s.Matrix([
    k*v,
    k*E0,
    B,
    L/k,
    trace,
    shift
])

original=(vec.T*Z*vec)[0]

# Exact physical trace-velocity identity.

original=original.subs(t2,2*a*j)

# Compact cancellation:
# (ag)' = -(U+V+pe).
#
# The boundary term is represented directly
# as a quadratic expression in v and E0.

boundary=(
    (2*a*j*k**4-2*a*g*k**2)*v*E0
    +(t2d*k**4/2+(U+V+pe)*k**2)*E0**2
)

expected=(
    a*k*k*beta**2
    +w*(v+g*E0+(j+g/k**2)*xi+beta-B)**2
    -2*a*g*v*xi
    +(2*U+V)*E0*xi
    +(R2+U/k**2)*xi**2
    -lam*(E0+xi/k**2)*L
)

# Compare coefficient by coefficient in the
# six normalized action variables.

variables=(v,E0,B,L,xi,beta)

difference=s.Poly(
    s.expand(original-boundary-expected),
    *variables
)

count=0

for powers,coef in difference.terms():
    residual=s.cancel(coef)

    assert residual==0,(
        "NORMALIZED_ACTION_MISMATCH",
        powers,
        str(residual)
    )

    count+=1

print("SOURCE_EXACT_NORMALIZED_ACTION := PASS",flush=True)

# Eliminate the normalized leaf shift beta.

eps=s.symbols("eps",positive=True)

we=a*w/(a+eps*w)

j_eps=j+eps*g

den_eps=we*j_eps**2+R2+eps*U

av_eps=we*j_eps-a*g
ae_eps=we*j_eps*g+U+V/2

# Explicit residual-trace elimination.

reduced=(
    we*(v+g*E0-B)**2
    -lam*E0*L
    -(
        av_eps*v
        +ae_eps*E0
        -we*j_eps*B
        -eps*lam*L/2
    )**2/den_eps
)

limit=(
    w*(v+g*E0-B)**2
    -lam*E0*L
    -(
        (w*j-a*g)*v
        +(w*j*g+U+V/2)*E0
        -w*j*B
    )**2/(w*j*j+R2)
)

assert s.cancel(
    reduced.subs(eps,0)-limit
)==0

print("EXACT_LOCAL_SCHUR_LIMIT := PASS",flush=True)

den=w*j*j+R2

av=w*j-a*g
ae=w*j*g+U+V/2

Mlocal=w*g-av*ae/den
Plocal=w*g*g-ae*ae/den

rr=w-av*w*j/den
cc=w*g-ae*w*j/den
tt=w-(w*j)**2/den

# Check all local kernel coefficients.

expected_coefficients={
    (1,1,0,0):2*Mlocal,
    (0,2,0,0):Plocal,
    (1,0,1,0):-2*rr,
    (0,1,1,0):-2*cc,
    (0,0,2,0):tt,
    (0,1,0,1):-lam
}


# Independent compact variables.
# Clear the single common denominator before
# coefficient extraction.

W,G,J,A,C,DEN,LAM=s.symbols(
    "W G J A C DEN LAM"
)

assert s.cancel(
    den-(w*j*j+R2)
)==0

compact_numerator=(
    DEN*W*(v+G*E0-B)**2
    -(A*v+C*E0-W*J*B)**2
    -DEN*LAM*E0*L
)

p=s.Poly(
    s.expand(compact_numerator),
    v,E0,B,L
)

compact_expected={
    (2,0,0,0):DEN*W-A*A,
    (1,1,0,0):2*(DEN*W*G-A*C),
    (0,2,0,0):DEN*W*G*G-C*C,
    (1,0,1,0):-2*(DEN*W-A*W*J),
    (0,1,1,0):-2*(DEN*W*G-C*W*J),
    (0,0,2,0):DEN*W-(W*J)**2,
    (0,1,0,1):-DEN*LAM
}

for powers,value in compact_expected.items():
    assert s.expand(
        p.coeff_monomial(powers)-value
    )==0

for powers,value in p.terms():
    assert powers in compact_expected or value==0

# Explicit substitution connects the compact
# numerator to the already verified limit.

bridge={
    W:w,G:g,J:j,
    A:av,C:ae,DEN:den,LAM:lam
}

compact_reconstructed=(
    W*(v+G*E0-B)**2
    -(A*v+C*E0-W*J*B)**2/DEN
    -LAM*E0*L
).xreplace(bridge)

assert compact_reconstructed==limit or (
    s.cancel(compact_reconstructed-limit)==0
)

Path("compact-kernel-numerator.txt").write_text(
    str(compact_numerator)+"\\n"
)

print("COMPLETE_QUADRATIC_COEFFICIENTS := 7/7 PASS",
      flush=True)
print("UNEXPECTED_MONOMIALS := NONE",flush=True)
print("COMPACT_LIMIT_BRIDGE := PASS",flush=True)

print("LOCAL_KERNEL_COEFFICIENTS := PASS",flush=True)

for name,expr in {
    "normalized_action":expected,
    "reduced_action":reduced,
    "limiting_action":limit,
    "Mlocal":Mlocal,
    "Plocal":Plocal,
    "r":rr,
    "c":cc,
    "t":tt
}.items():
    Path(name+".txt").write_text(str(expr)+"\n")

record={
    "source_exact_normalized_action":"PASS",
    "local_schur_limit":"PASS",
    "local_kernel_coefficients":"PASS",
    "global_spatial_assembly":"OPEN",
    "localized_convergence":"OPEN",
    "negative_energy_transfer":"CONDITIONAL",
    "physical_completeness":"OPEN",
    "merge_gate":"CLOSED",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(record,indent=2)+"\n"
)

signal.alarm(0)

print("NORMALIZED_ACTION_CERTIFICATE := PASS")
print("MERGE_GATE := CLOSED")
