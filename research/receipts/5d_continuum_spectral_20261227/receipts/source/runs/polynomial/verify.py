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


print("EXECUTING_ORIGINAL_SOURCE_CAPTURE",flush=True)

Z,Zd=leaf_reduction({},{"K":K,"W":W},k)

assert Z.shape==(6,6)
assert Zd.shape==(6,6)

print("ORIGINAL_SOURCE_CAPTURE := PASS",flush=True)

A=Z[:4,:4]
B=Z[:4,4:]
D=Z[4:,4:]

Ad=Zd[:4,:4]
Bd=Zd[:4,4:]
Dd=Zd[4:,4:]

# For a symmetric 2x2 auxiliary matrix,
# the adjugate is linear in its entries.

def adj2(M):
    return s.Matrix([
        [M[1,1],-M[0,1]],
        [-M[1,0],M[0,0]]
    ])

adj=adj2(D)
adjd=adj2(Dd)

delta=s.expand(
    D[0,0]*D[1,1]-D[0,1]*D[1,0]
)

deltad=s.expand(
    Dd[0,0]*D[1,1]
    +D[0,0]*Dd[1,1]
    -Dd[0,1]*D[1,0]
    -D[0,1]*Dd[1,0]
)

def poly(expr):
    return s.Poly(s.expand(expr),k)

dp=poly(delta)
ddp=poly(deltad)

assert dp.degree()==4
assert ddp.degree()<=4

print("AUXILIARY_POLYNOMIAL_DEGREE := PASS",flush=True)

def numerator(i,j):
    return poly(
        A[i,j]*delta
        -(B[i,:]*adj*B[j,:].T)[0]
    )

def numerator_derivative(i,j):
    return poly(
        Ad[i,j]*delta
        +A[i,j]*deltad
        -(Bd[i,:]*adj*B[j,:].T)[0]
        -(B[i,:]*adjd*B[j,:].T)[0]
        -(B[i,:]*adj*Bd[j,:].T)[0]
    )

records={}

def save_poly(name,p):
    coefficients={
        str(power[0]):str(s.factor(c))
        for power,c in p.terms()
    }

    Path(name+".json").write_text(
        json.dumps(coefficients,indent=2)+"\n"
    )

    records[name]={
        "degree":str(p.degree()),
        "coefficient_count":len(coefficients)
    }

    print(
        name.upper(),
        "DEGREE :=",p.degree(),
        flush=True
    )

save_poly("determinant",dp)
save_poly("determinant_derivative",ddp)

N={}
Nd={}

for i in range(4):
    for j in range(i,4):

        N[i,j]=numerator(i,j)
        Nd[i,j]=numerator_derivative(i,j)

        save_poly(f"N_{i}_{j}",N[i,j])
        save_poly(f"Nd_{i}_{j}",Nd[i,j])

# Spatial combination without forming a rational
# matrix or expanding the denominator squared.

spatial_num=(
    Nd[0,1]*dp
    -N[0,1]*ddp
    -N[1,1]*dp
)*poly(k*k)

save_poly("local_spatial_numerator",spatial_num)

den_degree=2*dp.degree()

print(
    "LOCAL_SPATIAL_DENOMINATOR_DEGREE :=",
    den_degree
)

excess={}

for (power,),coef in spatial_num.terms():
    if power>den_degree:
        reduced=s.factor(coef)

        if reduced!=0:
            excess[str(power)]=str(reduced)

Path("EXCESS_MOMENTUM_COEFFICIENTS.json").write_text(
    json.dumps(excess,indent=2)+"\n"
)

print(
    "EXCESS_MOMENTUM_COEFFICIENTS :=",
    len(excess)
)

result={
    "original_source_capture":"PASS",
    "polynomial_schur_representation":"PASS",
    "auxiliary_denominator_degree":int(dp.degree()),
    "local_spatial_denominator_degree":int(den_degree),
    "local_spatial_numerator_degree":
        str(spatial_num.degree()),
    "excess_coefficients":excess,
    "background_cancellation":
        "REQUIRED" if excess else "NOT_REQUIRED_LOCALLY",
    "global_spatial_assembly":"OPEN",
    "localized_convergence":"OPEN",
    "negative_energy_transfer":"CONDITIONAL",
    "physical_completeness":"OPEN",
    "merge_gate":"CLOSED",
    "repository_modification":"NONE",
    "records":records
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

signal.alarm(0)

print("POLYNOMIAL_SCHUR_EXTRACTION := PASS")
print("MERGE_GATE := CLOSED")
