"""Exact background, constraints and homogeneous diagonal modes of the 5D power-law EMD solution.

Public source baseline: 29435fc99a311afd3237c0d25d32496aadcf1c90.
Reproduce with python3 -B research/5d/emd_power_law_principal_audit.py.
The SymPy calculations are symbolic. No sampling or floating point is used
in the proof predicates. See the companion derivation for the ADM gauge.
"""
import itertools as it
import json
import platform
import resource
import sys
import time

import sympy as s


def metric_tensors(g, coords):
    ids = range(5)
    gi = g.inv()
    gamma = {(a,b,c):s.simplify(sum(gi[a,j]*(s.diff(g[j,c],coords[b])+
                  s.diff(g[j,b],coords[c])-s.diff(g[b,c],coords[j])) for j in ids)/2)
             for a,b,c in it.product(ids, repeat=3)}
    def curvature(a,b,c,d):
        return s.simplify(s.diff(gamma[a,d,b],coords[c])-s.diff(gamma[a,c,b],coords[d])
               +sum(gamma[a,c,j]*gamma[j,d,b]-gamma[a,d,j]*gamma[j,c,b] for j in ids))
    r = {(a,b,c,d):curvature(a,b,c,d) for a,b,c,d in it.product(ids,repeat=4)}
    ric = s.Matrix(5,5,lambda b,d:sum(r[a,b,a,d] for a in ids))
    scal = s.simplify(s.trace(gi*ric))
    return gamma, r, ric, scal

def exact_emd_background():
    t,b0 = s.symbols("t b0", positive=True)
    x = (t,*s.symbols("x1 x2 x3 y"))
    g = s.diag(-1,t**3,t**3,t**3,b0*b0*t**s.Rational(3,2))
    _, _, ric, scal = metric_tensors(g, x)
    c = 3/(2*s.sqrt(2))
    f, E, V = t**-7, s.sqrt(51)*t**s.Rational(5,2)/4, 255/(32*t*t)
    K, E2 = c*c/(2*t*t), f*E*E/2
    rho, px, py = K+E2+V, K+E2-V, K-E2-V
    assert all(s.simplify(v)==0 for v in g.inv()*ric-scal*s.eye(5)/2-s.diag(-rho,px,px,px,py))
    assert s.simplify(t**s.Rational(9,2)*f*E-s.sqrt(51)/4)==0
    assert s.simplify(-c/t**2+21*c/(4*t*t)-2*V/c+7*E2/c)==0
    assert s.simplify(t*t*(rho+px)-s.Rational(69,16))==0
    assert s.simplify(t*t*(rho+py)-s.Rational(9,8))==0
    return {"Riemann_components":625}


def exact_emd_block():
    C,P,f,V,hle,El,AL,ST,SL,U = s.symbols("C P f V hle El alpha ST SL U")
    A,B,J,vd,u = s.symbols("A B J vd u", real=True)
    baseline = A*(vd-u)**2/2+B*u*u/2+J*u
    assert s.factor(baseline.subs(u,(A*vd-J)/(A+B))-
                    (A*B*vd**2/2+A*J*vd-J**2/2)/(A+B))==0
    gvel, pvel, avel, hs, Ts = s.symbols("dg dphi dv Hsum Hll")
    # Independent expansion in the (l,e,t1,t2) frame, keeping all
    # velocity and nondynamical terms at zero configuration amplitude.
    H = s.Matrix([[Ts,hle,0,0],[hle,0,0,0],[0,0,(hs-Ts)/2,0],[0,0,0,(hs-Ts)/2]])
    X = s.Matrix([[-2*P*SL,-P*ST,0,0],[-P*ST,gvel,0,0],
                  [0,0,-gvel/2,0],[0,0,0,-gvel/2]])
    assert s.trace(H)==hs
    electric_zero = s.Symbol("electric_e")
    phidot = s.Symbol("phidot")
    result = (s.trace(X*X)-s.trace(X)**2)/8
    result -= AL*(s.trace(H*X)-s.trace(H)*s.trace(X))/2
    result += (pvel**2+f*(P**2*U**2+avel**2))/2
    result -= AL*(phidot*pvel+f*(-El*P*U+electric_zero*avel))
    result -= V*AL**2
    result = result.subs(hs,Ts+C).expand()
    av = (AL,SL,ST,U)
    velocity = (gvel,pvel,avel)
    M = s.hessian(result,av)
    assert M == s.Matrix([[-2*V,-P*C,P*hle,f*P*El],[-P*C,0,0,0],
                         [P*hle,0,P**2/2,0],[f*P*El,0,0,f*P**2]])
    assert s.factor(M.det()) == -f*C*C*P**6/2
    assert M.inv()[0,0]==0
    Jq = s.Matrix(4,3,lambda i,j:s.diff(result,av[i],velocity[j]))
    residual = s.hessian(result,velocity)-Jq.T*M.inv()*Jq-s.diag(s.Rational(3,8),1,f)
    assert all(s.simplify(x)==0 for x in residual)
    p1,p2,p3 = s.symbols("Hle1:4")
    Ma = s.zeros(6)
    Ma[0,0],Ma[0,1],Ma[1,0],Ma[0,5],Ma[5,0],Ma[5,5] = -2*V,-P*C,-P*C,f*P*El,f*P*El,f*P**2
    for i, hcomp in enumerate((p1,p2,p3),start=2):
        Ma[0,i], Ma[i,0], Ma[i,i] = P*hcomp,P*hcomp,P**2/2
    assert s.factor(Ma.det()) == -f*C*C*P**10/8
    assert Ma.inv()[0,0] == 0
    return {"scalar_constraint_variables": 4, "physical_scalar_velocity_entries": 3,
            "general_constraint_variables": 6, "full_constraint_determinant": "-f*C^2*P^10/8"}

def exact_homogeneous_emd():
    n=s.Symbol("lambda")
    r=s.Rational
    m=s.Matrix([[n*n+r(35,4)*n+r(51,8),r(3,2)*n,r(51,16)],
                [r(9,4)*n-r(51,4),n*n+5*n,r(51,2)],
                [3*n-r(119,2),n,n*n+r(17,4)*n+r(391,4)]])
    h=s.Matrix([[r(45,4)*n+r(153,16),r(9,2)*n,-r(9,8)*n+r(153,32)]])
    complete=m.col_join(h)
    physical_poly=n*(n+1)*(4*n+17)*(8*n*n+34*n+765)
    minors=[complete.extract(rows,[0,1,2]).det() for rows in it.combinations(range(4),3)]
    assert s.factor(minors[0]-physical_poly*(2*n+17)/64)==0
    assert s.expand(s.gcd_list(minors)-physical_poly/32)==0
    assert m.subs(n,-1)*s.Matrix([r(3,2),r(3,4),1])==s.zeros(3,1)
    assert complete.subs(n,0)*s.Matrix([0,1,0])==s.zeros(4,1)
    return str(s.factor(physical_poly))

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("INCOMPLETE: assertions disabled")
    if s.__version__ != "1.14.0":
        raise SystemExit("INCOMPLETE: expected SymPy 1.14.0")
    started=time.monotonic()
    resource.setrlimit(resource.RLIMIT_CPU,(90,90))
    print(json.dumps({
        "status":"PASS", "source":"29435fc99a311afd3237c0d25d32496aadcf1c90",
        "python":platform.python_version(), "sympy":s.__version__,
        "background":exact_emd_background(), "constraints":exact_emd_block(),
        "homogeneous_diagonal_characteristic_poly":exact_homogeneous_emd(),
        "seed":None, "tolerance":0, "cpu_limit_seconds":90,
        "wall_seconds":round(time.monotonic()-started,4),
        "peak_rss_raw_platform_units":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "platform":sys.platform
    },indent=2))
