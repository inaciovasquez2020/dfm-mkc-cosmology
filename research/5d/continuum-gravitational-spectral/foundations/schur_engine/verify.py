import json
import os
import signal
import time
from pathlib import Path

import sympy as s

start=time.monotonic()

R=Path(os.environ["R"])
F=Path(os.environ["F"])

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
        check(name,all(simp(v)==0 for v in a-b))
    else:
        check(name,simp(a-b)==0)

q=s.Rational

y=s.symbols("y",positive=True)
k=s.symbols("k",positive=True)
sigma=s.symbols("sigma",real=True)

alpha=-2
beta=q(631,200)
yc=q(231,631)

x=1-y

P=3*x+3*alpha*x*x+beta*x**3
Q=3*x*x+alpha*x**3

J=y*y+q(31,200)*(1-y)**2
JP=1+2*alpha*x+beta*x*x

previous=json.loads(
    (F/"VERIFICATION.json").read_text()
)

reference={
    (c["metrics"],c["massless_weight"],c["wave"]):c
    for c in previous["cases"]
}

check("PREVIOUS_FULL_ACTION_CASES",len(reference)==36)

print("\n=== EXACT TIME DERIVATIVE ENGINE ===")

class Jet:

    def __init__(self,v,d=0):
        self.v=simp(s.sympify(v))
        self.d=simp(s.sympify(d))

    @staticmethod
    def cv(v):
        return v if isinstance(v,Jet) else Jet(v)

    def __add__(self,o):
        o=Jet.cv(o)
        return Jet(self.v+o.v,self.d+o.d)

    __radd__=__add__

    def __neg__(self):
        return Jet(-self.v,-self.d)

    def __sub__(self,o):
        return self+(-Jet.cv(o))

    def __rsub__(self,o):
        return Jet.cv(o)-self

    def __mul__(self,o):
        o=Jet.cv(o)
        return Jet(
            self.v*o.v,
            self.d*o.v+self.v*o.d
        )

    __rmul__=__mul__

    def __truediv__(self,o):
        o=Jet.cv(o)
        assert o.v!=0
        return Jet(
            self.v/o.v,
            (self.d*o.v-self.v*o.d)/o.v**2
        )

    def __rtruediv__(self,o):
        return Jet.cv(o)/self

    def __pow__(self,n):
        if n==0:
            return Jet(1)
        if n<0:
            return Jet(1)/(self**(-n))
        return Jet(
            self.v**n,
            n*self.v**(n-1)*self.d
        )

u=Jet(2,3)
v=Jet(5,7)

eq("EXACT_PRODUCT_RULE",(u*v).d,29)
eq("EXACT_QUOTIENT_RULE",(u/v).d,q(1,25))
eq("EXACT_POWER_RULE",(u**3).d,36)

def schur_jet(A,Ad,keep):

    K=A[:keep,:keep]
    B=A[:keep,keep:]
    C=A[keep:,keep:]

    Kd=Ad[:keep,:keep]
    Bd=Ad[:keep,keep:]
    Cd=Ad[keep:,keep:]

    Ci=ms(C.inv())
    Cid=ms(-Ci*Cd*Ci)

    S=ms(K-B*Ci*B.T)

    Sd=ms(
        Kd
        -Bd*Ci*B.T
        -B*Cid*B.T
        -B*Ci*Bd.T
    )

    assert S==S.T
    assert Sd==Sd.T

    assert ms(
        Cd*Ci+C*Cid
    )==s.zeros(C.rows)

    return S,Sd

z=s.symbols("z",positive=True)

fixture=s.Matrix([
    [z*z+2,z],
    [z,z+1]
])

result,derivative=schur_jet(
    fixture,fixture.diff(z),1
)

eq(
    "INDEPENDENT_DIFFERENTIATED_SCHUR_TEST",
    derivative,result.diff(z)
)

print("\n=== EXACT SPATIAL POTENTIAL HESSIAN ===")

rl,rt=s.symbols("rl rt",positive=True)
A,B,E,T=s.symbols("A B E T",real=True)

xl=1-rl
xt=1-rt

Pg=(
    xl+2*xt
    +alpha*(2*xl*xt+xt**2)
    +beta*xl*xt**2
)

Qg=2*xl*xt+xt**2+alpha*xl*xt**2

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

def build(p):

    kr=p
    kl=1-p

    mass=simp(3*yc/P.subs(y,yc))
    W=kl*mass

    h=simp(mass*P/(3*y))
    H=s.sqrt(h)

    Fbg=simp(h+W*(P+Q)/(3*p))

    Y=simp(-3*Fbg/s.diff(Fbg,y))
    n=simp(y+Y)

    Hl=H*n/y

    def val(f):
        return s.simplify(
            s.sympify(f).subs(y,yc)
        )

    assert val(H)==1

    Y0=val(Y)
    Yp=val(s.diff(Y,y))
    Hdot=val(s.diff(h,y))*Y0/2

    def local(f,power=0,derivative=False):

        f=s.sympify(f)

        f0=val(f)
        f1=val(s.diff(f,y))

        first=power*f0+Y0*f1

        if not derivative:
            return Jet(f0,first)

        f2=val(s.diff(f,y,2))

        second=(
            Hdot*first
            +power*power*f0
            +(2*power*Y0+Y0*Yp)*f1
            +Y0*Y0*f2
        )

        return Jet(first,second)

    eq("EXACT_LEAF_BACKGROUND_"+str(p),val(h),1)

    eq(
        "EXACT_DYNAMICAL_LAPSE_"+str(p),
        val(n),yc+Y0
    )

    eq(
        "EXACT_DUST_EVOLUTION_"+str(p),
        val(s.diff(Fbg,y))*Y0,
        -3*val(Fbg)
    )

    deceleration=-1-Hdot

    check(
        "ACCELERATING_BACKGROUND_"+str(p),
        deceleration<0
    )

    rho0=3*p*val(Fbg)

    e0=local(kr/2,3)
    e1=local(kl*y**3/(2*n),3)

    f1=local(kl*n*y/2,1)

    H0=local(H)
    H1=local(Hl)

    dust=local(rho0/2,2)

    weight=local(
        W*y*y*J/(2*(n+y)),5
    )

    interaction=local(W*n*y*JP,3)

    ZA=6*e1*H1**2+f1*(4*k*k/3)+interaction

    ZB=f1*(-4*k*k/3)

    root_source=local(-W*y*J,3)

    tau0=y*y*(-kl*H+W*JP/(3*H))
    tauk=2*kl*y*y/(9*H)

    tau=local(tau0,3)+local(tauk,1)*k*k

    zeta=-local(tauk,1)*k*k

    tau_dot=(
        local(tau0,3,True)
        +local(tauk,1,True)*k*k
    )

    zeta_dot=-local(tauk,1,True)*k*k

    direct_tau=ZA/(3*H1)-4*e1*H1
    direct_zeta=ZB/(3*H1)

    eq(
        "EXACT_TRACE_COEFFICIENT_"+str(p),
        tau.v,direct_tau.v
    )

    eq(
        "EXACT_TRACE_COEFFICIENT_DERIVATIVE_"+str(p),
        tau.d,direct_tau.d
    )

    eq(
        "EXACT_SHAPE_TRACE_COEFFICIENT_"+str(p),
        zeta.v,direct_zeta.v
    )

    eq(
        "EXACT_SHAPE_TRACE_DERIVATIVE_"+str(p),
        zeta.d,direct_zeta.d
    )

    # 0,1 physical velocities
    # 2,3 physical fields
    # 4 residual trace
    # 5,6 longitudinal shifts

    dim=7

    Z=s.zeros(dim)
    Zd=s.zeros(dim)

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

    def source_square(c,terms):

        for i,(ci,vi) in enumerate(terms):

            square(c*ci*ci,vi)

            for cj,vj in terms[i+1:]:
                cross(2*c*ci*cj,vi,vj)

    sv=unit(0)
    dv=unit(1)

    shape=unit(2)
    dust_field=unit(3)

    trace=unit(4)

    b0=unit(5)
    b1=unit(6)

    square(e0*q(2,3),-k*b0)

    square(e1*q(2,3),sv-k*b1)

    square(dust,dv+b0)

    square(weight,b1-b0)

    roots=[
        (root_source,trace),
        (Jet(rho0*k),dust_field)
    ]

    source_square(
        1/(24*e0*H0**2),
        roots
    )

    for ci,vi in roots:
        cross(ci*(-k)/(3*H0),vi,b0)

    leaves=[
        (ZA,trace),
        (ZB,shape)
    ]

    source_square(
        1/(24*e1*H1**2),
        leaves
    )

    for ci,vi in leaves:
        cross(ci*(-k)/(3*H1),vi,b1)

    square(-3*e1*H1**2,trace)

    square(
        f1*(2*k*k/9),
        trace-shape
    )

    spatial=s.Poly(
        s.expand((1-n)*P2+Q2),E,T
    )

    square(
        local(W*spatial.coeff_monomial(E**2),3),
        shape
    )

    square(
        local(W*spatial.coeff_monomial(T**2),3),
        trace
    )

    cross(
        local(W*spatial.coeff_monomial(E*T),3),
        shape,trace
    )

    square(-tau_dot/2,trace)

    cross(-zeta,trace,sv)

    cross(-zeta_dot,trace,shape)

    Z=ms(Z)
    Zd=ms(Zd)

    assert Z==Z.T
    assert Zd==Zd.T

    print("ELIMINATING_SYMBOLIC_SHIFTS :=",p)

    reduced,rd=schur_jet(Z,Zd,5)

    print("ELIMINATING_SYMBOLIC_TRACE :=",p)

    reduced,rd=schur_jet(reduced,rd,4)

    return {
        "q":deceleration,
        "K":reduced[:2,:2],
        "M":reduced[:2,2:],
        "P":reduced[2:,2:],
        "Kd":rd[:2,:2],
        "Md":rd[:2,2:]
    }

def serialize(A):
    return [
        [str(A[i,j]) for j in range(A.cols)]
        for i in range(A.rows)
    ]

print("\n=== EXACT HIGH-MOMENTUM PRINCIPAL TEST ===")

positive_cases=0

for p in (
    q(1,5),
    q(1,2),
    q(4,5)
):

    data=build(p)

    K=data["K"]
    M=data["M"]
    Pmat=data["P"]
    Kd=data["Kd"]
    Md=data["Md"]

    for kval in (
        q(1,10),q(1),q(10),q(100)
    ):

        ref=reference[2,str(p),str(kval)]

        for name,key,A in (
            ("KINETIC","kinetic_matrix",K),
            ("VELOCITY_FIELD","velocity_field_matrix",M),
            ("FIELD_HESSIAN","field_hessian",Pmat)
        ):

            expected=s.Matrix([
                [q(v) for v in row]
                for row in ref[key]
            ])

            eq(
                "EXACT_TIME_JET_"+name+"_REPLAY_"
                +str(p)+"_"+str(kval),
                A.subs(k,kval),
                expected
            )

    G=M-M.T

    operator=ms(
        K*(k*sigma)**2
        +(Kd+G)*k*sigma
        +Md-Pmat
    )

    det=s.cancel(operator.det())

    num,den=s.fraction(det)

    num=s.Poly(num,k)
    den=s.Poly(den,k)

    principal=s.factor(
        s.cancel(num.LC()/den.LC())
    )

    poly=s.Poly(principal,sigma)

    assert not poly.is_zero

    nonzero=poly

    while nonzero.degree()>0 and nonzero.eval(0)==0:
        nonzero=nonzero.exquo(
            s.Poly(sigma,sigma)
        )

    positive=(
        int(nonzero.count_roots(0,s.oo))
        if nonzero.degree()>0 else 0
    )

    simple=0

    for factor,multiplicity in s.factor_list(nonzero)[1]:
        if multiplicity==1:
            simple+=int(
                factor.count_roots(0,s.oo)
            )

    positive_cases+=int(positive>0)

    print("MASSLESS_WEIGHT :=",p)
    print("DECELERATION :=",s.N(data["q"],20))

    print(
        "HIGH_MOMENTUM_DETERMINANT_POWER :=",
        num.degree()-den.degree()
    )

    print(
        "PRINCIPAL_CHARACTERISTIC_POLYNOMIAL :=",
        principal
    )

    print(
        "PRINCIPAL_POLYNOMIAL_DEGREE :=",
        poly.degree()
    )

    print("POSITIVE_REAL_PRINCIPAL_ROOTS :=",positive)

    print("SIMPLE_POSITIVE_PRINCIPAL_ROOTS :=",simple)

    if positive:
        print(
            "CANDIDATE_SHORT_WAVELENGTH_INSTABILITY := DETECTED"
        )
    else:
        print(
            "POSITIVE_REAL_PRINCIPAL_ROOT := NOT_DETECTED"
        )

    records.append({
        "massless_weight":str(p),
        "deceleration":str(data["q"]),
        "K":serialize(K),
        "M":serialize(M),
        "P":serialize(Pmat),
        "Kdot":serialize(Kd),
        "Mdot":serialize(Md),
        "principal_polynomial":str(principal),
        "principal_degree":poly.degree(),
        "positive_real_principal_roots":positive,
        "simple_positive_principal_roots":simple
    })

check("ALL_THREE_HIGH_MOMENTUM_CASES",len(records)==3)

print("\n=== FINAL CHECKPOINT ===")

status={
    "TOTAL_CHECKS":checks,
    "EXACT_BACKGROUND_TIME_DERIVATIVES":"PASS",
    "DIFFERENTIATED_SCHUR_COMPLEMENT":"PASS",
    "PREVIOUS_TWO_METRIC_KMP_REPLAY":"12/12",
    "BACKGROUND_SCALE_FACTOR_DERIVATIVES":"RETAINED",
    "KINETIC_TIME_DERIVATIVE":"ASSEMBLED",
    "VELOCITY_FIELD_TIME_DERIVATIVE":"ASSEMBLED",
    "EXACT_HIGH_MOMENTUM_CHARACTERISTIC":"ASSEMBLED",
    "HIGH_MOMENTUM_FIXTURES":len(records),
    "POSITIVE_REAL_PRINCIPAL_ROOT_CASES":positive_cases,
    "PRINCIPAL_SCALING":"lambda=k*sigma",
    "FULL_PRINCIPAL_SPECTRUM_CLASSIFICATION":"OPEN",
    "CONTINUUM_HIGH_MOMENTUM_STABILITY":"OPEN",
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

for key,value in status.items():
    print(key,":=",value)

(R/"VERIFICATION.json").write_text(
    json.dumps({
        "status":status,
        "cases":records
    },indent=2)+"\n"
)

signal.alarm(0)

print("SCALAR_HIGH_MOMENTUM_AUDIT := PASS")
