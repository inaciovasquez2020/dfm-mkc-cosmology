import json
import os
import signal
import time

from pathlib import Path
import sympy as s

start=time.monotonic()
R=Path(os.environ["R"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(180)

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

print("SYMPY_VERSION :=",s.__version__)

print("\n=== EXACT SCALAR BACKGROUND IDENTITIES ===")

eq("EXACT_ROOT_POTENTIAL_DERIVATIVE",
   s.diff(P+Q,y),-3*J)

eq("EXACT_LEAF_POTENTIAL_DERIVATIVE",
   s.diff(P,y),-3*JP)

eq("EXACT_BRANCH_COUPLING_IDENTITY",P+y*JP,J)

eq(
    "EXACT_LEAF_DERIVATIVE_POLYNOMIAL",
    D,
    q(31,200)-q(693,200)*y*y+q(631,100)*y**3
)

yc=q(231,631)

eq(
    "EXACT_CRITICAL_DERIVATIVE_MINIMUM",
    D.subs(y,yc),
    q(83,398161)
)

n,H0,g=s.symbols("n H0 g",positive=True)

Hi=n*H0/y

eq(
    "DYNAMICAL_BRANCH_TRACE_COUPLING_RECIPROCITY",
    -g*y*J/(3*H0),
    -g*n*J/(3*Hi)
)

print("\n=== EXACT RESIDUAL CONSTRAINT IDENTITIES ===")

K,B,C,v,z=s.symbols(
    "K B C v z",real=True
)

L=K*v*v+2*B*v*z+C*z*z

eq(
    "EXACT_AUXILIARY_COMPLETION_OF_SQUARE",
    L,
    C*(z+B*v/C)**2+(K-B*B/C)*v*v
)

eq(
    "EXACT_AUXILIARY_STATIONARITY",
    L.diff(z).subs(z,-B*v/C),
    0
)

eq(
    "EXACT_PHYSICAL_KINETIC_CORRECTION",
    L.subs(z,-B*v/C),
    (K-B*B/C)*v*v
)

# A positive intermediate kinetic coefficient
# alone is insufficient.

check(
    "EXACT_INTERMEDIATE_POSITIVITY_COUNTEREXAMPLE",
    (K-B*B/C).subs({K:1,B:2,C:1})==-3
)

print("\n=== EXACT INERTIA CERTIFICATE ENGINE ===")

def inertia(A):

    A=s.Matrix(A)
    original=A.copy()

    assert A==A.T

    N=A.rows
    basis=s.eye(N)

    pos=neg=zero=0

    for k in range(N):

        pivot=next(
            (j for j in range(k,N) if A[j,j]!=0),
            None
        )

        if pivot is None:

            pair=next(
                (
                    (i,j)
                    for i in range(k,N)
                    for j in range(i+1,N)
                    if A[i,j]!=0
                ),
                None
            )

            if pair is None:
                zero+=N-k
                break

            i,j=pair

            T=s.eye(N)
            T[j,i]=1

            A=T.T*A*T
            basis=basis*T

            pivot=i

        if pivot!=k:

            T=s.eye(N)
            T.col_swap(k,pivot)

            A=T.T*A*T
            basis=basis*T

        d=A[k,k]

        assert d!=0

        if d>0:
            pos+=1
        else:
            neg+=1

        T=s.eye(N)

        for j in range(k+1,N):
            T[k,j]=-A[k,j]/d

        A=T.T*A*T
        basis=basis*T

    assert basis.T*original*basis==A
    assert basis.det()!=0

    assert all(
        A[i,j]==0
        for i in range(N)
        for j in range(N)
        if i!=j
    )

    assert pos+neg+zero==N

    witnesses=[]

    for i in range(N):

        if A[i,i]<0:

            witness=basis[:,i]
            energy=(witness.T*original*witness)[0]

            assert energy<0

            witnesses.append({
                "vector":[str(w) for w in witness],
                "energy":str(energy)
            })

    return (pos,neg,zero),witnesses

for i,(matrix,want) in enumerate([
    (s.eye(3),(3,0,0)),
    (-s.eye(3),(0,3,0)),
    (s.diag(1,-1,0),(1,1,1)),
    (s.Matrix([[0,1],[1,0]]),(1,1,0)),
    (s.Matrix([[2,3],[3,2]]),(1,1,0)),
]):

    got,witnesses=inertia(matrix)

    check("EXACT_INERTIA_SELF_TEST_"+str(i),got==want)

print("\n=== SELF-CONSISTENT DUST BACKGROUND ENGINE ===")

# Units:
# M=m=a=N_root=H_root=1 at the reference event.
#
# h=H_root^2=1.
#
# Choose finite positive spectral fixtures, then
# calculate their mass parameters from the exact
# leaf equations. Background lapse ratios are
# derived from the common dust evolution.
#
# These are not the reconstructed continuum
# spectral measure.

def background(p,ys):

    h=s.Integer(1)

    count=len(ys)

    K=[p]+[
        (1-p)/count for _ in ys
    ]

    u=[
        s.factor(3*h*yi/P.subs(y,yi))
        for yi in ys
    ]

    W=[
        Ki*ui
        for Ki,ui in zip(K[1:],u)
    ]

    py=[P.subs(y,yi) for yi in ys]
    qy=[Q.subs(y,yi) for yi in ys]

    yh=[]
    yhh=[]

    for yi,ui in zip(ys,u):

        first=-3*y*y/(ui*D)

        first0=s.factor(first.subs(y,yi))

        second0=s.factor(
            s.diff(first,y).subs(y,yi)*first0
        )

        yh.append(first0)
        yhh.append(second0)

    FF=h+sum(
        wi*(pi+qi)/(3*p)
        for wi,pi,qi in zip(W,py,qy)
    )

    Fp=1+sum(
        wi*s.diff(P+Q,y).subs(y,yi)*dy/(3*p)
        for wi,yi,dy in zip(W,ys,yh)
    )

    Fpp=sum(
        wi*(
            s.diff(P+Q,y,2).subs(y,yi)*dy*dy
            +s.diff(P+Q,y).subs(y,yi)*ddy
        )/(3*p)
        for wi,yi,dy,ddy in zip(W,ys,yh,yhh)
    )

    assert Fp>0

    response=s.factor(FF/Fp)

    deceleration=-1+3*response/(2*h)

    hd=-3*response
    H0d=hd/2

    response_dot=(1-FF*Fpp/Fp**2)*hd

    data=[]

    for i,(yi,ui,wi,dy,ddy) in enumerate(
        zip(ys,u,W,yh,yhh),1
    ):

        yd=dy*hd

        ni=s.factor(yi-3*response*dy)

        nd=s.factor(
            yd
            -3*response_dot*dy
            -3*response*ddy*hd
        )

        H_i=ni/yi

        H_id=H_i*(
            nd/ni+H0d-yd/yi
        )

        assert ni>0

        assert ui*P.subs(y,yi)/(3*yi)==h

        assert H_i==1+yd/yi

        assert ni==yi+yd

        assert (
            s.diff(ui*P/(3*y),y).subs(y,yi)
            *yd==hd
        )

        ei=K[i]*yi**3/(2*ni)

        fi=K[i]*ni*yi/2

        ed=ei*(3*H_i-nd/ni)
        fd=fi*(H_i+nd/ni)

        gi=wi
        gd=3*gi

        data.append({
            "y":yi,
            "yd":yd,
            "n":ni,
            "nd":nd,
            "H":H_i,
            "Hd":H_id,
            "e":ei,
            "ed":ed,
            "f":fi,
            "fd":fd,
            "g":gi,
            "gd":gd,
            "u":ui,
            "K":K[i],
            "W":wi
        })

    rho=3*p*FF

    assert rho>0

    assert Fp*hd==-3*FF

    return {
        "p":p,
        "q":deceleration,
        "rho":rho,
        "F":FF,
        "Fp":Fp,
        "Fpp":Fpp,
        "h_dot":hd,
        "leaves":data
    }

print("\n=== PHYSICAL SCALAR QUADRATIC ASSEMBLY ===")

def assemble(bg,wave):

    leaves=bg["leaves"]

    p=bg["p"]
    rho=bg["rho"]

    count=len(leaves)
    N=count+1

    # Coordinates in the remaining quadratic form:
    #
    # v: N physical candidate velocities
    #    leaf scalar shear velocities + dust velocity
    #
    # t: N-1 residual scalar trace fields
    #
    # b: N longitudinal shifts
    #
    # Root scalar spatial metric is gauge fixed.
    # Physical coordinate values are set to zero
    # only after integrating trace-velocity terms
    # by parts. This extracts the kinetic Hessian.

    nv=N
    nt=count
    nb=N

    dim=nv+nt+nb

    Z=s.zeros(dim)

    def unit(i):
        e=s.zeros(dim,1)
        e[i]=1
        return e

    def square(coeff,row):
        nonlocal Z
        Z+=coeff*row*row.T

    def cross(coeff,left,right):
        nonlocal Z
        Z+=coeff*(
            left*right.T+right*left.T
        )/2

    velocity=[unit(i) for i in range(nv)]

    trace=[
        unit(nv+i) for i in range(nt)
    ]

    shifts=[
        unit(nv+nt+i) for i in range(nb)
    ]

    # Root EH coefficient.
    e0=p/2

    # Root shear velocity vanishes in root-flat gauge.
    square(
        2*e0/3,
        -wave*shifts[0]
    )

    # Dust longitudinal kinetic contribution.
    square(
        rho/2,
        velocity[-1]+shifts[0]
    )

    # Root lapse source at zero physical coordinate
    # values, retaining all residual leaf traces.

    root_source=s.zeros(dim,1)

    for i,d in enumerate(leaves):

        yi,gi=d["y"],d["g"]

        root_source+=(
            -gi*yi*J.subs(y,yi)*trace[i]
        )

    # Root lapse elimination.
    square(
        1/(24*e0),
        root_source
    )

    cross(
        -wave/3,
        root_source,
        shifts[0]
    )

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

        j=J.subs(y,yi)
        jp=JP.subs(y,yi)

        jpd=s.diff(JP,y).subs(y,yi)*yd

        vi=velocity[i]
        ti=trace[i]
        bi=shifts[i+1]

        # Positive EH shear term after lapse removal.
        square(
            2*e/3,
            vi-wave*bi
        )

        # z = ZA*trace + ZB*shape.
        #
        # The shape value vanishes when extracting
        # the kinetic Hessian, but ZB*shape*trace_dot
        # must first be integrated by parts.

        interaction_source=gi*ni*yi*jp

        ZA=(
            6*e*HH**2
            +4*f*wave**2/3
            +interaction_source
        )

        ZB=-4*f*wave**2/3

        # Terms from eliminating the lapse.
        square(
            ZA**2/(24*e*HH**2),
            ti
        )

        cross(
            -ZA*wave/(3*HH),
            ti,bi
        )

        # The trace-coordinate potential.
        square(
            -3*e*HH**2
            +2*f*wave**2/9,
            ti
        )

        # Isotropic scalar second derivative of
        # the interaction with respect to log(y),
        # holding lapse ratio fixed.

        spatial=(1-ni)*P+Q

        potential_trace2=gi*(
            y*s.diff(
                y*s.diff(spatial,y),y
            )
        ).subs(y,yi)/18

        square(potential_trace2,ti)

        # Trace first-order kinetic coefficient.
        #
        # tau = ZA/(3H)-4eH
        #
        # Integrating tau*trace*trace_dot by parts
        # changes the trace potential by -tau_dot/2.

        interaction_dot=(
            gd*ni*yi*jp
            +gi*nd*yi*jp
            +gi*ni*yd*jp
            +gi*ni*yi*jpd
        )

        ZAd=(
            6*ed*HH**2
            +12*e*HH*Hd
            +4*fd*wave**2/3
            +interaction_dot
        )

        tau_dot=(
            ZAd/(3*HH)
            -ZA*Hd/(3*HH**2)
            -4*ed*HH
            -4*e*Hd
        )

        square(-tau_dot/2,ti)

        # Retain the physical velocity contribution
        # from the shape * trace_dot integration.

        cross(
            -ZB/(3*HH),
            ti,vi
        )

        # Exact relative longitudinal shift.
        shift_weight=(
            gi*yi**2*j/(2*(ni+yi))
        )

        assert shift_weight>0

        square(
            shift_weight,
            bi-shifts[0]
        )

    assert Z==Z.T

    return Z,nv,nt

def schur(A,keep):

    K=A[:keep,:keep]
    B=A[:keep,keep:]
    C=A[keep:,keep:]

    if C.det()==0:
        return None,C

    result=K-B*C.inv()*B.T

    assert result==result.T

    return result,C

print("\n=== EXACT SELF-CONSISTENT FINITE SCALAR SWEEP ===")

positive=0
negative=0
degenerate=0
singular=0
accelerating_cases=0

for ys in (
    [yc],
    [yc,q(3,4)],
    [yc,q(1,2),q(3,4),q(9,10)]
):

    N=len(ys)+1

    for p in (q(1,5),q(1,2),q(4,5)):

        bg=background(p,ys)

        accelerating=bg["q"]<0

        check(
            "POSITIVE_DUST_BACKGROUND_"+str(N)+"_"+str(p),
            bg["rho"]>0 and bg["Fp"]>0
        )

        print("METRICS :=",N)
        print("MASSLESS_WEIGHT :=",p)
        print("DECELERATION :=",s.N(bg["q"],18))
        print("ACCELERATING :=",accelerating)

        for wave in (
            q(1,10),
            q(1),
            q(10),
            q(100)
        ):

            tag=f"{N}_{p}_{wave}"

            Z,nv,nt=assemble(bg,wave)

            intermediate,shift_block=schur(Z,nv+nt)

            assert intermediate is not None

            shift_inertia,_=inertia(shift_block)

            check(
                "POSITIVE_SHIFT_BLOCK_"+tag,
                shift_inertia==(N,0,0)
            )

            physical,trace_block=schur(
                intermediate,nv
            )

            accelerating_cases+=int(bool(accelerating))

            if physical is None:

                singular+=1

                records.append({
                    "metrics":N,
                    "massless_weight":str(p),
                    "wave":str(wave),
                    "accelerating":bool(accelerating),
                    "status":"SINGULAR_RESIDUAL_CONSTRAINT",
                    "deceleration":str(bg["q"])
                })

                print("RESIDUAL_TRACE_BLOCK := SINGULAR")
                continue

            full_aux_result,full_aux_block=schur(Z,nv)

            eq(
                "INDEPENDENT_SIMULTANEOUS_REDUCTION_"+tag,
                full_aux_result,physical
            )

            trace_inertia,_=inertia(trace_block)

            physical_inertia,witnesses=inertia(physical)

            full_inertia,_=inertia(Z)

            aux_inertia,_=inertia(full_aux_block)

            check(
                "EXACT_HAYNSWORTH_INERTIA_IDENTITY_"+tag,
                full_inertia==tuple(
                    physical_inertia[i]+aux_inertia[i]
                    for i in range(3)
                )
            )

            if physical_inertia[1]>0:

                result="NEGATIVE_KINETIC_DIRECTION"

                negative+=1

                check(
                    "EXACT_NEGATIVE_KINETIC_WITNESS_"+tag,
                    len(witnesses)>0
                )

            elif physical_inertia[2]>0:

                result="DEGENERATE_KINETIC_OPERATOR"
                degenerate+=1

            else:

                result="POSITIVE_KINETIC_OPERATOR"
                positive+=1

            records.append({
                "metrics":N,
                "massless_weight":str(p),
                "wave":str(wave),
                "accelerating":bool(accelerating),
                "deceleration":str(bg["q"]),
                "status":result,
                "physical_inertia":list(physical_inertia),
                "trace_block_inertia":list(trace_inertia),
                "negative_witnesses":witnesses,
                "physical_matrix":[
                    [str(physical[i,j])
                     for j in range(nv)]
                    for i in range(nv)
                ]
            })

            print("WAVE :=",wave)

            print(
                "TRACE_BLOCK_INERTIA :=",
                trace_inertia
            )

            print(
                "PHYSICAL_KINETIC_INERTIA :=",
                physical_inertia
            )

            print("SCALAR_RESULT :=",result)

check(
    "COMPLETE_FINITE_SCALAR_CASE_ACCOUNTING",
    len(records)==36
)

check(
    "EXACT_INERTIA_CASE_ACCOUNTING",
    positive+negative+degenerate+singular==36
)

accelerating_negative=sum(
    r["accelerating"]
    and r["status"]=="NEGATIVE_KINETIC_DIRECTION"
    for r in records
)

accelerating_positive=sum(
    r["accelerating"]
    and r["status"]=="POSITIVE_KINETIC_OPERATOR"
    for r in records
)

print("\n=== FINAL CHECKPOINT ===")

status={
    "TOTAL_CHECKS":checks,
    "EXACT_BACKGROUND_IDENTITIES":"PASS",
    "EXACT_INERTIA_CERTIFICATES":"PASS",
    "FINITE_DUST_BACKGROUND_FIXTURES":9,
    "FINITE_SCALAR_CASES":len(records),
    "ACCELERATING_SCALAR_CASES":accelerating_cases,
    "POSITIVE_KINETIC_CASES":positive,
    "NEGATIVE_KINETIC_CASES":negative,
    "DEGENERATE_KINETIC_CASES":degenerate,
    "SINGULAR_RESIDUAL_CONSTRAINT_CASES":singular,
    "ACCELERATING_POSITIVE_CASES":accelerating_positive,
    "ACCELERATING_NEGATIVE_CASES":accelerating_negative,
    "RESIDUAL_TRACE_TIME_DERIVATIVES":"RETAINED",
    "PHYSICAL_SCALAR_KINETIC_OPERATOR":
        "CANDIDATE_FINITE_ROOT_FLAT_GAUGE_REDUCTION",
    "SPECTRAL_FIXTURE_CLASS":
        "SYNTHETIC_POSITIVE_FINITE_STAR",
    "INDEPENDENT_FULL_ACTION_DERIVATION":"OPEN",
    "CONTINUUM_PHYSICAL_SCALAR_KINETICS":"OPEN",
    "PHYSICAL_SCALAR_GRADIENT_OPERATOR":"OPEN",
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

print("PHYSICAL_SCALAR_KINETIC_AUDIT := PASS")
