import ast
import json
import os
import signal
import sympy as s
from pathlib import Path

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(600)

q=s.Rational

PRE=Path(os.environ["PRE"])
SRC=Path(os.environ["SRC"])/"original-principal.py"

def simp(x):
    return s.cancel(x)

class Jet:
    def __init__(self,v,d=0):
        self.v=s.sympify(v)
        self.d=s.sympify(d)

y,n,H,K,W,E,T=s.symbols("y n H K W E T")
z,r,b,m=s.symbols("z r b m",real=True)

x=1-y

P=3*x-6*x*x+q(631,200)*x**3
Q=3*x*x-2*x**3

J=y*y+q(31,200)*x*x
JP=1-4*x+q(631,200)*x*x
D=P-y*s.diff(P,y)

# Recover the exact original time-jet function.

raw=SRC.read_text()
tree=ast.parse(raw)

nodes=[
    node for node in tree.body
    if isinstance(node,ast.FunctionDef)
    and node.name=="local_jet"
]

assert len(nodes)==1

body=ast.get_source_segment(raw,nodes[0])

Path("original-local-jet.py").write_text(body+"\n")

exec(compile(body,str(SRC),"exec"),globals())

print("ORIGINAL_TIME_JET_RECOVERY := PASS",flush=True)

# Continuum background at the reference event.
# Hd=-r and Hdd=b are retained symbolically.

u=simp(3*z/P.subs(y,z))

dy_fixed=-3*y*y/(m*D)

ddy_fixed=s.diff(dy_fixed,y)*dy_fixed

dy=simp(dy_fixed.subs({y:z,m:u}))
ddy=simp(ddy_fixed.subs({y:z,m:u}))

Hd=-r
Hdd=b

hd_background=2*Hd
hdd_background=2*Hdd+hd_background**2/2

yd=simp(dy*hd_background)

ydd=simp(
    ddy*hd_background**2
    +dy*hdd_background
)

lapse=simp(z+yd)

nd=simp(yd+ydd-yd*Hd)

bg={"Hd":Hd,"Hdd":Hdd}

leaf={
    "K":s.Integer(1),
    "W":u,
    "y":z,
    "n":lapse,
    "yd":yd,
    "ydd":ydd,
    "nd":nd
}

# Reconstruct the original spatial Hessian.
# The Taylor coefficients use exponential
# spatial perturbations through second order.

eps=s.symbols("eps")
AV,BV=s.symbols("AV BV")

xl=1-y*(1+eps*AV+eps**2*AV**2/2)
xt=1-y*(1+eps*BV+eps**2*BV**2/2)

Pg=(
    xl+2*xt
    -2*(2*xl*xt+xt**2)
    +q(631,200)*xl*xt**2
)

Qg=2*xl*xt+xt**2-2*xl*xt**2

P2=s.expand(Pg).coeff(eps,2)
Q2=s.expand(Qg).coeff(eps,2)

spatial=s.Poly(
    s.expand(
        ((1-n)*P2+Q2).subs({
            AV:(T+2*E)/3,
            BV:(T-E)/3
        })
    ),
    E,T
)

# Formal symbols in the authenticated polynomial
# receipts are replaced by actual physical jets.

names=(
    "a f h w I pe pt pet t0 t2 lam "
    "ad fd hd wd Id ped ptd petd "
    "t0d t2d lamd t0dd t2dd"
)

symbols={
    name:s.Symbol(name,real=True)
    for name in names.split()
}

mapping={}

def put(name,expr,power):
    jet=local_jet(expr,power,bg,leaf)

    mapping[symbols[name]]=simp(jet.v)
    mapping[symbols[name+"d"]]=simp(jet.d)

put("a",y**3/(3*n),3)
put("f",n*y/2,1)
put("h",H*n/y,0)
put("w",u*y*y*J/(2*(n+y)),5)
put("I",u*n*y*JP,3)

put(
    "pe",
    u*spatial.coeff_monomial(E**2),
    3
)

put(
    "pt",
    u*spatial.coeff_monomial(T**2),
    3
)

put(
    "pet",
    u*spatial.coeff_monomial(E*T),
    3
)

put("lam",u*y*J,3)

for name,expr,power in [
    ("t0",y*y*(-H+u*JP/(3*H)),3),
    ("t2",2*y*y/(9*H),1)
]:
    put(name,expr,power)

    jet=local_jet(
        expr,power,bg,leaf,True
    )

    assert simp(
        jet.v-mapping[symbols[name+"d"]]
    )==0

    mapping[symbols[name+"dd"]]=simp(jet.d)

assert len(mapping)==len(symbols)

Path("PHYSICAL_JETS.json").write_text(
    json.dumps({
        str(key):str(value)
        for key,value in mapping.items()
    },indent=2)+"\n"
)

print("PHYSICAL_JET_SUBSTITUTION := PASS",flush=True)

def coefficient(file,power):
    data=json.loads((PRE/file).read_text())

    return s.sympify(
        data.get(str(power),"0"),
        locals=symbols
    )

def physical(expr):
    unknown=expr.free_symbols-set(mapping)

    assert not unknown,(
        "UNKNOWN_FORMAL_SYMBOLS",
        str(unknown)
    )

    return simp(expr.xreplace(mapping))

# First authenticate the reconstructed determinant
# against the previously established physical one.

a=mapping[symbols["a"]]
w=mapping[symbols["w"]]

R=simp(
    u*u*J.subs(y,z)*D.subs(y,z)/36
)

for power,expected in [
    (4,a*w/9),
    (2,a*R),
    (0,w*R)
]:
    actual=physical(
        coefficient("determinant.json",power)
    )

    assert simp(actual-expected)==0,(
        "DETERMINANT_CORRESPONDENCE",power
    )

    print(
        "PHYSICAL_DETERMINANT",
        power,":= PASS",flush=True
    )

# Exact coefficient extraction.
#
# Test rational identities at several exact
# backgrounds first to expose counterexamples
# before expensive unrestricted simplification.


print("=== COMPACT PHYSICAL CANCELLATIONS ===",flush=True)

def v(name):
    return mapping[symbols[name]]

def check(name,expr):
    result=s.cancel(expr)

    Path(name+".txt").write_text(
        str(result)+"\n"
    )

    if result!=0:
        print(name,":= NONZERO",flush=True)
        print(result,flush=True)
        raise SystemExit(2)

    print(name,":= PASS",flush=True)

# Exact trace-velocity identity and derivative.

check(
    "TRACE_VELOCITY_IDENTITY",
    v("t2")-4*v("f")/(9*v("h"))
)

check(
    "TRACE_VELOCITY_DERIVATIVE",
    v("t2d")
    -q(4,9)*(
        v("fd")/v("h")
        -v("f")*v("hd")/v("h")**2
    )
)

# ag = ZA(k=0)/(6 Hl)
#
# Since e=3a/2:
#
# ag = 3a Hl/2 + I/(6 Hl).

ag=s.cancel(
    q(3,2)*v("a")*v("h")
    +v("I")/(6*v("h"))
)

agd=s.cancel(
    q(3,2)*(
        v("ad")*v("h")
        +v("a")*v("hd")
    )
    +v("Id")/(6*v("h"))
    -v("I")*v("hd")/(6*v("h")**2)
)

U=s.cancel(
    v("pt")
    -q(9,2)*v("a")*v("h")**2
    -v("t0d")/2
)

V=v("pet")

check(
    "COMPACT_SPATIAL_CANCELLATION",
    agd+U+V+v("pe")
)

# The leading residual trace denominator.

j=s.cancel(
    2*v("f")/(9*v("a")*v("h"))
)

R2=s.cancel(
    2*v("f")/9-v("t2d")/2
)

den=s.cancel(
    v("w")*j*j+R2
)

check(
    "TRACE_DENOMINATOR_IDENTITY",
    den-v("w")/9
)

# Preserve compact expressions for the
# subsequent normalized Schur limit.

expressions={
    "ag":ag,
    "ag_derivative":agd,
    "U":U,
    "V":V,
    "j":j,
    "R2":R2,
    "den":den
}

for name,expr in expressions.items():
    Path(name+".txt").write_text(
        str(expr)+"\n"
    )

record={
    "physical_determinant_correspondence":"PASS",
    "trace_velocity_identity":"PASS",
    "trace_velocity_derivative":"PASS",
    "compact_spatial_cancellation":"PASS",
    "trace_denominator_identity":"PASS",
    "expanded_c10_correspondence":"OPEN",
    "global_spatial_assembly":"OPEN",
    "localized_convergence":"OPEN",
    "negative_energy_transfer":"CONDITIONAL",
    "independent_physical_completeness":"OPEN",
    "merge_gate":"CLOSED",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(record,indent=2)+"\n"
)

signal.alarm(0)

print("COMPACT_CANCELLATION_PACKAGE := PASS")
print("MERGE_GATE := CLOSED")
