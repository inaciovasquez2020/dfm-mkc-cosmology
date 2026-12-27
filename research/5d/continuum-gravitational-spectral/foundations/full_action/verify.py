import ast
import json
import os
import signal
import time
from pathlib import Path

import sympy as s

start=time.monotonic()

F=Path(os.environ["F"])
R=Path(os.environ["R"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(240)

checks=0
records=[]

def check(name,test):
    global checks
    assert bool(test),name
    checks+=1
    print(name,":= PASS",flush=True)

def eq(name,lhs,rhs):
    if isinstance(lhs,s.MatrixBase):
        check(name,all(
            s.factor(s.cancel(v))==0
            for v in lhs-rhs
        ))
    else:
        check(name,s.factor(s.cancel(lhs-rhs))==0)

q=s.Rational

alpha=-2
beta=q(631,200)

y=s.symbols("y",positive=True)
x=1-y

P=3*x+3*alpha*x*x+beta*x**3
Q=3*x*x+alpha*x**3

J=y*y+q(31,200)*(1-y)**2
JP=1+2*alpha*x+beta*x*x

D=s.factor(P-y*s.diff(P,y))
yc=q(231,631)

print("SYMPY_VERSION :=",s.__version__)

print("\n=== VERIFIED BACKGROUND FUNCTION RECOVERY ===")

# Recover only the previously verified background
# and exact inertia certificate functions.
# Do not execute the previous scalar sweep.

tree=ast.parse((F/"verify.py").read_text())

functions=[
    node for node in tree.body
    if isinstance(node,ast.FunctionDef)
    and node.name in {"background","inertia"}
]

check(
    "EXACT_VERIFIED_FUNCTION_COUNT",
    len(functions)==2
)

module=ast.Module(
    body=functions,
    type_ignores=[]
)

exec(
    compile(module,"verified_background_functions","exec"),
    globals()
)

previous=json.loads(
    (F/"VERIFICATION.json").read_text()
)

check(
    "PREVIOUS_SCALAR_CASE_COUNT",
    len(previous["cases"])==36
)

previous_cases={
    (
        item["metrics"],
        item["massless_weight"],
        item["wave"]
    ):item
    for item in previous["cases"]
}

print("\n=== INDEPENDENT SCALAR POTENTIAL HESSIAN ===")

r,t=s.symbols("r t",positive=True)
AV,BV=s.symbols("AV BV",real=True)
eps=s.symbols("eps",real=True)

xl=1-r
xt=1-t

Pgeneral=(
    xl+2*xt
    +alpha*(2*xl*xt+xt**2)
    +beta*xl*xt**2
)

Qgeneral=(
    2*xl*xt+xt**2
    +alpha*xl*xt**2
)

def expansion(f):

    f1=(
        y*f.diff(r).subs({r:y,t:y})*AV
        +y*f.diff(t).subs({r:y,t:y})*BV
    )

    f2=(
        y*f.diff(r).subs({r:y,t:y})*AV**2
        +y*f.diff(t).subs({r:y,t:y})*BV**2
        +y*y*f.diff(r,2).subs({r:y,t:y})*AV**2
        +2*y*y*f.diff(r,t).subs({r:y,t:y})*AV*BV
        +y*y*f.diff(t,2).subs({r:y,t:y})*BV**2
    )/2

    direct=f.subs({
        r:y*s.exp(eps*AV),
        t:y*s.exp(eps*BV)
    })

    return (
        s.expand(f1),
        s.expand(f2),
        direct
    )

P1,P2,Pdirect=expansion(Pgeneral)
Q1,Q2,Qdirect=expansion(Qgeneral)

eq(
    "INDEPENDENT_POTENTIAL_FIRST_DERIVATIVE",
    Pdirect.diff(eps).subs(eps,0),
    P1
)

eq(
    "INDEPENDENT_POTENTIAL_SECOND_DERIVATIVE",
    Pdirect.diff(eps,2).subs(eps,0)/2,
    P2
)

eq(
    "INDEPENDENT_SPATIAL_FIRST_DERIVATIVE",
    Qdirect.diff(eps).subs(eps,0),
    Q1
)

eq(
    "INDEPENDENT_SPATIAL_SECOND_DERIVATIVE",
    Qdirect.diff(eps,2).subs(eps,0)/2,
    Q2
)

eq(
    "EXACT_TRACE_ONLY_LAPSE_INTERACTION",
    P1,-y*JP*(AV+2*BV)
)

eq(
    "EXACT_TRACE_ONLY_ROOT_LAPSE_INTERACTION",
    P1+Q1,-y*J*(AV+2*BV)
)

print("\n=== GENERAL REDUCED EQUATION IDENTITIES ===")

k11,k12,k22,p11,p12,p22,g12,z=s.symbols(
    "k11 k12 k22 p11 p12 p22 g12 z",
    real=True
)

K2=s.Matrix([
    [k11,k12],
    [k12,k22]
])

Pmat2=s.Matrix([
    [p11,p12],
    [p12,p22]
])

G2=s.Matrix([
    [0,g12],
    [-g12,0]
])

characteristic=s.expand(
    (z*z*K2+z*G2-Pmat2).det()
)

c2=(
    -k11*p22
    -k22*p11
    +2*k12*p12
    +g12*g12
)

eq(
    "EXACT_TWO_MODE_FROZEN_CHARACTERISTIC",
    characteristic,
    K2.det()*z**4+c2*z*z+Pmat2.det()
)

print("\n=== INDEPENDENT FULL QUADRATIC ASSEMBLY ===")

def eliminate(A,indices):

    indices=list(indices)

    keep=[
        i for i in range(A.rows)
        if i not in indices
    ]

    K=A.extract(keep,keep)
    B=A.extract(keep,indices)
    C=A.extract(indices,indices)

    assert C==C.T
    assert C.det()!=0

    result=K-B*C.inv()*B.T

    assert result==result.T

    return result,C

def assemble_full(bg,wave,tag):

    leaves=bg["leaves"]

    p=bg["p"]
    rho=bg["rho"]

    count=len(leaves)
    N=count+1

    # Layout:
    #
    # velocity: N
    # physical coordinates: N
    # trace coordinates: N-1
    # trace velocities: N-1
    # shifts: N
    # lapses: N

    iv=0
    iq=N
    it=2*N
    iw=it+count
    ib=iw+count
    il=ib+N
    dim=il+N

    Z=s.zeros(dim)

    def unit(i):
        v=s.zeros(dim,1)
        v[i]=1
        return v

    def square(c,v):
        nonlocal Z
        Z+=c*v*v.T

    def cross(c,u,v):
        nonlocal Z
        Z+=c*(u*v.T+v*u.T)/2

    zeros=s.zeros(dim,1)

    vel=[unit(iv+i) for i in range(N)]

    field=[unit(iq+i) for i in range(N)]

    trace=[unit(it+i) for i in range(count)]

    trace_dot=[unit(iw+i) for i in range(count)]

    shift=[unit(ib+i) for i in range(N)]

    lapse=[unit(il+i) for i in range(N)]

    # Assemble the original scalar ADM quadratic
    # expression before lapse or shift elimination.

    def eh(e,f,H,E,Ed,T,Td,b,l):

        B=(T-E)/3

        shear=Ed-wave*b

        theta=Td-wave*b-3*H*l

        square(2*e/3,shear)

        square(-2*e/3,theta)

        cross(-4*e*H,T,Td)

        square(-3*e*H*H,T)

        cross(6*e*H*H,l,T)

        square(2*f*wave*wave,B)

        cross(4*f*wave*wave,l,B)

    # Root-flat gauge, retaining root lapse and shift.

    eh(
        p/2,p/2,s.Integer(1),
        zeros,zeros,zeros,zeros,
        shift[0],lapse[0]
    )

    # Dust action, retaining the density-lapse term.

    square(
        rho/2,
        vel[-1]+shift[0]
    )

    cross(
        rho*wave,
        field[-1],
        lapse[0]
    )

    for i,d in enumerate(leaves):

        yi=d["y"]
        ni=d["n"]
        HH=d["H"]

        e=d["e"]
        f=d["f"]
        gi=d["g"]

        E=field[i]
        Ed=vel[i]

        T=trace[i]
        Td=trace_dot[i]

        A=(T+2*E)/3
        B=(T-E)/3

        eh(
            e,f,HH,
            E,Ed,T,Td,
            shift[i+1],lapse[i+1]
        )

        # Independent expansion in longitudinal and
        # transverse spatial metric perturbations.

        polynomial=s.Poly(
            s.expand(
                ((1-ni)*P2+Q2).subs(y,yi)
            ),
            AV,BV
        )

        square(
            gi*polynomial.coeff_monomial(AV**2),
            A
        )

        square(
            gi*polynomial.coeff_monomial(BV**2),
            B
        )

        cross(
            gi*polynomial.coeff_monomial(AV*BV),
            A,B
        )

        root_linear=s.Poly(
            s.expand((P1+Q1).subs(y,yi)),
            AV,BV
        )

        leaf_linear=s.Poly(
            s.expand(P1.subs(y,yi)),
            AV,BV
        )

        for term,row in ((AV,A),(BV,B)):

            cross(
                gi*root_linear.coeff_monomial(term),
                lapse[0],row
            )

            cross(
                -gi*ni*leaf_linear.coeff_monomial(term),
                lapse[i+1],row
            )

        # Exact relative longitudinal shift term.

        shift_weight=(
            gi*yi**2*J.subs(y,yi)/(2*(ni+yi))
        )

        square(
            shift_weight,
            shift[i+1]-shift[0]
        )

    check("FULL_QUADRATIC_SYMMETRY_"+tag,Z==Z.T)

    # Directly eliminate all lapse variables from
    # the assembled action, rather than reuse the
    # previous completed scalar kinetic expression.

    Z,Lblock=eliminate(
        Z,range(il,il+N)
    )

    linertia,_=inertia(Lblock)

    check(
        "EXACT_NEGATIVE_LAPSE_BLOCK_"+tag,
        linertia==(0,N,0)
    )

    wi=list(range(iw,iw+count))
    ti=list(range(it,it+count))
    qi=list(range(iq,iq+N))
    vi=list(range(iv,iv+N))
    bi=list(range(ib,ib+N))

    eq(
        "RESIDUAL_TRACE_VELOCITY_HESSIAN_ZERO_"+tag,
        Z.extract(wi,wi),
        s.zeros(count)
    )

    eq(
        "NO_TRACE_VELOCITY_SHIFT_MIXING_"+tag,
        Z.extract(wi,bi),
        s.zeros(count,N)
    )

    eq(
        "NO_TRACE_PHYSICAL_VELOCITY_HESSIAN_"+tag,
        Z.extract(wi,vi),
        s.zeros(count,N)
    )

    U=Z.extract(ti,wi)
    T=Z.extract(qi,wi)

    check(
        "TRACE_FIRST_ORDER_SYMMETRY_"+tag,
        U==U.T
    )

    expected_U=s.zeros(count)

    expected_T=s.zeros(N,count)

    Ud=s.zeros(count)

    Td=s.zeros(N,count)

    # Exact differentiation of background-dependent
    # trace first-order coefficients.

    for i,d in enumerate(leaves):

        yi=d["y"]
        yd=d["yd"]
        ni=d["n"]
        nd=d["nd"]

        HH=d["H"]
        Hd=d["Hd"]

        e=d["e"]
        ed=d["ed"]
        f=d["f"]
        fd=d["fd"]

        gi=d["g"]
        gd=d["gd"]

        jp=JP.subs(y,yi)
        jpd=s.diff(JP,y).subs(y,yi)*yd

        I=gi*ni*yi*jp

        Id=(
            gd*ni*yi*jp
            +gi*nd*yi*jp
            +gi*ni*yd*jp
            +gi*ni*yi*jpd
        )

        ZA=6*e*HH*HH+4*f*wave*wave/3+I

        ZAd=(
            6*ed*HH*HH
            +12*e*HH*Hd
            +4*fd*wave*wave/3
            +Id
        )

        ZB=-4*f*wave*wave/3
        ZBd=-4*fd*wave*wave/3

        expected_U[i,i]=(
            ZA/(3*HH)-4*e*HH
        )/2

        expected_T[i,i]=ZB/(6*HH)

        Ud[i,i]=(
            ZAd/(3*HH)
            -ZA*Hd/(3*HH*HH)
            -4*ed*HH
            -4*e*Hd
        )/2

        Td[i,i]=(
            ZBd/(6*HH)
            -ZB*Hd/(6*HH*HH)
        )

    eq(
        "INDEPENDENT_TRACE_FIRST_ORDER_REPLAY_"+tag,
        U,expected_U
    )

    eq(
        "INDEPENDENT_SHAPE_TRACE_COUPLING_"+tag,
        T,expected_T
    )

    # Integration by parts:
    #
    # 2*t^T U*t_dot -> -t^T U_dot*t
    #
    # 2*q^T T*t_dot ->
    # -2*q_dot^T T*t -2*q^T T_dot*t

    for i in range(count):
        for j in range(count):
            Z[ti[i],ti[j]]-=Ud[i,j]

    for i in range(N):
        for j in range(count):

            Z[vi[i],ti[j]]-=T[i,j]
            Z[ti[j],vi[i]]-=T[i,j]

            Z[qi[i],ti[j]]-=Td[i,j]
            Z[ti[j],qi[i]]-=Td[i,j]

    keep=[
        i for i in range(Z.rows)
        if i not in wi
    ]

    Z=Z.extract(keep,keep)

    assert Z==Z.T

    # Remaining coordinates:
    # physical velocities, physical fields,
    # nondynamical traces, longitudinal shifts.

    shifted,shift_block=eliminate(
        Z,range(2*N+count,2*N+count+N)
    )

    shift_inertia,_=inertia(shift_block)

    check(
        "INDEPENDENT_POSITIVE_SHIFT_BLOCK_"+tag,
        shift_inertia==(N,0,0)
    )

    reduced,trace_block=eliminate(
        shifted,range(2*N,2*N+count)
    )

    simultaneous,aux_block=eliminate(
        Z,range(2*N,Z.rows)
    )

    eq(
        "FULL_ACTION_SIMULTANEOUS_REDUCTION_"+tag,
        simultaneous,reduced
    )

    K=reduced[:N,:N]
    M=reduced[:N,N:]
    Pfull=reduced[N:,N:]

    assert K==K.T
    assert Pfull==Pfull.T

    return K,M,Pfull

def serialize(A):
    return [
        [str(A[i,j]) for j in range(A.cols)]
        for i in range(A.rows)
    ]

print("\n=== COMPLETE SCALAR ACTION REPLAY ===")

frozen_cases=0
frozen_positive_roots=0

for ys in (
    [yc],
    [yc,q(3,4)],
    [yc,q(1,2),q(3,4),q(9,10)]
):

    N=len(ys)+1

    for p in (
        q(1,5),
        q(1,2),
        q(4,5)
    ):

        bg=background(p,ys)

        check(
            "ACCELERATING_BACKGROUND_"
            +str(N)+"_"+str(p),
            bg["q"]<0
        )

        for wave in (
            q(1,10),
            q(1),
            q(10),
            q(100)
        ):

            tag=f"{N}_{p}_{wave}"

            K,M,Pfull=assemble_full(bg,wave,tag)

            old=previous_cases[
                N,str(p),str(wave)
            ]

            oldK=s.Matrix([
                [q(v) for v in row]
                for row in old["physical_matrix"]
            ])

            eq(
                "EXACT_PREVIOUS_KINETIC_MATRIX_REPLAY_"+tag,
                K,oldK
            )

            ki,witnesses=inertia(K)

            check(
                "INDEPENDENT_POSITIVE_PHYSICAL_KINETICS_"+tag,
                ki==(N,0,0)
            )

            Gi=M-M.T

            eq(
                "EXACT_GYROSCOPIC_ANTISYMMETRY_"+tag,
                Gi+Gi.T,s.zeros(N)
            )

            pi,_=inertia(Pfull)

            record={
                "metrics":N,
                "massless_weight":str(p),
                "wave":str(wave),
                "kinetic_inertia":list(ki),
                "field_hessian_inertia":list(pi),
                "kinetic_matrix":serialize(K),
                "velocity_field_matrix":serialize(M),
                "field_hessian":serialize(Pfull),
                "frozen_diagnostic":"NOT_RUN"
            }

            print("METRICS :=",N)
            print("MASSLESS_WEIGHT :=",p)
            print("WAVE :=",wave)
            print("KINETIC_INERTIA :=",ki)
            print("FIELD_HESSIAN_INERTIA :=",pi)

            if N==2:

                # Frozen-coefficient diagnostic only.
                #
                # det(lambda^2*K+lambda*G-P)=0
                #
                # The true time-dependent equations
                # also contain K_dot and M_dot.

                aa=K.det()

                bb=(
                    -K[0,0]*Pfull[1,1]
                    -K[1,1]*Pfull[0,0]
                    +2*K[0,1]*Pfull[0,1]
                    +Gi[0,1]**2
                )

                cc=Pfull.det()

                assert aa>0

                disc=s.factor(bb*bb-4*aa*cc)

                if cc<0:

                    positive_roots=1

                elif cc==0:

                    positive_roots=int(bool(bb<0))

                elif bb<0 and disc>=0:

                    positive_roots=(
                        1 if disc==0 else 2
                    )

                else:

                    positive_roots=0

                frozen_cases+=1

                frozen_positive_roots+=positive_roots

                record["frozen_diagnostic"]={
                    "positive_lambda_squared_roots":
                        positive_roots,
                    "discriminant":str(disc),
                    "polynomial_coefficients":[
                        str(aa),str(bb),str(cc)
                    ]
                }

                print(
                    "FROZEN_POSITIVE_LAMBDA_SQUARED_ROOTS :=",
                    positive_roots
                )

            records.append(record)

check("ALL_36_FULL_ACTION_CASES",len(records)==36)

check("ALL_12_TWO_MODE_DIAGNOSTICS",frozen_cases==12)

print("\n=== FINAL CHECKPOINT ===")

status={
    "TOTAL_CHECKS":checks,
    "INDEPENDENT_SCALAR_POTENTIAL_EXPANSION":"PASS",
    "DIRECT_LAPSE_ELIMINATION":"PASS",
    "RESIDUAL_TRACE_INTEGRATION_BY_PARTS":"PASS",
    "COMPLETE_VELOCITY_FIELD_MATRIX":"ASSEMBLED",
    "COMPLETE_REDUCED_FIELD_HESSIAN":"ASSEMBLED",
    "PREVIOUS_KINETIC_MATRICES_EXACT_MATCH":"36/36",
    "POSITIVE_PHYSICAL_KINETIC_FIXTURES":"36/36",
    "FULL_ACTION_FIXTURES":len(records),
    "FROZEN_TWO_MODE_DIAGNOSTICS":frozen_cases,
    "FROZEN_POSITIVE_LAMBDA_SQUARED_ROOTS":
        frozen_positive_roots,
    "TIME_DEPENDENT_FIELD_EQUATIONS":
        "K_DOT_AND_M_DOT_STILL_REQUIRED",
    "PHYSICAL_HIGH_MOMENTUM_GRADIENT_OPERATOR":"OPEN",
    "CONTINUUM_SCALAR_STABILITY":"OPEN",
    "GENERAL_HIGUCHI_STABILITY":"OPEN",
    "NONLINEAR_GHOST_FREEDOM":"OPEN",
    "INDEPENDENT_FULL_ACTION_DERIVATION":"OPEN",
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

print("FULL_REDUCED_SCALAR_ACTION_AUDIT := PASS")
