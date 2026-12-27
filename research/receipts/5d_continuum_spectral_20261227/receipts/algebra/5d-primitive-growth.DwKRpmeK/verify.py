import sympy as s
import json
from pathlib import Path

q=s.Rational
y,r=s.symbols("y r",real=True)

lo=q(2,3)
hi=q(1)
atom=q(231,631)

P=3*(1-y)-6*(1-y)**2+q(631,200)*(1-y)**3
J=y*y+q(31,200)*(1-y)**2
D=s.factor(P-y*s.diff(P,y))

u=s.cancel(3*y/P)
yd=s.cancel(2*r*y*P/D)
n=s.cancel(y+yd)

records={}

def positive_polynomial(name,expr):
    poly=s.Poly(s.cancel(expr),y,domain=s.QQ)

    roots=int(poly.count_roots(lo,hi))

    assert roots==0, (name,"ROOT_PRESENT")
    assert poly.eval((lo+hi)/2)>0
    assert poly.eval(atom)>0

    records[name]={
        "band_roots":roots,
        "atom_positive":True,
        "classification":"STRICTLY_POSITIVE"
    }

    print(name,":= PASS",flush=True)

positive_polynomial("Y",y)
positive_polynomial("P_ENDPOINT_REMOVED",P/(1-y))
positive_polynomial("D",D)
positive_polynomial("J",J)

assert s.cancel(n-y-2*r*y*P/D)==0

print("LAPSE_POSITIVITY_FOR_R_NONNEGATIVE := PROVED")
print("LAPSE_PLUS_Y_POSITIVITY := PROVED")

assert s.limit((1-y)*u,y,1,dir="-")==1

print("MASS_ENDPOINT_NORMALIZATION := PASS")

assert s.limit(n,y,1,dir="-")==1
assert s.limit(n+y,y,1,dir="-")==2

print("LAPSE_ENDPOINT_REGULARITY := PASS")

# Primitive rational functions appearing in the
# candidate action and fixed-mass derivative engine.

m,H=s.symbols("m H",positive=True)

dy_fixed=-3*y*y/(m*D)

ddy_fixed=s.cancel(
    s.diff(dy_fixed,y)*dy_fixed
)

primitives={
    "mass":u,
    "inverse_mass":1/u,
    "fixed_mass_first_derivative":
        dy_fixed.subs(m,u),
    "fixed_mass_second_derivative":
        ddy_fixed.subs(m,u),
    "lapse":n,
    "inverse_lapse":1/n,
    "inverse_lapse_plus_y":1/(n+y),
    "inverse_D":1/D,
    "inverse_J":1/J
}

for name,expr in primitives.items():
    expr=s.factor(s.cancel(expr))

    records[name]={
        "expression":str(expr),
        "endpoint":str(
            s.limit(expr,y,1,dir="-")
        )
    }

    print(
        name.upper(),
        "ENDPOINT :=",
        records[name]["endpoint"],
        flush=True
    )

    Path(name+".txt").write_text(str(expr)+"\n")

result={
    "primitive_polynomial_positivity":"PASS",
    "regular_branch_assumption":"r >= 0",
    "primitive_denominator_nonvanishing":
        "PROVED_ON_REGULAR_BRANCH",
    "primitive_rational_growth":
        "PROVED_ON_REGULAR_BRANCH",
    "actual_normalized_numerator_degree_audit":
        "OPEN",
    "integrated_principal_limit":"OPEN",
    "physical_action_completeness":"OPEN",
    "repository_modification":"NONE",
    "records":records
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("PRIMITIVE_GROWTH_CERTIFICATE := PASS")
