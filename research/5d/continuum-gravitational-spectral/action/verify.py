import ast
import json
import os
import signal
import time
from pathlib import Path

import sympy as s

start=time.monotonic()

R=Path(os.environ["R"])
Cpath=Path(os.environ["C"])
Apath=Path(os.environ["A"])
Hpath=Path(os.environ["H"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(300)

checks=0
records=[]

def check(name,test):
    global checks
    assert bool(test),name
    checks+=1
    print(name,":= PASS",flush=True)

def simp(v):
    return s.cancel(v)

def ms(A):
    return A.applyfunc(simp)

def eq(name,a,b):
    if isinstance(a,s.MatrixBase):
        check(name,all(
            simp(v)==0 for v in a-b
        ))
    else:
        check(name,simp(a-b)==0)

q=s.Rational

print("SYMPY_VERSION :=",s.__version__)

print("\n=== RECOVER VERIFIED TIME-DERIVATIVE ENGINE ===")

tree=ast.parse(
    (Hpath/"verify.py").read_text()
)

nodes=[
    node for node in tree.body
    if (
        isinstance(node,ast.ClassDef)
        and node.name=="Jet"
    )
    or (
        isinstance(node,ast.FunctionDef)
        and node.name=="schur_jet"
    )
]

check(
    "VERIFIED_TIME_DERIVATIVE_ENGINE_RECOVERY",
    {n.name for n in nodes}
    =={"Jet","schur_jet"}
)

exec(
    compile(
        ast.Module(
            body=nodes,
            type_ignores=[]
        ),
        str(Hpath/"verify.py"),
        "exec"
    ),
    globals()
)

y,n,H=s.symbols("y n H",positive=True)

wave=s.symbols("k",positive=True)

sigma=s.symbols("sigma",real=True)

alpha=-2
beta=q(631,200)

x=1-y

P=3*x+3*alpha*x*x+beta*x**3
Q=3*x*x+alpha*x**3

J=y*y+q(31,200)*(1-y)**2

JP=1+2*alpha*x+beta*x*x

D=s.factor(P-y*s.diff(P,y))

yc=q(231,631)

print("\n=== GENERAL SCALAR SPATIAL HESSIAN ===")

rl,rt=s.symbols("rl rt",positive=True)

A,B,E,T=s.symbols("A B E T",real=True)

xl=1-rl
xt=1-rt

Pg=(
    xl+2*xt
    +alpha*(2*xl*xt+xt**2)
    +beta*xl*xt**2
)

Qg=(
    2*xl*xt+xt**2
    +alpha*xl*xt**2
)

def second(f):

    return (
        y*f.diff(rl).subs({rl:y,rt:y})*A*A
        +y*f.diff(rt).subs({rl:y,rt:y})*B*B
        +y*y*f.diff(rl,2).subs({rl:y,rt:y})*A*A
        +2*y*y*f.diff(rl,rt).subs({rl:y,rt:y})*A*B
        +y*y*f.diff(rt,2).subs({rl:y,rt:y})*B*B
    )/2

P2=second(Pg).subs({
    A:(T+2*E)/3,
    B:(T-E)/3
})

Q2=second(Qg).subs({
    A:(T+2*E)/3,
    B:(T-E)/3
})

spatial=s.Poly(
    s.expand((1-n)*P2+Q2),
    E,T
)

print("\n=== GENERAL EXACT BACKGROUND TIME JETS ===")

def background(p,ys,weights):

    masses=[
        simp(3*yi/P.subs(y,yi))
        for yi in ys
    ]

    W=[
        Ki*ui
        for Ki,ui in zip(weights,masses)
    ]

    yh=[]
    yhh=[]

    for yi,ui in zip(ys,masses):

        first=-3*y*y/(ui*D)

        yh.append(
            simp(first.subs(y,yi))
        )

        yhh.append(
            simp(
                s.diff(first,y).subs(y,yi)
                *yh[-1]
            )
        )

    F=1+sum(
        wi*(P+Q).subs(y,yi)/(3*p)
        for wi,yi in zip(W,ys)
    )

    Fp=1+sum(
        wi*s.diff(P+Q,y).subs(y,yi)*dy/(3*p)
        for wi,yi,dy in zip(W,ys,yh)
    )

    Fpp=sum(
        wi*(
            s.diff(P+Q,y,2).subs(y,yi)*dy**2
            +s.diff(P+Q,y).subs(y,yi)*ddy
        )/(3*p)
        for wi,yi,dy,ddy in zip(W,ys,yh,yhh)
    )

    assert F>0 and Fp>0

    response=simp(F/Fp)

    hd=-3*response

    Hd=hd/2

    hdd=-3*(
        Hd*response
        +(1-F*Fpp/Fp**2)*hd
    )

    Hdd=hdd/2-hd**2/4

    rho=3*p*F

    leaves=[]

    for yi,Ki,ui,wi,dy,ddy in zip(
        ys,weights,masses,W,yh,yhh
    ):

        yd=dy*hd

        ydd=ddy*hd**2+dy*hdd

        ni=yi+yd

        nd=yd+ydd-yd*Hd

        assert ni>0

        leaves.append({
            "y":yi,
            "yd":yd,
            "ydd":ydd,
            "n":ni,
            "nd":nd,
            "K":Ki,
            "u":ui,
            "W":wi
        })

    return {
        "p":p,
        "rho":rho,
        "Hd":Hd,
        "Hdd":Hdd,
        "q":-1-Hd,
        "leaves":leaves
    }

def local_jet(
    expr,power,bg,leaf,
    derivative=False
):

    expr=s.sympify(expr)

    vals={
        y:leaf["y"],
        n:leaf["n"],
        H:s.Integer(1)
    }

    yd=leaf["yd"]
    nd=leaf["nd"]

    Hd=bg["Hd"]

    def val(f):
        return simp(f.subs(vals))

    f0=val(expr)

    first=(
        val(expr.diff(y))*yd
        +val(expr.diff(n))*nd
        +val(expr.diff(H))*Hd
    )

    total_first=power*f0+first

    if not derivative:

        return Jet(f0,total_first)

    # Second derivatives are needed only for the
    # integrated trace terms. Their coefficients
    # are independent of the leaf lapse ratio.

    assert not expr.has(n)

    ydd=leaf["ydd"]
    Hdd=bg["Hdd"]

    second=(
        val(expr.diff(y,2))*yd**2
        +2*val(expr.diff(y,H))*yd*Hd
        +val(expr.diff(H,2))*Hd**2
        +val(expr.diff(y))*ydd
        +val(expr.diff(H))*Hdd
    )

    total_second=(
        (power**2+power*Hd)*f0
        +2*power*first
        +second
    )

    return Jet(total_first,total_second)

print("\n=== LOCAL LEAF CONSTRAINT REDUCTION ===")

def leaf_reduction(bg,leaf,k):

    K=leaf["K"]
    W=leaf["W"]

    def local(expr,power=0,derivative=False):

        return local_jet(
            expr,power,bg,leaf,derivative
        )

    e=local(K*y**3/(2*n),3)

    f=local(K*n*y/2,1)

    Hl=local(H*n/y)

    g=local(W,3)

    w=local(
        W*y*y*J/(2*(n+y)),
        5
    )

    I=local(W*n*y*JP,3)

    ZA=6*e*Hl**2+f*(4*k*k/3)+I

    ZB=f*(-4*k*k/3)

    tau0=y*y*(-K*H+W*JP/(3*H))

    tauk=2*K*y*y/(9*H)

    tau_dot=(
        local(tau0,3,True)
        +local(tauk,1,True)*k*k
    )

    zeta=-local(tauk,1)*k*k

    zeta_dot=-local(tauk,1,True)*k*k

    # Local variables:
    #
    # 0 leaf physical velocity
    # 1 leaf physical field
    # 2 root shift
    # 3 root lapse
    # 4 residual leaf trace
    # 5 leaf shift
    #
    # Eliminate only the last two variables here.

    Z=s.zeros(6)
    Zd=s.zeros(6)

    def unit(i):
        v=s.zeros(6,1)
        v[i]=1
        return v

    def add(c,M):
        nonlocal Z,Zd

        c=Jet.cv(c)

        Z+=c.v*M
        Zd+=c.d*M

    def square(c,v):
        add(c,v*v.T)

    def cross(c,u,v):
        add(c,(u*v.T+v*u.T)/2)

    v=unit(0)
    Efield=unit(1)

    rootshift=unit(2)
    rootlapse=unit(3)

    trace=unit(4)
    shift=unit(5)

    square(e*q(2,3),v-k*shift)

    square(w,shift-rootshift)

    source=[
        (ZA,trace),
        (ZB,Efield)
    ]

    for i,(ci,vi) in enumerate(source):

        square(
            ci*ci/(24*e*Hl**2),
            vi
        )

        for cj,vj in source[i+1:]:

            cross(
                2*ci*cj/(24*e*Hl**2),
                vi,vj
            )

        cross(
            ci*(-k)/(3*Hl),
            vi,shift
        )

    square(-3*e*Hl**2,trace)

    square(
        f*(2*k*k/9),
        trace-Efield
    )

    square(
        local(
            W*spatial.coeff_monomial(E**2),
            3
        ),
        Efield
    )

    square(
        local(
            W*spatial.coeff_monomial(T**2),
            3
        ),
        trace
    )

    cross(
        local(
            W*spatial.coeff_monomial(E*T),
            3
        ),
        Efield,trace
    )

    square(-tau_dot/2,trace)

    cross(-zeta,trace,v)

    cross(-zeta_dot,trace,Efield)

    # Keep the root lapse as a global variable.
    # Its source has only the leaf trace here.

    cross(
        local(-W*y*J,3),
        trace,rootlapse
    )

    # Root lapse is not eliminated until after
    # every individual leaf has been reduced.

    return schur_jet(
        ms(Z),ms(Zd),4
    )

def full_reduction(bg,k):

    p=bg["p"]
    rho=bg["rho"]

    leaves=bg["leaves"]

    N=len(leaves)+1

    # Physical velocities, physical fields,
    # root shift, root lapse.

    dim=2*N+2

    Z=s.zeros(dim)
    Zd=s.zeros(dim)

    rootshift=2*N
    rootlapse=2*N+1

    for i,leaf in enumerate(leaves):

        local,locald=leaf_reduction(
            bg,leaf,k
        )

        indices=[
            i,
            N+i,
            rootshift,
            rootlapse
        ]

        for j in range(4):
            for l in range(4):

                Z[indices[j],indices[l]]+=local[j,l]

                Zd[indices[j],indices[l]]+=locald[j,l]

    def unit(i):

        v=s.zeros(dim,1)
        v[i]=1
        return v

    def add(c,M):

        nonlocal Z,Zd

        c=Jet.cv(c)

        Z+=c.v*M
        Zd+=c.d*M

    def square(c,v):
        add(c,v*v.T)

    def cross(c,u,v):
        add(c,(u*v.T+v*u.T)/2)

    b0=unit(rootshift)
    L0=unit(rootlapse)

    dustv=unit(N-1)
    dustq=unit(2*N-1)

    e0=Jet(p/2,3*p/2)

    H0=Jet(1,bg["Hd"])

    dust=Jet(rho/2,rho)

    # Root EH scalar action before lapse removal:
    #
    # -4*e0*H0*k*b0*L0
    # -6*e0*H0^2*L0^2

    cross(-4*e0*H0*k,b0,L0)

    square(-6*e0*H0**2,L0)

    square(dust,dustv+b0)

    cross(Jet(rho*k),dustq,L0)

    print("ELIMINATING_FINAL_TWO_ROOT_CONSTRAINTS")

    reduced,rd=schur_jet(
        ms(Z),ms(Zd),2*N
    )

    return {
        "K":reduced[:N,:N],
        "M":reduced[:N,N:],
        "P":reduced[N:,N:],
        "Kd":rd[:N,:N],
        "Md":rd[:N,N:]
    }

print("\n=== EXACT PREVIOUS FULL ACTION REPLAY ===")

synthetic=json.loads(
    (Apath/"VERIFICATION.json").read_text()
)

ref=next(
    c for c in synthetic["cases"]
    if c["metrics"]==2
    and c["massless_weight"]=="1/5"
    and c["wave"]=="1"
)

bg=background(
    q(1,5),
    [yc],
    [q(4,5)]
)

reduced=full_reduction(bg,q(1))

for key,name in (
    ("K","kinetic_matrix"),
    ("M","velocity_field_matrix"),
    ("P","field_hessian")
):

    expected=s.Matrix([
        [q(v) for v in row]
        for row in ref[name]
    ])

    eq(
        "LOCAL_ROOT_REDUCTION_"+key+"_REPLAY",
        reduced[key],expected
    )

print("\n=== SPECTRUM-DERIVED FINITE ACTION REPLAY ===")

spectral=json.loads(
    (Cpath/"VERIFICATION.json").read_text()
)

backgrounds={}

for case in spectral["cases"]:

    N=case["metrics"]
    kval=q(case["wave"])

    ys=[
        q(v)
        for v in case["rational_scale_ratios"]
    ]

    weights=[
        q(v)
        for v in case["rational_kinetic_weights"]
    ]

    if N not in backgrounds:

        backgrounds[N]=background(
            q(1,5),ys,weights
        )

    bg=backgrounds[N]

    reduced=full_reduction(bg,kval)

    expected=s.Matrix([
        [q(v) for v in row]
        for row in case["kinetic_matrix"]
    ])

    tag=f"{N}_{kval}"

    eq(
        "EXACT_SPECTRAL_LOCAL_REDUCTION_"+tag,
        reduced["K"],expected
    )

print("\n=== SPECTRAL PRINCIPAL OPERATOR ===")

def at_infinity(expr):

    expr=s.cancel(expr)

    if expr==0:
        return s.Integer(0)

    numerator,denominator=s.fraction(expr)

    a=s.Poly(numerator,wave)
    b=s.Poly(denominator,wave)

    if a.degree()<b.degree():
        return s.Integer(0)

    if a.degree()==b.degree():
        return s.cancel(a.LC()/b.LC())

    return None

def matrix_limit(A):

    result=s.zeros(A.rows,A.cols)

    for i in range(A.rows):
        for j in range(A.cols):

            limit=at_infinity(A[i,j])

            if limit is None:
                return None

            result[i,j]=limit

    return result

def serialize(M):

    return [
        [
            str(M[i,j])
            for j in range(M.cols)
        ]
        for i in range(M.rows)
    ]

# First spectrum-derived symbolic calculation:
# three complementary nodes, four metrics.

N=4

bg=backgrounds[N]

check(
    "SPECTRAL_BACKGROUND_IS_ACCELERATING",
    bg["q"]<0
)

reduced=full_reduction(bg,wave)

# The leaf scalar shape kinetic entries have
# leading k^-4 scaling in the earlier completed
# square formula. Normalize by k^2.

S=s.diag(
    *([wave**2]*(N-1)+[1])
)

Knorm=ms(S*reduced["K"]*S)

Gnorm=ms(
    S*(
        reduced["Kd"]
        +reduced["M"]
        -reduced["M"].T
    )*S/wave
)

Cnorm=ms(
    S*(
        reduced["Md"]-reduced["P"]
    )*S/wave**2
)

Kprincipal=matrix_limit(Knorm)

Gprincipal=matrix_limit(Gnorm)

Cprincipal=matrix_limit(Cnorm)

if any(
    v is None for v in [
        Kprincipal,
        Gprincipal,
        Cprincipal
    ]
):

    print("PRINCIPAL_NORMALIZATION := OPEN")

    raise SystemExit(2)

check(
    "FINITE_NORMALIZED_PRINCIPAL_MATRICES",
    True
)

check(
    "PRINCIPAL_KINETIC_SYMMETRY",
    Kprincipal==Kprincipal.T
)

check(
    "POSITIVE_PRINCIPAL_KINETICS",
    all(
        Kprincipal[:i,:i].det()>0
        for i in range(1,N+1)
    )
)

operator=(
    sigma*sigma*Kprincipal
    +sigma*Gprincipal
    +Cprincipal
)

polynomial=s.Poly(
    s.cancel(operator.det()),
    sigma
)

check(
    "COMPLETE_PRINCIPAL_CHARACTERISTIC_DEGREE",
    polynomial.degree()==2*N
)

nonzero=polynomial

zero_count=0

while (
    nonzero.degree()>0
    and nonzero.eval(0)==0
):

    nonzero=nonzero.exquo(
        s.Poly(sigma,sigma)
    )

    zero_count+=1

positive_real_roots=(
    int(nonzero.count_roots(0,s.oo))
    if nonzero.degree()>0 else 0
)

even=all(
    polynomial.nth(i)==0
    for i in range(
        1,polynomial.degree()+1,2
    )
)

print("PRINCIPAL_KINETIC_MATRIX := ",Kprincipal)
print("PRINCIPAL_GYRO_MATRIX := ",Gprincipal)
print("PRINCIPAL_SPATIAL_MATRIX := ",Cprincipal)

print(
    "PRINCIPAL_CHARACTERISTIC_POLYNOMIAL :=",
    s.factor(polynomial.as_expr())
)

print("PRINCIPAL_ZERO_ROOTS :=",zero_count)

print(
    "POSITIVE_REAL_PRINCIPAL_ROOTS :=",
    positive_real_roots
)

print("EVEN_PRINCIPAL_POLYNOMIAL :=",even)

all_imaginary=False

if even:

    z=s.symbols("z",real=True)

    squared=s.Poly(
        sum(
            polynomial.nth(2*j)*z**j
            for j in range(N+1)
        ),
        z
    )

    while (
        squared.degree()>0
        and squared.eval(0)==0
    ):

        squared=squared.exquo(s.Poly(z,z))

    negative_count=0

    for factor,multiplicity in s.factor_list(squared)[1]:

        negative_count+=(
            multiplicity
            *int(factor.count_roots(-s.oo,0))
        )

    all_imaginary=(
        negative_count==squared.degree()
    )

    print(
        "ALL_NONZERO_PRINCIPAL_ROOTS_IMAGINARY :=",
        all_imaginary
    )

status={
    "TOTAL_CHECKS":checks,
    "LOCAL_LEAF_CONSTRAINT_ELIMINATION":"PASS",
    "FINAL_ROOT_CONSTRAINT_DIMENSION":2,
    "EXACT_PREVIOUS_SCALAR_KMP_REPLAY":"PASS",
    "SPECTRAL_KINETIC_MATRIX_REPLAY":"9/9",
    "FULL_TIME_DERIVATIVES":"RETAINED",
    "PRINCIPAL_SPECTRAL_COMPLEMENTARY_NODES":3,
    "PRINCIPAL_SPECTRAL_METRICS":4,
    "NORMALIZED_PRINCIPAL_KINETIC_POSITIVITY":"PASS",
    "PRINCIPAL_ZERO_ROOTS":zero_count,
    "POSITIVE_REAL_PRINCIPAL_ROOTS":positive_real_roots,
    "ALL_NONZERO_PRINCIPAL_ROOTS_IMAGINARY":all_imaginary,
    "CONTINUUM_PRINCIPAL_SYMBOL_LIMIT":"OPEN",
    "UNIFORM_TIME_DEPENDENT_PROPAGATOR":"OPEN",
    "INDEPENDENT_PHYSICAL_ACTION_CONFIRMATION":"OPEN",
    "GENERAL_HIGUCHI_STABILITY":"OPEN",
    "NONLINEAR_GHOST_FREEDOM":"OPEN",
    "OBSERVATIONAL_VIABILITY":"OPEN",
    "PHYSICAL_5D_NECESSITY":"OPEN",
    "NEW_FITTED_PARAMETERS":"NONE",
    "LEAN_VERIFICATION":"NOT_RUN",
    "INDEPENDENT_REVIEW":"NOT_RUN",
    "NOVELTY":"NOT_ESTABLISHED",
    "REPOSITORY_MODIFICATION":"NONE",
    "CODEX_USED":"NO",
    "ELAPSED_SECONDS":round(time.monotonic()-start,3)
}

record={
    "status":status,
    "Kprincipal":serialize(Kprincipal),
    "Gprincipal":serialize(Gprincipal),
    "Cprincipal":serialize(Cprincipal),
    "principal_polynomial":str(
        polynomial.as_expr()
    )
}

(R/"VERIFICATION.json").write_text(
    json.dumps(record,indent=2)+"\n"
)

print("\n=== FINAL CHECKPOINT ===")

for key,value in status.items():
    print(key,":=",value)

signal.alarm(0)

print("SPECTRAL_SCALAR_PRINCIPAL_AUDIT := PASS")
