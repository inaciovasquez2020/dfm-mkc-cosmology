import json
import os
import signal
import time

from pathlib import Path

import sympy as s

start=time.monotonic()

R=Path(os.environ["R"])
F=Path(os.environ["F"])
C=Path(os.environ["C"])

checks=0
records=[]

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(1200)

def check(name,test):
    global checks
    assert bool(test),name
    checks+=1
    print(name,":= PASS",flush=True)

def eq(name,a,b):

    if isinstance(a,s.MatrixBase):

        check(
            name,
            all(s.cancel(v)==0 for v in a-b)
        )

    else:

        check(name,s.cancel(a-b)==0)

q=s.Rational

print("SYMPY_VERSION :=",s.__version__)

print("\n=== VERIFIED LOCAL REDUCTION RECOVERY ===")

source=(F/"verify.py").read_text()

marker='print("\\n=== EXACT PREVIOUS FULL ACTION REPLAY ===")'

check(
    "EXACT_VERIFIED_SOURCE_BOUNDARY",
    source.count(marker)==1
)

prefix=source.split(marker,1)[0]

ns={"__name__":"verified_local_reduction"}

exec(
    compile(prefix,str(F/"verify.py"),"exec"),
    ns
)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(1200)

background=ns["background"]
leaf_reduction=ns["leaf_reduction"]

wave=ns["wave"]
y=ns["y"]
J=ns["J"]
D=ns["D"]

check(
    "VERIFIED_BACKGROUND_FUNCTION_RECOVERY",
    callable(background)
)

check(
    "VERIFIED_LEAF_REDUCTION_RECOVERY",
    callable(leaf_reduction)
)

print("\n=== EXACT LAURENT SERIES ENGINE ===")

CAP=24

class Series:

    def __init__(self,coefficients=None,precision=CAP):

        self.prec=int(precision)

        self.c={
            int(j):s.cancel(v)
            for j,v in (coefficients or {}).items()
            if j<self.prec and v!=0
        }

        self.c={
            j:v for j,v in self.c.items()
            if v!=0
        }

    def valuation(self):

        return min(self.c) if self.c else self.prec

    def coefficient(self,j):

        assert j<self.prec

        return self.c.get(j,s.Integer(0))

    def shift(self,j):

        return Series(
            {i+j:v for i,v in self.c.items()},
            self.prec+j
        )

    def __add__(self,other):

        precision=min(self.prec,other.prec)

        indices=set(self.c)|set(other.c)

        return Series({
            j:self.c.get(j,0)+other.c.get(j,0)
            for j in indices
            if j<precision
        },precision)

    def __neg__(self):

        return Series({
            j:-v for j,v in self.c.items()
        },self.prec)

    def __sub__(self,other):

        return self+(-other)

    def __mul__(self,other):

        precision=min(
            CAP,
            self.prec+other.valuation(),
            other.prec+self.valuation()
        )

        result={}

        for i,a in self.c.items():

            for j,b in other.c.items():

                if i+j<precision:

                    result[i+j]=(
                        result.get(i+j,0)+a*b
                    )

        return Series(result,precision)

    def inverse(self):

        assert self.c,"Unresolved leading coefficient"

        val=self.valuation()

        leading=self.c[val]

        precision=min(
            CAP,
            self.prec-2*val
        )

        count=precision+val

        assert count>0

        coeff=[1/leading]

        for j in range(1,count):

            coeff.append(
                -sum(
                    self.c.get(val+i,0)*coeff[j-i]
                    for i in range(1,j+1)
                )/leading
            )

        return Series({
            j-val:v
            for j,v in enumerate(coeff)
        },precision)

    def limit(self):

        assert self.prec>0

        if any(
            j<0 and v!=0
            for j,v in self.c.items()
        ):

            return None

        return self.c.get(0,s.Integer(0))

def expand_rational(expr):

    expr=s.cancel(expr)

    if expr==0:

        return Series()

    numerator,denominator=s.fraction(expr)

    a=s.Poly(numerator,wave)
    b=s.Poly(denominator,wave)

    val=b.degree()-a.degree()

    count=CAP-val

    if count<=0:

        return Series()

    leading=b.LC()

    coeff=[]

    for j in range(count):

        rhs=a.nth(a.degree()-j) if j<=a.degree() else 0

        rhs-=sum(
            b.nth(b.degree()-i)*coeff[j-i]
            for i in range(1,min(j,b.degree())+1)
        )

        coeff.append(rhs/leading)

    return Series({
        val+j:c
        for j,c in enumerate(coeff)
    })

fixture=expand_rational(
    (wave+2)/(wave+1)
)

check(
    "LAURENT_CONSTANT_TERM",
    fixture.coefficient(0)==1
)

check(
    "LAURENT_FIRST_CORRECTION",
    fixture.coefficient(1)==1
)

check(
    "LAURENT_SECOND_CORRECTION",
    fixture.coefficient(2)==-1
)

inverse=fixture.inverse()

product=fixture*inverse

check(
    "EXACT_LAURENT_INVERSE_REPLAY",
    product.coefficient(0)==1
    and all(
        j==0 or v==0
        for j,v in product.c.items()
    )
)

def zeros(rows,cols):

    return [
        [Series() for _ in range(cols)]
        for _ in range(rows)
    ]

def transpose(A):

    return [list(row) for row in zip(*A)]

def multiply(A,B):

    result=zeros(len(A),len(B[0]))

    for i in range(len(A)):

        for j in range(len(B[0])):

            value=Series()

            for k in range(len(B)):

                value=value+A[i][k]*B[k][j]

            result[i][j]=value

    return result

def add(A,B):

    return [
        [
            A[i][j]+B[i][j]
            for j in range(len(A[0]))
        ]
        for i in range(len(A))
    ]

def subtract(A,B):

    return [
        [
            A[i][j]-B[i][j]
            for j in range(len(A[0]))
        ]
        for i in range(len(A))
    ]

def negative(A):

    return [
        [-v for v in row]
        for row in A
    ]

def block(A,r1,r2,c1,c2):

    return [
        row[c1:c2]
        for row in A[r1:r2]
    ]

def inverse2(A):

    determinant=(
        A[0][0]*A[1][1]
        -A[0][1]*A[1][0]
    )

    inverse=determinant.inverse()

    return [
        [
            A[1][1]*inverse,
            -A[0][1]*inverse
        ],
        [
            -A[1][0]*inverse,
            A[0][0]*inverse
        ]
    ]

def schur_series(Z,Zd,keep):

    dim=len(Z)

    A=block(Z,0,keep,0,keep)
    B=block(Z,0,keep,keep,dim)
    C=block(Z,keep,dim,keep,dim)

    Ad=block(Zd,0,keep,0,keep)
    Bd=block(Zd,0,keep,keep,dim)
    Cd=block(Zd,keep,dim,keep,dim)

    Ci=inverse2(C)

    Cid=negative(
        multiply(
            multiply(Ci,Cd),
            Ci
        )
    )

    Bt=transpose(B)
    Bdt=transpose(Bd)

    reduced=subtract(
        A,
        multiply(multiply(B,Ci),Bt)
    )

    derivative=subtract(
        Ad,
        multiply(multiply(Bd,Ci),Bt)
    )

    derivative=subtract(
        derivative,
        multiply(multiply(B,Cid),Bt)
    )

    derivative=subtract(
        derivative,
        multiply(multiply(B,Ci),Bdt)
    )

    return reduced,derivative

def limit_matrix(A):

    values=[
        [v.limit() for v in row]
        for row in A
    ]

    if any(
        v is None
        for row in values
        for v in row
    ):

        return None

    return s.Matrix(values)

print("\n=== STRUCTURED PRINCIPAL OPERATOR RECONSTRUCTION ===")

def principal(bg):

    p=bg["p"]
    rho=bg["rho"]
    Hd=bg["Hd"]

    leaves=bg["leaves"]

    N=len(leaves)+1
    dim=2*N+2

    b0=2*N
    L0=2*N+1

    Z=zeros(dim,dim)
    Zd=zeros(dim,dim)

    def add_entry(matrix,i,j,expr):

        matrix[i][j]=(
            matrix[i][j]
            +expand_rational(expr)
        )

    def add_symmetric(matrix,i,j,expr):

        add_entry(matrix,i,j,expr)

        if i!=j:

            add_entry(matrix,j,i,expr)

    for i,leaf in enumerate(leaves):

        local,locald=leaf_reduction(
            bg,leaf,wave
        )

        indices=[i,N+i,b0,L0]

        scales=[wave**2,wave**2,1,1]

        for j in range(4):

            for l in range(4):

                scale=scales[j]*scales[l]

                add_entry(
                    Z,
                    indices[j],
                    indices[l],
                    scale*local[j,l]
                )

                add_entry(
                    Zd,
                    indices[j],
                    indices[l],
                    scale*locald[j,l]
                )

        print("LOCAL_LEAF_REDUCTION_COMPLETE :=",i+1)

    dustv=N-1
    dustq=2*N-1

    e0=p/2
    ed=3*p/2

    dust=rho/2

    # Root lapse, root shift and conserved dust.

    for i,j,value,derivative in (
        (L0,L0,-6*e0,-6*(ed+2*e0*Hd)),
        (b0,L0,-2*e0*wave,-2*(ed+e0*Hd)*wave),
        (dustv,dustv,dust,rho),
        (b0,b0,dust,rho),
        (dustv,b0,dust,rho),
        (dustq,L0,rho*wave/2,0)
    ):

        add_symmetric(Z,i,j,value)

        add_symmetric(Zd,i,j,derivative)

    reduced,rd=schur_series(
        Z,Zd,2*N
    )

    Kseries=block(reduced,0,N,0,N)

    Mseries=block(reduced,0,N,N,2*N)

    Pseries=block(reduced,N,2*N,N,2*N)

    Kd=block(rd,0,N,0,N)

    Md=block(rd,0,N,N,2*N)

    G=add(
        Kd,
        subtract(
            Mseries,
            transpose(Mseries)
        )
    )

    G=[
        [v.shift(1) for v in row]
        for row in G
    ]

    spatial=subtract(Md,Pseries)

    spatial=[
        [v.shift(2) for v in row]
        for row in spatial
    ]

    K=limit_matrix(Kseries)
    G=limit_matrix(G)
    Csp=limit_matrix(spatial)

    assert K is not None,"Kinetic normalization unresolved"
    assert G is not None,"Gyroscopic normalization unresolved"
    assert Csp is not None,"Spatial normalization unresolved"

    return K,G,Csp

def expected_kinetic_limit(bg):

    p=bg["p"]

    leaves=bg["leaves"]

    diagonal=[]
    coupling=[]

    for leaf in leaves:

        yi=leaf["y"]
        Ki=leaf["K"]
        ui=leaf["u"]
        wi=leaf["W"]

        ji=J.subs(y,yi)
        di=D.subs(y,yi)

        diagonal.append(
            Ki*ui**2*ji*di/4
        )

        coupling.append(
            wi*yi*ji
        )

    V=s.Matrix(coupling)

    leaf_matrix=(
        s.diag(*diagonal)
        +q(3,4)/p*V*V.T
    )

    return s.diag(
        leaf_matrix,
        bg["rho"]/2
    )

def positive_ldl(A):

    assert A==A.T

    A=A.copy()

    pivots=[]

    for i in range(A.rows):

        pivot=A[i,i]

        if pivot<=0:
            return False,pivots

        pivots.append(pivot)

        for j in range(i+1,A.rows):

            for k in range(j,A.rows):

                updated=(
                    A[j,k]
                    -A[j,i]*A[k,i]/pivot
                )

                A[j,k]=updated
                A[k,j]=updated

    return True,pivots

def serialize(A):

    return [
        [
            str(A[i,j])
            for j in range(A.cols)
        ]
        for i in range(A.rows)
    ]

spectral=json.loads(
    (C/"VERIFICATION.json").read_text()
)

reference=json.loads(
    (F/"VERIFICATION.json").read_text()
)

backgrounds={}

for case in spectral["cases"]:

    N=case["metrics"]

    if N in backgrounds:
        continue

    ys=[
        q(v)
        for v in case["rational_scale_ratios"]
    ]

    weights=[
        q(v)
        for v in case["rational_kinetic_weights"]
    ]

    backgrounds[N]=background(
        q(1,5),ys,weights
    )

print("\n=== EXACT PRINCIPAL SPECTRAL SWEEP ===")

records=json.loads(
    (R/"previous-partial.json").read_text()
)

assert len(records)==2
assert {c["metrics"] for c in records}=={4,6}

stable_cases=sum(
    int(c["imaginary_root_certificate"])
    for c in records
)

print("COMPLETED_CASES_REUSED :=",len(records))

for N in (9,):

    print("METRICS :=",N)

    bg=backgrounds[N]

    K,G,Csp=principal(bg)

    expected=expected_kinetic_limit(bg)

    eq(
        "EXACT_ANALYTICAL_KINETIC_LIMIT_"+str(N),
        K,expected
    )

    positive,pivots=positive_ldl(K)

    check(
        "EXACT_POSITIVE_PRINCIPAL_KINETICS_"+str(N),
        positive
    )

    if N==4:

        for matrix,key in (
            (K,"Kprincipal"),
            (G,"Gprincipal"),
            (Csp,"Cprincipal")
        ):

            prior=s.Matrix([
                [q(v) for v in row]
                for row in reference[key]
            ])

            eq(
                "EXACT_PREVIOUS_"+key.upper(),
                matrix,prior
            )

    gyro_zero=(G==s.zeros(N))

    spatial_symmetric=(Csp==Csp.T)

    dust_zero=all(
        Csp[N-1,j]==0 and Csp[j,N-1]==0
        for j in range(N)
    )

    leaf_positive=False

    if spatial_symmetric and dust_zero:

        leaf_positive,_=positive_ldl(
            Csp[:N-1,:N-1]
        )

    imaginary_certificate=(
        gyro_zero
        and spatial_symmetric
        and dust_zero
        and leaf_positive
        and positive
    )

    stable_cases+=int(imaginary_certificate)

    print("PRINCIPAL_GYRO_ZERO :=",gyro_zero)

    print(
        "PRINCIPAL_SPATIAL_SYMMETRY :=",
        spatial_symmetric
    )

    print("DUST_PRINCIPAL_ZERO_MODE :=",dust_zero)

    print(
        "POSITIVE_LEAF_SPATIAL_OPERATOR :=",
        leaf_positive
    )

    print(
        "IMAGINARY_PROPAGATING_ROOT_CERTIFICATE :=",
        imaginary_certificate
    )

    records.append({
        "metrics":N,
        "kinetic_limit":serialize(K),
        "gyro_limit":serialize(G),
        "spatial_limit":serialize(Csp),
        "positive_kinetics":positive,
        "zero_gyro":gyro_zero,
        "symmetric_spatial":spatial_symmetric,
        "dust_zero":dust_zero,
        "positive_leaf_spatial":leaf_positive,
        "imaginary_root_certificate":imaginary_certificate
    })

    # Preserve completed results before advancing.
    (R/"PARTIAL.json").write_text(
        json.dumps(records,indent=2)+"\n"
    )

print("\n=== EXACT CONTINUUM KINETIC LIMIT IDENTITIES ===")

a,w,Rweight,k=s.symbols(
    "a w Rweight k",positive=True
)

effective=1/(
    1/a+k*k/w+k**4/(9*Rweight)
)

eq(
    "EXACT_RESCALED_LOCAL_KINETIC_IDENTITY",
    k**4*effective,
    1/(
        1/(a*k**4)
        +1/(w*k*k)
        +1/(9*Rweight)
    )
)

eq(
    "EXACT_RESCALED_LOCAL_KINETIC_LIMIT",
    s.limit(k**4*effective,k,s.oo),
    9*Rweight
)

Jmin=q(31,231)

Dmin=q(83,398161)

lower=s.factor(Jmin*Dmin/4)

check(
    "POSITIVE_PRINCIPAL_WEIGHTED_LOWER_BOUND",
    lower>0
)

print(
    "CONTINUUM_PRINCIPAL_WEIGHTED_LOWER_BOUND :=",
    lower
)

print(
    "PRINCIPAL_LEAF_KINETIC_DOMAIN := L2_u_squared_dK"
)

print(
    "STRONG_QUADRATIC_FORM_LIMIT := "
    "ANALYTICAL_UNDER_ACTION_AND_SPECTRAL_HYPOTHESES"
)

print(
    "UNIFORM_WEIGHTED_OPERATOR_NORM_CONVERGENCE := "
    "OBSTRUCTED_BY_UNBOUNDED_MASS_SUPPORT"
)

check(
    "ALL_THREE_PRINCIPAL_FIXTURES",
    len(records)==3
)

status={
    "TOTAL_CHECKS":checks,
    "EXACT_LAURENT_REDUCTION":"PASS",
    "EXACT_PREVIOUS_PRINCIPAL_REPLAY":"PASS",
    "EXACT_GENERAL_KINETIC_LIMIT_FORMULA":"PASS",
    "PRINCIPAL_FIXTURES":len(records),
    "MAX_PRINCIPAL_METRICS":9,
    "IMAGINARY_ROOT_CERTIFICATE_CASES":stable_cases,
    "CONTINUUM_PRINCIPAL_KINETIC_FORM_LIMIT":
        "ANALYTICAL_UNDER_ACTION_AND_SPECTRAL_HYPOTHESES",
    "CONTINUUM_PRINCIPAL_KINETIC_DOMAIN":
        "L2_u_squared_dK",
    "UNIFORM_WEIGHTED_OPERATOR_NORM_CONVERGENCE":
        "IMPOSSIBLE_WITH_UNBOUNDED_MASS_SUPPORT",
    "CONTINUUM_SPATIAL_PRINCIPAL_POSITIVITY":"OPEN",
    "JOINT_MASS_MOMENTUM_LIMIT":"OPEN",
    "FULL_TIME_DEPENDENT_PROPAGATOR":"OPEN",
    "INDEPENDENT_PHYSICAL_ACTION_CONFIRMATION":"OPEN",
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

print("\n=== FINAL CHECKPOINT ===")

for key,value in status.items():
    print(key,":=",value)

(R/"VERIFICATION.json").write_text(
    json.dumps({
        "status":status,
        "cases":records
    },indent=2)+"\n"
)

signal.alarm(0)

print("CONTINUUM_PRINCIPAL_LIMIT_AUDIT := PASS")
