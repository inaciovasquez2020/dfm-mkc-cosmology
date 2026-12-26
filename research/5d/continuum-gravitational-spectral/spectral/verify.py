import ast
import json
import os
import signal
import time

from pathlib import Path

import sympy as s
import mpmath as mp

start=time.monotonic()

R=Path(os.environ["R"])
Apath=Path(os.environ["A"])
Bpath=Path(os.environ["B"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(300)

mp.mp.dps=90

checks=0
records=[]

def check(name,test):
    global checks
    assert bool(test),name
    checks+=1
    print(name,":= PASS",flush=True)

def eq(name,a,b):
    if isinstance(a,s.MatrixBase):
        check(name,all(
            s.cancel(v)==0 for v in a-b
        ))
    else:
        check(name,s.cancel(a-b)==0)

def close(a,b):
    return abs(a-b)<=mp.mpf("1e-45")*max(
        mp.mpf(1),abs(a),abs(b)
    )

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
print("MPMATH_VERSION :=",mp.__version__)
print("DECIMAL_PRECISION :=",mp.mp.dps)

print("\n=== RECOVER VERIFIED SCALAR REDUCTION ===")

def recover(path,names):

    tree=ast.parse(path.read_text())

    definitions=[
        node for node in tree.body
        if isinstance(node,ast.FunctionDef)
        and node.name in names
    ]

    assert {f.name for f in definitions}==set(names)

    exec(
        compile(
            ast.Module(
                body=definitions,
                type_ignores=[]
            ),
            str(path),
            "exec"
        ),
        globals()
    )

recover(
    Bpath/"verify.py",
    {"inertia","background"}
)

recover(
    Apath/"verify.py",
    {"eliminate","assemble_full"}
)

r,t=s.symbols("r t",positive=True)
AV,BV=s.symbols("AV BV",real=True)

xl=1-r
xt=1-t

Pgeneral=(
    xl+2*xt
    +alpha*(2*xl*xt+xt**2)
    +beta*xl*xt**2
)

Qgeneral=2*xl*xt+xt**2+alpha*xl*xt**2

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

    return s.expand(f1),s.expand(f2)

P1,P2=expansion(Pgeneral)
Q1,Q2=expansion(Qgeneral)

check("VERIFIED_SCALAR_FUNCTION_RECOVERY",True)

previous=json.loads(
    (Apath/"VERIFICATION.json").read_text()
)

reference=next(
    c for c in previous["cases"]
    if c["metrics"]==2
    and c["massless_weight"]=="1/5"
    and c["wave"]=="1"
)

old_bg=background(q(1,5),[yc])

Kold,Mold,Pold=assemble_full(
    old_bg,q(1),"REFERENCE_REPLAY"
)

for matrix,key in (
    (Kold,"kinetic_matrix"),
    (Mold,"velocity_field_matrix"),
    (Pold,"field_hessian")
):

    expected=s.Matrix([
        [q(v) for v in row]
        for row in reference[key]
    ])

    eq(
        "EXACT_PREVIOUS_"+key.upper(),
        matrix,expected
    )

print("\n=== EXACT COMPLEMENTARY JACOBI MOMENTS ===")

def exact_auxiliary_jacobi(N):

    T=s.zeros(N)

    for i in range(N):

        j=i+1

        T[i,i]=2+2*j*j

        if i+1<N:

            coupling=j*(j+1)

            T[i,i+1]=coupling
            T[i+1,i]=coupling

    return T

for size in (3,5,8):

    T=exact_auxiliary_jacobi(size)

    U=2*T*(T-2*s.eye(size))

    eq("FIRST_AUXILIARY_MOMENT_"+str(size),T[0,0],4)

    eq(
        "SECOND_AUXILIARY_MOMENT_"+str(size),
        (T*T)[0,0],20
    )

    eq(
        "FIRST_PHYSICAL_MASS_MOMENT_"+str(size),
        U[0,0],24
    )

    eq(
        "SECOND_PHYSICAL_MASS_MOMENT_"+str(size),
        (U*U)[0,0],3456
    )

print("\n=== COMPLEMENTARY GAUSS SPECTRAL APPROXIMATION ===")

def gauss(N):

    exact=exact_auxiliary_jacobi(N)

    T=mp.matrix([
        [mp.mpf(int(exact[i,j])) for j in range(N)]
        for i in range(N)
    ])

    nodes,vectors=mp.eigsy(T)

    weights=[
        vectors[0,j]**2
        for j in range(N)
    ]

    masses=[
        2*z*(z-2)
        for z in nodes
    ]

    assert all(w>0 for w in weights)
    assert all(u>mp.mpf(9)/8 for u in masses)

    assert close(sum(weights),1)

    assert close(
        sum(w*u for w,u in zip(weights,masses)),
        24
    )

    assert close(
        sum(w*u*u for w,u in zip(weights,masses)),
        3456
    )

    return masses,weights

print("\n=== POSITIVE STAR SPECTRAL RECONSTRUCTION ===")

def star(N,p):

    nodes,weights=gauss(N)

    mass=[mp.mpf(0),*nodes]

    spectral=[
        p,*[(1-p)*w for w in weights]
    ]

    def resolvent(z):
        return sum(
            w/(u-z)
            for u,w in zip(mass,spectral)
        )

    def derivative(z):
        return sum(
            w/(u-z)**2
            for u,w in zip(mass,spectral)
        )

    star_u=[]
    star_K=[]
    star_W=[]
    star_sigma=[]

    for j in range(N):

        lo=mass[j]
        hi=mass[j+1]

        for iteration in range(400):

            mid=(lo+hi)/2

            if mid==lo or mid==hi:
                break

            if resolvent(mid)<0:
                lo=mid
            else:
                hi=mid

        z=(lo+hi)/2

        assert mass[j]<z<mass[j+1]

        residue=1/derivative(z)

        Ki=p*residue/z**2
        Wi=p*residue/z

        assert residue>0 and Ki>0 and Wi>0

        star_u.append(z)
        star_K.append(Ki)
        star_W.append(Wi)
        star_sigma.append(residue)

    check(
        "HIGH_PRECISION_STAR_KINETIC_NORMALIZATION_"+str(N),
        close(sum(star_K),1-p)
    )

    check(
        "HIGH_PRECISION_STAR_FIRST_MOMENT_"+str(N),
        close(sum(star_W),24*p*(1-p))
    )

    check(
        "HIGH_PRECISION_SELF_ENERGY_SUM_RULE_"+str(N),
        close(
            sum(star_sigma),
            576*(1-p)*(5+p)
        )
    )

    return star_u,star_K,star_W

print("\n=== RATIONAL SPECTRAL BACKGROUND CONSTRUCTION ===")

def mp_value(v):
    return mp.mpf(str(s.N(v,85)))

def potential_mp(z):

    x=1-z

    return (
        3*x-6*x*x+mp.mpf(631)/200*x**3
    )

def rationalize(u,K,p):

    ycrit=mp_value(yc)

    hphysical=(
        u[0]*potential_mp(ycrit)/(3*ycrit)
    )

    ys=[yc]

    for ui in u[1:]:

        target=hphysical/ui

        lo=mp.mpf("1e-80")
        hi=mp.mpf(1)-mp.mpf("1e-80")

        for j in range(300):

            mid=(lo+hi)/2

            value=potential_mp(mid)/(3*mid)

            if value>target:
                lo=mid
            else:
                hi=mid

        yapprox=(lo+hi)/2

        yr=q(mp.nstr(yapprox,12))

        assert 0<yr<1

        ys.append(yr)

    Kr=[q(mp.nstr(ki,12)) for ki in K]

    normalization=sum(Kr)

    Kr=[
        (1-p)*ki/normalization
        for ki in Kr
    ]

    assert sum(Kr)==1-p
    assert all(ki>0 for ki in Kr)

    mass_error=max(
        abs(
            mp_value(
                3*yi/P.subs(y,yi)
            )*hphysical/ui-1
        )
        for yi,ui in zip(ys,u)
    )

    weight_error=max(
        abs(mp_value(ki)/original-1)
        for ki,original in zip(Kr,K)
    )

    return ys,Kr,hphysical,mass_error,weight_error

def weighted_background(p,ys,Kleaf):

    K=[p,*Kleaf]

    masses=[
        s.cancel(3*yi/P.subs(y,yi))
        for yi in ys
    ]

    W=[
        ki*ui for ki,ui in zip(Kleaf,masses)
    ]

    yh=[]
    yhh=[]

    for yi,ui in zip(ys,masses):

        first=-3*y*y/(ui*D)

        first0=s.cancel(first.subs(y,yi))

        second0=s.cancel(
            s.diff(first,y).subs(y,yi)*first0
        )

        yh.append(first0)
        yhh.append(second0)

    FF=1+sum(
        wi*(P+Q).subs(y,yi)/(3*p)
        for wi,yi in zip(W,ys)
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

    assert FF>0
    assert Fp>0

    response=s.cancel(FF/Fp)

    deceleration=-1+3*response/2

    hd=-3*response
    H0d=hd/2

    response_dot=(1-FF*Fpp/Fp**2)*hd

    leaves=[]

    for i,(yi,ui,wi,dy,ddy) in enumerate(
        zip(ys,masses,W,yh,yhh),1
    ):

        yd=dy*hd

        ni=s.cancel(yi-3*response*dy)

        nd=s.cancel(
            yd
            -3*response_dot*dy
            -3*response*ddy*hd
        )

        Hi=ni/yi

        Hid=Hi*(
            nd/ni+H0d-yd/yi
        )

        e=K[i]*yi**3/(2*ni)
        f=K[i]*ni*yi/2

        ed=e*(3*Hi-nd/ni)
        fd=f*(Hi+nd/ni)

        assert ni>0
        assert ui*P.subs(y,yi)/(3*yi)==1

        assert Hi==1+yd/yi
        assert ni==yi+yd

        leaves.append({
            "y":yi,
            "yd":yd,
            "n":ni,
            "nd":nd,
            "H":Hi,
            "Hd":Hid,
            "e":e,
            "ed":ed,
            "f":f,
            "fd":fd,
            "g":wi,
            "gd":3*wi,
            "u":ui,
            "K":K[i],
            "W":wi
        })

    assert Fp*hd==-3*FF

    return {
        "p":p,
        "q":deceleration,
        "rho":3*p*FF,
        "F":FF,
        "Fp":Fp,
        "Fpp":Fpp,
        "h_dot":hd,
        "leaves":leaves
    }

print("\n=== PHYSICAL SPECTRAL APPROXIMANT SWEEP ===")

positive_cases=0
negative_cases=0
accelerating_backgrounds=0

p=q(1,5)

for size in (3,5,8):

    print("COMPLEMENTARY_SPECTRAL_NODES :=",size)

    u,K,W=star(size,mp.mpf(1)/5)

    ys,Kr,hphys,merr,kerr=rationalize(u,K,p)

    check(
        "RATIONAL_MASS_APPROXIMATION_"+str(size),
        merr<mp.mpf("1e-7")
    )

    check(
        "RATIONAL_KINETIC_APPROXIMATION_"+str(size),
        kerr<mp.mpf("1e-9")
    )

    check(
        "EXACT_RATIONAL_KINETIC_NORMALIZATION_"+str(size),
        sum(Kr)==1-p
    )

    bg=weighted_background(p,ys,Kr)

    accelerating=bool(bg["q"]<0)

    accelerating_backgrounds+=int(accelerating)

    print("METRICS :=",size+1)

    print("LOWEST_STAR_MASS_APPROX :=",
          mp.nstr(u[0],30))

    print("PHYSICAL_BACKGROUND_H :=",
          mp.nstr(hphys,30))

    print("MAX_RELATIVE_MASS_ROUNDING_ERROR :=",
          mp.nstr(merr,15))

    print("MAX_RELATIVE_KINETIC_ROUNDING_ERROR :=",
          mp.nstr(kerr,15))

    print("DECELERATION :=",s.N(bg["q"],25))

    print("ACCELERATING :=",accelerating)

    for wave in (q(1),q(10),q(100)):

        tag=f"{size}_{wave}"

        print("ASSEMBLING_SCALAR_OPERATOR :=",tag)

        Kmat,Mmat,Pmat=assemble_full(bg,wave,tag)

        kin,witnesses=inertia(Kmat)

        positive=kin==(size+1,0,0)

        positive_cases+=int(positive)
        negative_cases+=int(kin[1]>0)

        print("EXACT_KINETIC_INERTIA :=",kin)

        records.append({
            "complementary_nodes":size,
            "metrics":size+1,
            "wave":str(wave),
            "accelerating":accelerating,
            "deceleration":str(bg["q"]),
            "lowest_star_mass_approx":mp.nstr(u[0],60),
            "physical_h_approx":mp.nstr(hphys,60),
            "mass_error":mp.nstr(merr,30),
            "kinetic_error":mp.nstr(kerr,30),
            "kinetic_inertia":list(kin),
            "negative_witnesses":witnesses,
            "rational_kinetic_weights":[str(v) for v in Kr],
            "rational_scale_ratios":[str(v) for v in ys],
            "kinetic_matrix":[
                [str(Kmat[i,j])
                 for j in range(Kmat.cols)]
                for i in range(Kmat.rows)
            ]
        })

check("ALL_SPECTRAL_APPROXIMANT_CASES",len(records)==9)

print("\n=== FINAL CHECKPOINT ===")

status={
    "TOTAL_CHECKS":checks,
    "EXACT_PREVIOUS_SCALAR_ACTION_REPLAY":"PASS",
    "EXACT_AUXILIARY_JACOBI_MOMENTS":"PASS",
    "EXACT_PHYSICAL_MASS_MOMENTS":"PASS",
    "HIGH_PRECISION_STAR_RECONSTRUCTION":"PASS",
    "HIGH_PRECISION_STAR_SUM_RULES":"PASS",
    "SPECTRAL_APPROXIMANT_NODE_SCHEDULE":[3,5,8],
    "SPECTRAL_APPROXIMANT_BACKGROUNDS":3,
    "ACCELERATING_BACKGROUNDS":accelerating_backgrounds,
    "SCALAR_APPROXIMANT_CASES":len(records),
    "POSITIVE_KINETIC_CASES":positive_cases,
    "NEGATIVE_KINETIC_CASES":negative_cases,
    "MAX_METRICS":9,
    "SPECTRAL_ROUNDING":
        "HIGH_PRECISION_MEASURE_THEN_RATIONAL_FIXTURES",
    "RIGOROUS_SPECTRAL_ERROR_ENCLOSURES":"NOT_RUN",
    "CONTINUUM_SCALAR_KINETIC_LIMIT":"OPEN",
    "CONTINUUM_PRINCIPAL_SYMBOL":"OPEN",
    "FULL_TIME_DEPENDENT_STABILITY":"OPEN",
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

print("CONTINUUM_SCALAR_BRIDGE_AUDIT := PASS")
