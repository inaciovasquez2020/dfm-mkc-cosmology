from fractions import Fraction as Q
from math import factorial
from pathlib import Path
import json
import os
import signal

signal.alarm(1800)

R = Path(os.environ["R"])

p = Q(1,5)
edge = Q(9,8)
critical_mass = Q(437283,117200)

GRID = 2048
LIMIT = Q(6)
SCALE = 10**18

def floorq(x):
    return x.numerator//x.denominator

def ceilq(x):
    return -floorq(-x)

def atan_bounds(x,n=20):
    a = sum(
        (-1)**k*x**(2*k+1)/Q(2*k+1)
        for k in range(n)
    )

    b = a+(-1)**n*x**(2*n+1)/Q(2*n+1)

    return min(a,b),max(a,b)

aL,aU = atan_bounds(Q(1,5))
bL,bU = atan_bounds(Q(1,239))

piL = Q(3141592653589,10**12)
piU = Q(3141592653590,10**12)

assert piL < 16*aL-4*bU
assert 16*aU-4*bL < piU

print("PI_ENCLOSURE := PASS")

def cosh_bounds(t,N=40):
    term = Q(1)
    lower = term

    for k in range(1,N+1):
        term *= t*t/Q((2*k-1)*(2*k))
        lower += term

    next_term = (
        term*t*t/Q((2*N+1)*(2*N+2))
    )

    ratio = t*t/Q((2*N+3)*(2*N+4))

    assert ratio<1

    return lower,lower+next_term/(1-ratio)

def sech_bounds(x):
    cL,_ = cosh_bounds(piL*x)
    _,cU = cosh_bounds(piU*x)

    lo = Q(floorq(SCALE/cU),SCALE)
    hi = Q(ceilq(SCALE/cL),SCALE)

    return lo,hi

def mass(x):
    return 2*x**4+5*x*x+edge

def numerator(x):
    return 2*x*(x*x+Q(1,4))

print("=== EXACT DENSITY GRID ===")

count = int(LIMIT*GRID)

xs = [Q(i,GRID) for i in range(count+1)]
gs = [sech_bounds(x) for x in xs]

assert gs[0] == (Q(1),Q(1))

print("GRID_INTERVALS :=",count)
print("DENSITY_ENCLOSURES := PASS")

def stieltjes_bounds(z):
    assert 0<z<edge

    lower = 0
    upper = 0

    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        gLl,gUl = gs[i]
        gLr,gUr = gs[i+1]

        deltaL = max(Q(0),gLl-gUr)
        deltaU = max(Q(0),gUl-gLr)

        bL = numerator(l)/(mass(r)-z)
        bU = numerator(r)/(mass(l)-z)

        lower += floorq(SCALE*bL*deltaL)
        upper += ceilq(SCALE*bU*deltaU)

    # For x>=LIMIT and z<edge:
    #
    # numerator(x)/(mass(x)-z)
    # <= (1+1/(4*LIMIT^2))/LIMIT.
    #
    # Integrating against -d(sech(pi*x)) yields
    # the following rigorous tail bound.

    tail = (
        (1+1/(4*LIMIT*LIMIT))
        /LIMIT
        *gs[-1][1]
    )

    upper += ceilq(SCALE*tail)

    integralL = Q(lower,SCALE)
    integralU = Q(upper,SCALE)

    return (
        -p/z+(1-p)*integralL,
        -p/z+(1-p)*integralU
    )

print("=== ISOLATED ATOM SIGN BRACKET ===")

lo = edge*p
mL,mU = stieltjes_bounds(lo)

assert mU<0

hi = None

for k in range(2,11):
    candidate = edge-Q(1,2**k)
    mL,mU = stieltjes_bounds(candidate)

    if mL>0:
        hi = candidate
        break

assert hi is not None, "UPPER_SIGN_BRACKET_UNRESOLVED"

print("INITIAL_LOWER_ENDPOINT :=",lo)
print("INITIAL_UPPER_ENDPOINT :=",hi)

refinements = 0

for _ in range(24):
    mid = (lo+hi)/2
    mL,mU = stieltjes_bounds(mid)

    if mU<0:
        lo = mid
    elif mL>0:
        hi = mid
    else:
        print("FURTHER_REFINEMENT := UNRESOLVED")
        break

    refinements += 1

assert stieltjes_bounds(lo)[1]<0
assert stieltjes_bounds(hi)[0]>0
assert 0<lo<hi<edge

print("CERTIFIED_ATOM_INTERVAL := PASS")
print("ATOM_LOWER_BOUND :=",lo)
print("ATOM_UPPER_BOUND :=",hi)
print("ATOM_INTERVAL_WIDTH :=",hi-lo)
print("COMPLETED_REFINEMENTS :=",refinements)

# Conditional on the original normalization
# identifying this atom with the critical leaf.

bandL = critical_mass*edge/hi
bandU = critical_mass*edge/lo

assert bandL>critical_mass

print("CRITICAL_NORMALIZED_MASS :=",critical_mass)
print("CONDITIONAL_BAND_EDGE_LOWER :=",bandL)
print("CONDITIONAL_BAND_EDGE_UPPER :=",bandU)
print("CONDITIONAL_POSITIVE_MASS_GAP :=",bandL-critical_mass)

result = {
    "atom_lower":str(lo),
    "atom_upper":str(hi),
    "spectral_edge":str(edge),
    "interval_width":str(hi-lo),
    "normalized_band_edge_lower":str(bandL),
    "normalized_band_edge_upper":str(bandU),
    "normalization":"PENDING_SOURCE_AUDIT",
    "isolated_atom_enclosure":"PASS",
    "continuum_spatial_stability":"OPEN"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("EXACT_ISOLATED_ATOM_ENCLOSURE := PASS")
print("CONTINUUM_SPATIAL_STABILITY := OPEN")

signal.alarm(0)
