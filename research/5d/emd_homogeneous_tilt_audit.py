"""Exact coordinate residuals for the 5D EMD tilted quotient.

Reproduce with python3 -B research/5d/emd_homogeneous_tilt_audit.py.
The separate radion calculation checks the derivative correction in the
existing two-power stationary branch ledger.
"""
import json
import platform
import resource
import sys
import time

import sympy as s

from emd_power_law_principal_audit import metric_tensors


def exact_helical_background():
    t,b0=s.symbols("t b0", positive=True)
    tilt=s.symbols("r", real=True)
    coords=(t,*s.symbols("x1 x2 x3 y"))
    a2,b2=t**3,b0*b0*t**s.Rational(3,2)
    aligned=s.diag(-1,a2,a2,a2,b2)
    J=s.eye(5)
    J[1,4]=-tilt
    g=J.T*aligned*J
    _,_,ric,scal=metric_tensors(g,coords)
    rho,px,py=(s.Rational(81,8)/t**2,-s.Rational(93,16)/t**2,-9/t**2)
    cov=J.T*aligned*s.diag(-rho,px,px,px,py)*J
    assert all(s.simplify(z)==0 for z in ric-scal*g/2-cov)
    sqrtg=s.simplify(s.sqrt(-g.det()))
    assert s.simplify(sqrtg-b0*t**s.Rational(21,4))==0
    Fty=s.sqrt(51)*b0*t**s.Rational(13,4)/4
    E_cov=s.Matrix([0,0,0,0,Fty])
    E=g.inv()*E_cov
    Q=s.simplify(sqrtg*t**-7*E[4])
    assert Q==s.sqrt(51)/4 and s.simplify(sqrtg*t**-7*E[1]-tilt*Q)==0
    assert s.simplify(s.diff(Q,t))==0
    assert s.simplify(g[4,4]-(b2+tilt**2*a2))==0
    assert s.simplify(Fty**2-(E_cov.T*E)[0]*b2)==0
    c1,c2=s.symbols("c1 c2")
    ratio=t**s.Rational(3,4)/b0
    h=c1*t**-s.Rational(3,4)+c2*t**-s.Rational(7,2)-tilt*ratio
    dH=3/(4*t)
    total=21/(4*t)
    energy=51/(32*t**2)
    Ky_i=(s.diff(h,t)+dH*h)/(2*ratio)
    Ki_y=ratio*(s.diff(h,t)-dH*h)/2
    assert s.simplify(s.diff(Ky_i,t)+total*Ky_i+2*energy*tilt)==0
    assert s.simplify(s.diff(Ki_y,t)+total*Ki_y+2*energy*ratio*(h+ratio*tilt))==0
    return {"Riemann_components":625,"compact_norm_squared":"b^2+r^2*a^2",
            "flux_direction":"r*partial_x+partial_y","linear_tilt_power":"3/4"}

def exact_radion_derivatives():
    b,p,q=s.symbols("b p q", positive=True)
    lam,A,C,D=s.symbols("Lambda A C D", real=True)
    V=lam/b+A/b**3+C/b**p+D/b**q
    E=s.expand(V+b*s.diff(V,b))
    L=s.solve(s.diff(V,b),lam)[0]
    assert s.simplify(s.diff(L,b)-b*s.diff(E,b))==0
    assert s.simplify(s.diff(L,b)-b*b*s.diff(V,b,2).subs(lam,L))==0
    assert s.simplify(b*s.diff(E,b)+2*(p-3)*A/b**3+p*E-(q-p)*(q-1)*D/b**q)==0
    return "L_prime = b * E_prime = b^2 * V_double_prime_at_stationarity"


if __name__=="__main__":
    if not __debug__ or s.__version__!="1.14.0":
        raise SystemExit("INCOMPLETE: require assertions and SymPy 1.14.0")
    resource.setrlimit(resource.RLIMIT_CPU,(90,90))
    started=time.monotonic()
    print(json.dumps({"status":"PASS","source":"8c4dfcf7fcc169a3ff5b23772c380eb73b9e22a9",
                     "helical":exact_helical_background(),"radion":exact_radion_derivatives(),
                     "seed":None,"tolerance":0,"cpu_cap_seconds":90,
                     "wall_seconds":round(time.monotonic()-started,4),
                     "sympy":s.__version__,"python":platform.python_version(),"platform":sys.platform,
                     "peak_rss_raw_platform_units":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
