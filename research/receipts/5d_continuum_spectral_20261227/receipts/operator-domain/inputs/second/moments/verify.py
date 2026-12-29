import os
import json
import signal
from pathlib import Path
from fractions import Fraction as Q

R=Path(os.environ["R"])
OLD=Path(os.environ["OLD"])

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(1800)

print("=== AUTHENTICATED EXACT DENSITY ENGINE ===")

source=(OLD/"atom/verify.py").read_text()

marker='print("=== ISOLATED ATOM SIGN BRACKET ===")'

assert source.count(marker)==1

exec(
    compile(
        source.split(marker,1)[0],
        str(OLD/"atom/verify.py"),
        "exec"
    ),
    globals()
)

previous=json.loads(
    (OLD/"VERIFICATION.json").read_text()
)

p=Q(1,5)
total=1-p

def integral_bounds(z,k):
    assert 0<=z<edge
    assert isinstance(k,int) and k>=1

    lower=0
    upper=0

    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        h=r-l

        glL,glU=gs[i]
        grL,grU=gs[i+1]

        deltaL=max(Q(0),glL-grU)
        deltaU=max(Q(0),glU-grL)

        den=mass(l)-z
        assert den>0

        bl=numerator(l)/(mass(l)-z)**k
        br=numerator(r)/(mass(r)-z)**k

        N=numerator(r)
        N1=6*r*r+Q(1,2)
        N2=12*r

        M1=8*r**3+10*r
        M2=24*r*r+10

        # Uniform exact bound on |b''|,
        # where b(x)=N(x)/(M(x)-z)^k.
        b2=(
            N2/den**k
            +2*k*N1*M1/den**(k+1)
            +k*N*M2/den**(k+1)
            +k*(k+1)*N*M1*M1/den**(k+2)
        )

        # Linear interpolation error:
        # |b-linear(b)| <= h^2 sup|b''|/8.
        interpolation_error=b2*h*h*deltaU/8

        # g(x)=sech(pi*x), hence |g''| <= pi^2.
        # Integration by parts and the trapezoid
        # remainder give the following bound.
        trapezoid_error=(
            abs(br-bl)*piU*piU*h*h/12
        )

        error=interpolation_error+trapezoid_error

        average=(bl+br)/2

        cellL=max(Q(0),average*deltaL-error)
        cellU=average*deltaU+error

        assert cellL<=cellU

        lower+=floorq(SCALE*cellL)
        upper+=ceilq(SCALE*cellU)

    # Authenticated large-x tail inequality.
    tail=(
        (1+1/(4*LIMIT*LIMIT))
        *Q(2)**(1-k)
        *LIMIT**(3-4*k)
        *gs[-1][1]
    )

    upper+=ceilq(SCALE*tail)

    L=Q(lower,SCALE)
    U=Q(upper,SCALE)

    assert 0<L<=U

    return L,U

print("SECOND_ORDER_INTEGRATION_FORMULA := CONSTRUCTED")
print("EXACT_GRID_INTERVALS :=",len(xs)-1)

def stieltjes(z):
    L,U=integral_bounds(z,1)
    return -p/z+total*L,-p/z+total*U

print("\n=== SECOND-ORDER ISOLATED ATOM BRACKET ===")

old=previous["enclosures"]["isolated_atom"]

lo=Q(old["lower"])
hi=Q(old["upper"])

assert stieltjes(lo)[1]<0
assert stieltjes(hi)[0]>0

# The numerical result proposes endpoints only.
# Acceptance requires exact rational sign certificates.
center=Q(8701311051425,10**13)

for power in range(3,9):
    radius=Q(1,10**power)

    l=max(lo,center-radius)
    u=min(hi,center+radius)

    if not lo<=l<u<=hi:
        break

    SL=stieltjes(l)
    SU=stieltjes(u)

    if SL[1]<0 and SU[0]>0:
        lo,hi=l,u
        print("CERTIFIED_ATOM_RADIUS :=",float(radius),flush=True)
    else:
        print("FURTHER_ATOM_REFINEMENT := UNRESOLVED")
        break

assert stieltjes(lo)[1]<0
assert stieltjes(hi)[0]>0
assert 0<lo<hi<edge

print("ATOM_LOWER :=",float(lo))
print("ATOM_UPPER :=",float(hi))
print("ATOM_WIDTH :=",float(hi-lo))
print("SECOND_ORDER_ATOM_CERTIFICATE := PASS")

print("\n=== EXACT INVERSE MOMENT RECURRENCE ===")

aL=[]
aU=[]
bL=[]
bU=[]

for n in range(6):
    L,U=integral_bounds(Q(0),n+1)

    aL.append(total*L/p)
    aU.append(total*U/p)

    bL.append(
        aL[n]+sum(
            aL[i]*bL[n-1-i]
            for i in range(n)
        )
    )

    bU.append(
        aU[n]+sum(
            aU[i]*bU[n-1-i]
            for i in range(n)
        )
    )

moments=[]

for n in range(6):
    k=n+1

    L=lo**k*bL[n]
    U=min(total,hi**k*bU[n])

    assert 0<L<=U<=total

    old=previous["enclosures"]["inverse_moment_"+str(k)]

    L=max(L,Q(old["lower"]))
    U=min(U,Q(old["upper"]))

    assert L<=U

    moments.append({
        "order":k,
        "lower":str(L),
        "upper":str(U)
    })

    print("MOMENT_ORDER :=",k)
    print("LOWER :=",float(L))
    print("UPPER :=",float(U))
    print("WIDTH :=",float(U-L),flush=True)

print("\n=== EXACT ATOM KINETIC WEIGHT ===")

I2L,_=integral_bounds(lo,2)
_,I2U=integral_bounds(hi,2)

weightL=p/(p+total*hi**2*I2U)
weightU=min(total,p/(p+total*lo**2*I2L))

old=previous["enclosures"]["atom_weight"]

weightL=max(weightL,Q(old["lower"]))
weightU=min(weightU,Q(old["upper"]))

assert 0<weightL<=weightU<total

print("ATOM_WEIGHT_LOWER :=",float(weightL))
print("ATOM_WEIGHT_UPPER :=",float(weightU))
print("ATOM_WEIGHT_WIDTH :=",float(weightU-weightL))

critical=Q(437283,117200)

bandL=critical*edge/hi
bandU=critical*edge/lo

def P(y):
    x=1-y
    return 3*x-6*x*x+Q(631,200)*x**3

assert bandL>3*Q(2,3)/P(Q(2,3))

report={
    "atom_lower":str(lo),
    "atom_upper":str(hi),
    "atom_weight_lower":str(weightL),
    "atom_weight_upper":str(weightU),
    "band_weight_lower":str(total-weightU),
    "band_weight_upper":str(total-weightL),
    "normalized_band_lower":str(bandL),
    "normalized_band_upper":str(bandU),
    "inverse_moments":moments,
    "classification":"SECOND_ORDER_EXACT_RATIONAL_ENCLOSURES"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("SECOND_ORDER_INVERSE_MOMENTS := 6/6 PASS")
print("SECOND_ORDER_ATOM_WEIGHT := PASS")

signal.alarm(0)
