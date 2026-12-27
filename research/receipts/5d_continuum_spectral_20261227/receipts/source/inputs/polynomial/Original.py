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
    return A.applyfunc(simp)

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

    A=Z[:n,:n]
    B=Z[:n,n:]
    D=Z[n:,n:]

    Ad=Zd[:n,:n]
    Bd=Zd[:n,n:]
    Dd=Zd[n:,n:]

    det=simp(D.det())
    Di=D.adjugate()/det

    R=ms(A-B*Di*B.T)

    Rd=ms(
        Ad-Bd*Di*B.T
        -B*Di*Bd.T
        +B*Di*Dd*Di*B.T
    )

    return R,Rd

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

print("EXECUTING_ORIGINAL_LEAF_REDUCTION",flush=True)

R,Rd=leaf_reduction({},{"K":K,"W":W},k)

print("ORIGINAL_LEAF_REDUCTION := PASS",flush=True)

assert R==R.T
assert Rd==Rd.T

print("REDUCED_MATRIX_SYMMETRY := PASS",flush=True)

# Preserve exact expressions before taking limits.

for name,A in {
    "original_matrix":captured["Z"],
    "original_derivative":captured["Zd"],
    "reduced_matrix":R,
    "reduced_derivative":Rd
}.items():
    Path(name+".txt").write_text(str(A)+"\n")

# Audit the exact local spatial combination.
# Global root corrections are intentionally
# not included in this local expression.

C=simp(k*k*(Rd[0,1]-R[1,1]))

Path("local_spatial_expression.txt").write_text(
    str(C)+"\n"
)

def degree(expr):
    num,den=s.fraction(simp(expr))

    if num==0:
        return -1000

    return int(
        s.degree(num,k)-s.degree(den,k)
    )

def leading(expr):
    num,den=s.fraction(simp(expr))

    if num==0:
        return s.Integer(0)

    return simp(
        s.Poly(num,k).LC()/s.Poly(den,k).LC()
    )

targets={
    "kinetic":k**4*R[0,0],
    "local_spatial":C,
    "velocity_root_shift":k*k*R[0,2],
    "velocity_root_lapse":k*R[0,3],
    "field_root_shift":k*R[1,2],
    "field_root_lapse":R[1,3],
    "root_shift_shift":R[2,2],
    "root_shift_lapse":R[2,3]/k,
    "root_lapse_lapse":R[3,3]/k**2
}

results={}

for name,expr in targets.items():
    expr=simp(expr)
    order=degree(expr)
    lc=leading(expr)

    results[name]={
        "generic_momentum_order":order,
        "leading_coefficient":str(lc),
        "status":(
            "FINITE_GENERIC_LIMIT"
            if order<=0
            else "BACKGROUND_CANCELLATION_REQUIRED"
        )
    }

    print(
        name.upper(),
        "ORDER :=",order,
        results[name]["status"],
        flush=True
    )

    Path(name+".txt").write_text(
        str(expr)+"\n"
    )

    Path(name+"-leading.txt").write_text(
        str(lc)+"\n"
    )

result={
    "original_leaf_execution":"PASS",
    "primitive_source_calls":len(used),
    "generic_orders":results,
    "physical_background_cancellations":"OPEN",
    "global_root_spatial_correction":"OPEN",
    "localized_spatial_convergence":"OPEN",
    "negative_energy_transfer":"CONDITIONAL",
    "independent_physical_completeness":"OPEN",
    "merge_gate":"CLOSED",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

signal.alarm(0)

print("EXACT_LOCAL_SOURCE_EXECUTION := PASS")
print("MERGE_GATE := CLOSED")
