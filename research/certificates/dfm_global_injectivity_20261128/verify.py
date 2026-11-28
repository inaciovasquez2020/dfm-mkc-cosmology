#!/usr/bin/env python3
"""Exact rational covering certificate for the restricted DFM-MKC theorem.
No third-party packages. A failure or resource guard is not PASS.
Analytic hypotheses and derivation are given in the accompanying chat.
"""
from fractions import Fraction as F
from time import monotonic

N = 100
TERMS = 10
start = monotonic()

def require(ok, msg):
    if not ok:
        raise SystemExit("FAIL: " + msg)

def log_inv_upper(z):
    require(0 < z <= 1, "log domain")
    def series(t):
        x = (1-t)/(1+t)
        return 2*(sum((x**(2*j+1)/F(2*j+1) for j in range(TERMS)), F(0))
                  + x**(2*TERMS+1)/(F(2*TERMS+1)*(1-x*x)))
    m = 0
    while z < F(1,2):
        z *= 2
        m += 1
        require(m <= 8, "dyadic reduction guard")
    return m*series(F(1,2))+series(z)

def E(z):
    return F(3,5)/z**2+F(2,5)*z**3

def hg(z):
    if z == 0:
        return F(10,21)
    return 4*(F(1,14)/z**2-F(1,10)+z**5/35)/E(z)

def hf_upper(l,u):
    if l == 0:
        return 4*u
    return 4*(F(3,5)*log_inv_upper(l)+l/2-F(13,25)+l**5/50)/E(u)

# Stage 1: establish uniform response bounds independently of the pressure margin.
bounds = []
for j in range(N):
    l,u = F(j,N),F(j+1,N)
    G,H = hg(l),hf_upper(l,u)
    require(0 <= G <= F(10,21), "gravitational response")
    require(0 <= H <= F(1,3), "free response")
    bounds.append((G,H))

# Stage 2: a complete rational cover of [0,1]^2.
worst = None
checks = 0
for j,(G,H) in enumerate(bounds):
    if monotonic()-start > 30:
        raise SystemExit("INCOMPLETE: time guard")
    for i in range(N):
        a,b = F(i,N),F(i+1,N)
        cross = F(1,4) if a <= F(1,2) <= b else max(a*(1-a),b*(1-b))
        p = F(3,2)*b*b*G
        R = 1-p
        q = b*(7+3*b)/14
        require(R > 0, "positive denominator")
        margin = 1-F(3,2)*cross*H/R*(4+5*p/R+2*p*p/R**2+2*q*q)
        require(margin >= F(3,20), "uniform margin at %d,%d"%(i,j))
        checks += 1
        if worst is None or margin < worst[0]:
            worst = margin,i,j

require(checks == N*N, "complete cover")
print("RESPONSE_INTERVALS :=", len(bounds))
print("EXACT_COVER_CELLS :=", checks)
print("MINIMUM_CERTIFIED_MARGIN_AT_LEAST := 3/20")
print("MINIMUM_CELL_LOWER_BOUND_APPROX :=", float(worst[0]))
print("MINIMUM_CELL_INDICES_C_Z :=", worst[1:])
print("MAX_FREE_RESPONSE_BOUND_APPROX :=", float(max(h for g,h in bounds)))
print("COMPUTATION := PASS_EXACT_RATIONAL")
print("LEAN := NOT_RUN")
