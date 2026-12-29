import json
import sympy as s
from pathlib import Path

e,H,w,k,A,R,lam = s.symbols(
    "e H w k A R lam", real=True
)

a = 2*e/3
T = A**2/(24*e*H**2)+R

D = s.Matrix([
    [T,-k*A/(6*H)],
    [-k*A/(6*H),a*k**2+w]
])

B = s.Matrix([
    [0,-w],
    [-lam/2,0]
])

delta = s.factor(D.det())

expected = (
    w*A**2/(24*e*H**2)
    +(a*k**2+w)*R
)

assert s.cancel(delta-expected)==0
print("EXACT_DETERMINANT_CANCELLATION := PASS")

G = s.diag(w,0)-B*D.inv()*B.T

target = s.Matrix([
    [
        w-w**2*T/delta,
        -w*lam*k*A/(12*H*delta)
    ],
    [
        -w*lam*k*A/(12*H*delta),
        -lam**2*(a*k**2+w)/(4*delta)
    ]
])

assert all(s.cancel(x)==0 for x in G-target)
print("EXACT_GLOBAL_ROOT_BLOCK := PASS")

A0,A2,R0,R2 = s.symbols("A0 A2 R0 R2")

sub = {
    A:A0+A2*k**2,
    R:R0+R2*k**2
}

poly = s.Poly(s.cancel(delta.subs(sub)),k)

assert poly.degree()==4

leading = s.cancel(poly.coeff_monomial(k**4))

assert s.cancel(
    leading-(w*A2**2/(24*e*H**2)+a*R2)
)==0

print("DETERMINANT_DEGREE_BOUND := PASS")
print("LEADING_COEFFICIENT :=",leading)

for i in range(2):
    for j in range(i,2):
        expr=s.cancel(G[i,j].subs(sub))
        print(f"ROOT_{i}{j} :=",expr)

result = {
    "determinant_cancellation":"PASS",
    "root_block_identity":"PASS",
    "momentum_degree_bound":"PASS",
    "leading_coefficient":str(leading),
    "actual_background_non_degeneracy":"OPEN",
    "global_domination":"OPEN",
    "physical_principal_limit":"OPEN",
    "independent_physical_confirmation":"OPEN",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)
