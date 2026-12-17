"""Deterministic synthetic controls, not a DES physical pipeline test."""
import numpy as np
from active_block import active_newton, derivatives, TARGET

class Guard(Exception):
    pass


def run(label, grad, diag, pairs=()):
    u0=np.full(40,.5)
    A=np.diag(np.asarray(diag,float))
    for i,j,c in pairs:
        A[i,j]=A[j,i]=c*np.sqrt(A[i,i]*A[j,j])
    assert np.linalg.eigvalsh(A).min()>0
    grad=np.asarray(grad,float)
    count=0
    def f(u):
        nonlocal count
        count+=1
        if count>2900: raise Guard()
        v=u-u0
        return float(-14927+grad@v+.5*v@A@v)
    u,ok,reason=active_newton(f,u0)
    exact=float(np.max(np.abs(grad+A@(u-u0))))
    _,g,_=derivatives(f,u,2.5e-5)
    assert ok and exact<=.5 and np.max(np.abs(g))<=.5,(reason,exact)
    assert f(u)<f(u0)
    print(label,"PASS",count,exact)


g=np.full(40,.03); d=np.full(40,250.)
g[:3]=[-1.3550557196,.745448706,.419055759];d[:3]=[25514.485606,12279.019575,22763.060406]
run("LCDM",g,d,[(0,1,.2)])
g=np.full(40,.03);d=np.full(40,250.)
g[:5]=[1.629009384,-1.572337078,1.557065534,-.555773768,.536023799];d[:5]=[64608.710818,63658.826548,62721.268478,20851.902082,22782.264568]
run("SCALAR",g,d,[(0,1,.3),(1,2,.3),(0,2,-.2)])
# Guard must propagate without false success.
count=0
def guard(u):
    global count
    count+=1
    if count>25: raise Guard()
    return float(np.sum(u*u))
try:
    active_newton(guard,np.full(40,.5))
except Guard:
    print("RESOURCE_GUARD PASS",count)
else:
    raise AssertionError("guard swallowed")
# Linear objective cannot become stationary within bounded interior steps.
u,ok,reason=active_newton(lambda x: float(2*x[0]),np.full(40,.5))
assert not ok and reason=="active-block sweep limit"
print("NONSTATIONARY_REJECTION PASS")
# Unsupported boundary must not pass.
try:
    active_newton(lambda x: float(x@x),np.zeros(40))
except ValueError:
    print("BOUNDARY_REJECTION PASS")
else:
    raise AssertionError("boundary silently passed")
