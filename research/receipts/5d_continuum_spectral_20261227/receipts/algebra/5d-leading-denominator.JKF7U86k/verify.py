import sympy as s
import json
from pathlib import Path

q=s.Rational
y,h=s.symbols("y h",real=True)

P=3*(1-y)-6*(1-y)**2+q(631,200)*(1-y)**3
J=y*y+q(31,200)*(1-y)**2
D=s.factor(P-y*s.diff(P,y))

assert s.expand(D-3*J+2*P)==0
print("BACKGROUND_POLYNOMIAL_IDENTITY := PASS")

u=s.cancel(3*y/P)
yd=s.cancel(-6*h*y*y/(u*D))
n=s.cancel(y+yd)

e=y**3/(2*n)
f=n*y/2
H=n/y
a=2*e/3
w=u*y*y*J/(2*(n+y))

A2=4*f/3
j=s.cancel(A2/(4*e*H))

assert s.cancel(j-n/(3*y))==0

dtauk=q(2,9)*(y*y+2*y*yd-y*y*h)
R2=s.cancel(2*f/9-dtauk/2)

assert s.cancel(R2-(y*y*h-y*yd)/9)==0
print("ACTUAL_R2_REDUCTION := PASS")

assert s.cancel(w*j*j+R2-w/9)==0
print("EXACT_TRACE_DENOMINATOR := W/9")

d4=w*A2*A2/(24*e*H*H)+a*R2

assert s.cancel(d4-a*w/9)==0
print("PHYSICAL_LEADING_COEFFICIENT := PASS")

Path("VERIFICATION.json").write_text(
    json.dumps({
        "background_polynomial_identity":"PASS",
        "actual_R2_reduction":"PASS",
        "trace_denominator_identity":"PASS",
        "physical_leading_coefficient":"PASS",
        "lower_order_coefficient_correspondence":"OPEN",
        "global_domination":"OPEN",
        "repository_modification":"NONE"
    },indent=2)+"\n"
)
