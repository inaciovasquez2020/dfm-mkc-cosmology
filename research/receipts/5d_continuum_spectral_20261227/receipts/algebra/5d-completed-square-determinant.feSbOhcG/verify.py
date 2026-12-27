import sympy as s
import json
from pathlib import Path

a,w,R,k,l,b = s.symbols(
    "a w R k l b", real=True
)

D=s.Matrix([
    [a*l*l+w*b*b+R, -a*k*l+w*b],
    [-a*k*l+w*b, a*k*k+w]
])

delta=s.factor(D.det())

target=(a*k*k+w)*R+a*w*(l+k*b)**2

assert s.expand(delta-target)==0
print("COMPLETED_SQUARE_DETERMINANT := PASS")

delta=s.expand(
    delta.subs(l,-k*k/3-k*b)
)

expected=a*w*k**4/9+a*R*k*k+w*R

assert s.expand(delta-expected)==0
print("EXACT_MOMENTUM_CANCELLATION := PASS")

poly=s.Poly(delta,k)

assert poly.degree()==4
assert poly.coeff_monomial(k**4)==a*w/9
assert poly.coeff_monomial(k**2)==a*R
assert poly.coeff_monomial(1)==w*R

print("D4 :=",a*w/9)
print("D2 :=",a*R)
print("D0 :=",w*R)

print("POSITIVE_COEFFICIENT_REDUCTION := PASS")

result={
    "completed_square_determinant":"PASS",
    "momentum_cancellation":"PASS",
    "positive_coefficient_reduction":"PASS",
    "physical_block_correspondence":"OPEN",
    "uniform_denominator_bound":
        "CONDITIONAL_ON_PHYSICAL_BLOCK_CORRESPONDENCE",
    "global_domination":"OPEN",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)
