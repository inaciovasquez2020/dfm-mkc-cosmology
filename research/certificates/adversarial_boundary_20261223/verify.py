"""Exact polynomial stationarity counterexample; NOT a DES rerun."""
from fractions import Fraction as Q
def f(x): return (x*x-1)**2+(x**3-3*x)/2
def grad(x): return (x*x-1)*(4*x+Q(3,2))
def hess(x): return 12*x*x+3*x-4
left,right=Q(-1),Q(1)
assert grad(left)==grad(right)==0
assert hess(left)==5 and hess(right)==11
assert f(left)==1 and f(right)==-1
assert f(left)-f(right)==2
# Samples within each stationary point's neighborhood are strictly higher.
for point in (left,right):
    for i in range(1,17):
        dx=Q(i,64)
        assert f(point-dx)>f(point) and f(point+dx)>f(point)
print("minima",[(str(x),str(f(x)),str(grad(x)),str(hess(x))) for x in (left,right)])
print("COMPUTATION_PASS: polynomial witness; DES_REPLAY=NOT_RUN")
