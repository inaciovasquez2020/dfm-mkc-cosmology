import sympy as s
import json
import signal
from pathlib import Path

def timeout(*args):
    print("RESOURCE_GUARD := INCOMPLETE",flush=True)
    raise SystemExit(124)

signal.signal(signal.SIGALRM,timeout)
signal.alarm(300)

q=s.Rational
y,h,m,H,n0=s.symbols("y h m H n0",real=True)
x=1-y

P=3*x-6*x*x+q(631,200)*x**3
Q=3*x*x-2*x**3
J=y*y+q(31,200)*x*x
JP=1-4*x+q(631,200)*x*x
D=s.factor(P-y*s.diff(P,y))

u=s.cancel(3*y/P)
yd=s.cancel(-6*h*y*y/(u*D))
n=s.cancel(y+yd)

e=y**3/(2*n)
f=n*y/2
Hl=n/y
a=2*e/3
w=u*y*y*J/(2*(n+y))

A0=6*e*Hl**2+u*n*y*JP
A2=4*f/3
j=s.cancel(A2/(4*e*Hl))

# Isotropic trace perturbation:
# longitudinal = transverse = T/3.
# The coefficient of T^2 follows from
# y -> y*exp(T/3).

def trace_hessian(F):
    return (
        y*s.diff(F,y)
        +y*y*s.diff(F,y,2)
    )/18

potential=s.cancel(
    u*((1-n)*trace_hessian(P)
       +trace_hessian(Q))
)

# Differentiate at fixed physical mass m,
# before substituting the background mass relation.

tau0=y*y*(-H+m*JP/(3*H))

dtau0=s.cancel(
    (
        3*tau0
        +s.diff(tau0,y)*yd
        +s.diff(tau0,H)*h
    ).subs({H:1,m:u})
)

R0=s.cancel(
    potential-3*e*Hl**2-dtau0/2
)

R2=s.cancel((y*y*h-y*yd)/9)

R=s.cancel(u*u*J*D/36)

d4=s.cancel(
    w*A2*A2/(24*e*Hl**2)+a*R2
)

d2=s.cancel(
    w*A0*A2/(12*e*Hl**2)
    +a*R0+w*R2
)

d0=s.cancel(
    w*A0*A0/(24*e*Hl**2)+w*R0
)

results={}

def check(name,actual,expected):
    residual=s.factor(s.cancel(actual-expected))
    passed=residual==0

    results[name]={
        "status":"PASS" if passed else "FAIL",
        "residual":str(residual)
    }

    print(
        name,":=",
        "PASS" if passed else "FAIL",
        flush=True
    )

    if not passed:
        print("EXACT_RESIDUAL :=",residual,flush=True)

    return passed

check("LEADING_COEFFICIENT",d4,a*w/9)
check("CONSTANT_COEFFICIENT",d0,w*R)
check("QUADRATIC_COEFFICIENT",d2,a*R)

t=s.cancel(w*(1-9*j*j))

check("ROOT_T_SIMPLIFICATION",t,9*R2)

assert s.limit(t,y,1,dir="-")==h
print("ROOT_T_ENDPOINT := PASS")

for name,expr in {
    "R0":R0,
    "d0":d0,
    "d2":d2,
    "d4":d4,
    "d0_over_d4":d0/d4,
    "d2_over_d4":d2/d4
}.items():
    Path(name+".txt").write_text(
        str(s.factor(s.cancel(expr)))+"\n"
    )

passed=all(
    v["status"]=="PASS"
    for v in results.values()
)

result={
    "checks":results,
    "full_determinant_correspondence":
        "PASS" if passed else "OPEN",
    "root_t_endpoint":"PASS",
    "global_domination":"OPEN",
    "physical_action_completeness":"OPEN",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

signal.alarm(0)

print(
    "FULL_DETERMINANT_CORRESPONDENCE :=",
    "PASS" if passed else "OPEN"
)
