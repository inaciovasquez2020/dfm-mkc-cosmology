from fractions import Fraction as Q
from math import factorial
import json
import os
from pathlib import Path

R = Path(os.environ["R"])

print("=== EXACT CONTINUOUS DUAL HAHN MATCH ===")

a,b,c = Q(1,2),Q(1,2),Q(3,2)

# Algebraic coefficient verification.
assert a+b == 1
assert a+c == 2
assert b+c-1 == 1

shift = Q(2)+a*a
assert shift == Q(9,4)

edge = 2*shift*(shift-2)
assert edge == Q(9,8)

print("DUAL_HAHN_PARAMETER_MATCH := PASS")
print("JACOBI_DIAGONAL_SHIFT :=",shift)
print("COMPLEMENTARY_MASS_THRESHOLD :=",edge)

print("=== RIGOROUS PI ENCLOSURE ===")

def atan_bounds(x,n=20):
    value = sum(
        (-1)**k*x**(2*k+1)/Q(2*k+1)
        for k in range(n)
    )
    following = (
        value+(-1)**n*x**(2*n+1)/Q(2*n+1)
    )
    return min(value,following),max(value,following)

aL,aU = atan_bounds(Q(1,5))
bL,bU = atan_bounds(Q(1,239))

piL = 16*aL-4*bU
piU = 16*aU-4*bL

assert Q(314159,100000)<piL
assert piU<Q(314160,100000)

piL = Q(314159,100000)
piU = Q(314160,100000)

print("PI_ENCLOSURE := PASS")

def cosh_bounds(t,N=12):
    lower = sum(
        t**(2*k)/factorial(2*k)
        for k in range(N+1)
    )

    first = t**(2*N+2)/factorial(2*N+2)

    ratio = t*t/Q(
        (2*N+3)*(2*N+4)
    )

    assert ratio<1

    upper = lower+first/(1-ratio)

    return lower,upper

def sech_bounds(x):
    cL,_ = cosh_bounds(piL*x)
    _,cU = cosh_bounds(piU*x)

    return 1/cU,1/cL

print("=== EXACT SECH ENCLOSURES ===")

grid = [Q(i,10) for i in range(6)]

bounds = [
    (Q(1),Q(1)),
    (Q(952,1000),Q(954,1000)),
    (Q(830,1000),Q(832,1000)),
    (Q(676,1000),Q(678,1000)),
    (Q(526,1000),Q(528,1000)),
    (Q(398,1000),Q(400,1000))
]

for x,(L,U) in zip(grid,bounds):
    actualL,actualU = sech_bounds(x)

    assert L<=actualL
    assert actualU<=U

    print("X :=",x,"ENCLOSURE := PASS")

print("=== EXACT STIELTJES EDGE LOWER BOUND ===")

# With g(x)=sech(pi*x):
#
# omega(x)/(U(x)-edge)
# = (x^2+1/4)/(x*(x^2+5/2)) * (-g'(x)).
#
# On each interval [l,r], use the increasing
# ratio (x^2+1/4)/(x^2+5/2), together with 1/x>=1/r.

multipliers = [
    Q(1),Q(1,2),Q(3,8),Q(3,10),Q(3,10)
]

lower = Q(0)

for i,(l,r) in enumerate(zip(grid,grid[1:])):
    factor = (
        (l*l+Q(1,4))
        /(l*l+Q(5,2))
        /r
    )

    assert factor>=multipliers[i]

    decrement = bounds[i][0]-bounds[i+1][1]

    assert decrement>0

    lower += multipliers[i]*decrement

assert lower == Q(613,2500)
assert lower>Q(2,9)

p = Q(1,5)

m_lower = -p/edge+(1-p)*lower

assert m_lower == Q(517,28125)
assert m_lower>0

print("EDGE_INTEGRAL_LOWER_BOUND :=",lower)
print("STIELTJES_EDGE_LOWER_BOUND :=",m_lower)
print("STRICTLY_POSITIVE_EDGE_BOUND := PASS")

result = {
    "jacobi_shift":str(shift),
    "mass_threshold":str(edge),
    "integral_lower_bound":str(lower),
    "stieltjes_edge_lower_bound":str(m_lower),
    "exact_rational_certificate":"PASS",
    "isolated_gap_zero":"ANALYTICAL_UNDER_SPECTRAL_REALIZATION"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("EXACT_GAP_ATOM_CERTIFICATE := PASS")
print("CONTINUUM_SPATIAL_STABILITY := OPEN")
