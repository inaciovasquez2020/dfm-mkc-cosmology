from fractions import Fraction as Q
from pathlib import Path
import json
import os
import signal

signal.alarm(1800)

R = Path(os.environ["R"])
S = Path(os.environ["S"])

previous = json.loads(
    (S/"VERIFICATION.json").read_text()
)

lo = Q(previous["atom_lower"])
hi = Q(previous["atom_upper"])
edge = Q(previous["spectral_edge"])

p = Q(1,5)
total = 1-p
critical = Q(437283,117200)

assert 0<lo<hi<edge

print("=== VERIFIED DENSITY ENGINE RECOVERY ===")

source = (S/"verify.py").read_text()

marker = 'print("=== ISOLATED ATOM SIGN BRACKET ===")'
assert source.count(marker)==1

ns = {"__name__":"verified_density_engine"}

exec(
    compile(
        source.split(marker,1)[0],
        str(S/"verify.py"),
        "exec"
    ),
    ns
)

xs = ns["xs"]
gs = ns["gs"]
mass = ns["mass"]
numerator = ns["numerator"]
floorq = ns["floorq"]
ceilq = ns["ceilq"]

LIMIT = ns["LIMIT"]
SCALE = ns["SCALE"]

print("DENSITY_ENGINE_RECOVERY := PASS")

print("=== EXACT NORMALIZED BAND SEPARATION ===")

def P(y):
    x = 1-y
    return 3*x-6*x*x+Q(631,200)*x**3

def dP(y):
    x = 1-y
    return -(3-12*x+Q(1893,200)*x*x)

yc = Q(231,631)

assert 3*yc/P(yc)==critical
assert P(yc)-yc*dP(yc)>0

# P''(y)=693/100-1893*y/100,
# nonpositive for y>=yc.
assert Q(693,100)-Q(1893,100)*yc==0

bandL = critical*edge/hi
bandU = critical*edge/lo

assert bandL>critical
assert 3*Q(2,3)/P(Q(2,3))<bandL

print("CRITICAL_MASS_NORMALIZATION := PASS")
print("NORMALIZED_CONTINUOUS_BAND_LOWER :=",bandL)
print("NORMALIZED_CONTINUOUS_BAND_UPPER :=",bandU)
print("CONTINUOUS_SCALE_RATIO_LOWER := 2/3")

print("=== EXACT COMPLEMENTARY INVERSE INTEGRALS ===")

def integral_bounds(z,power):
    assert 0<=z<edge
    assert power>=1

    lower = 0
    upper = 0

    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        gLl,gUl = gs[i]
        gLr,gUr = gs[i+1]

        deltaL = max(Q(0),gLl-gUr)
        deltaU = max(Q(0),gUl-gLr)

        bL = numerator(l)/(mass(r)-z)**power
        bU = numerator(r)/(mass(l)-z)**power

        lower += floorq(SCALE*bL*deltaL)
        upper += ceilq(SCALE*bU*deltaU)

    tail = (
        (1+1/(4*LIMIT*LIMIT))
        *Q(2)**(1-power)
        *LIMIT**(3-4*power)
        *gs[-1][1]
    )

    upper += ceilq(SCALE*tail)

    L = Q(lower,SCALE)
    U = Q(upper,SCALE)

    assert 0<L<=U

    return L,U

ORDER = 6

aL = []
aU = []

for k in range(ORDER):
    L,U = integral_bounds(Q(0),k+1)

    aL.append(total*L/p)
    aU.append(total*U/p)

    print("COMPLEMENTARY_INVERSE_ORDER :=",k+1)
    print("EXACT_INTEGRAL_ENCLOSURE := PASS")

print("=== CONTINUUM STAR MOMENT RECURRENCE ===")

bL = []
bU = []

for n in range(ORDER):
    lower = aL[n]+sum(
        aL[i]*bL[n-1-i]
        for i in range(n)
    )

    upper = aU[n]+sum(
        aU[i]*bU[n-1-i]
        for i in range(n)
    )

    assert 0<lower<=upper

    bL.append(lower)
    bU.append(upper)

moments = []

for n in range(ORDER):
    order = n+1

    # t=z_star/lambda is in (0,1].
    lower = lo**order*bL[n]
    upper = min(total,hi**order*bU[n])

    assert 0<lower<=upper<=total

    moments.append({
        "order":order,
        "lower":str(lower),
        "upper":str(upper)
    })

    print("NORMALIZED_INVERSE_MOMENT_ORDER :=",order)
    print("LOWER_BOUND :=",float(lower))
    print("UPPER_BOUND :=",float(upper))
    print("EXACT_RATIONAL_ENCLOSURE := PASS")

print("=== ISOLATED ATOM KINETIC WEIGHT ===")

I2L,_ = integral_bounds(lo,2)
_,I2U = integral_bounds(hi,2)

# K_star = p / (p+(1-p)*z_star^2*I2(z_star)).

weightL = p/(p+total*hi**2*I2U)
weightU = min(
    total,
    p/(p+total*lo**2*I2L)
)

assert 0<weightL<=weightU<=total

bandWeightL = total-weightU
bandWeightU = total-weightL

print("ISOLATED_KINETIC_WEIGHT_LOWER :=",weightL)
print("ISOLATED_KINETIC_WEIGHT_UPPER :=",weightU)
print("CONTINUOUS_KINETIC_WEIGHT_LOWER :=",bandWeightL)
print("CONTINUOUS_KINETIC_WEIGHT_UPPER :=",bandWeightU)

if bandWeightL>0:
    print("STRICTLY_POSITIVE_CONTINUOUS_WEIGHT := PASS")
else:
    print("STRICTLY_POSITIVE_CONTINUOUS_WEIGHT := UNRESOLVED")

result = {
    "inverse_moments":moments,
    "atom_weight_lower":str(weightL),
    "atom_weight_upper":str(weightU),
    "band_weight_lower":str(bandWeightL),
    "band_weight_upper":str(bandWeightU),
    "normalized_band_lower":str(bandL),
    "normalized_band_upper":str(bandU),
    "continuum_spatial_stability":"OPEN"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("EXACT_CONTINUUM_INVERSE_MOMENTS := 6/6")
print("ISOLATED_WEIGHT_ENCLOSURE := PASS")
print("CONTINUUM_SPATIAL_STABILITY := OPEN")

signal.alarm(0)
