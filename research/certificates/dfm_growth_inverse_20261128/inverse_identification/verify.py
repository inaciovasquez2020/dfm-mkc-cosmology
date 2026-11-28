from math import sqrt, isfinite
from time import monotonic
import sys

start = monotonic()
G = 1.5
T = 2.0

backgrounds = [
    (0.84, 0.16, 0, 0),
    (0.25, 0.05, 0, 0.70),
    (0.25, 0.05, 0.60, 0.10),
    (0.05, 0.25, 0.10, 0.60),
    (0.10, 0.10, 0.79, 0.01)
]

fractions = (0, .125, .25, .5, .75, 1)

def require(ok, label):
    if not ok:
        sys.exit("FAIL: " + label)

def solve(bg, v, alpha, n):
    s, b, r, L = bg
    h = T/n
    y = (1., 0., 1., 1., v, v)
    out = [y]

    def rhs(y):
        a, I, x, z, p, w = y
        u = 1/a
        H = sqrt(L+(s+b)*u**3+r*u**4)
        grav = G*u*(s*x+b*z)
        return (
            a*H, u*u,
            p*u*u, w*u*u,
            grav-alpha*u*u*x,
            grav
        )

    def add(y, k, f):
        return tuple(x+f*d for x,d in zip(y,k))

    for i in range(n):
        k1 = rhs(y)
        k2 = rhs(add(y,k1,h/2))
        k3 = rhs(add(y,k2,h/2))
        k4 = rhs(add(y,k3,h))

        y = tuple(
            x+h*(d1+2*d2+2*d3+d4)/6
            for x,d1,d2,d3,d4
            in zip(y,k1,k2,k3,k4)
        )

        if not all(map(isfinite,y)):
            sys.exit("INCOMPLETE: nonfinite integration")

        if i%32 == 0 and monotonic()-start > 25:
            sys.exit("INCOMPLETE: time guard")

        if (i+1)%(n//16) == 0:
            out.append(y)

    return out

runs = checks = 0
maxerr = 0.
eps = 2e-8

for bg in backgrounds:
    s,b,r,L = bg

    require(
        abs(s+b+r+L-1)<1e-12,
        "background normalization"
    )

    for v in (0.,1.):
        alphas = [G*s*f for f in fractions]
        rows = []

        for alpha in alphas:
            coarse = solve(bg,v,alpha,256)
            fine = solve(bg,v,alpha,512)
            runs += 2

            err = max(
                abs(x-y)
                for a,z in zip(coarse,fine)
                for x,y in zip(a,z)
            )

            maxerr = max(maxerr,err)
            require(err<=eps,"step refinement")
            rows.append(fine)

        def D(y):
            return (s*y[2]+b*y[3])/(s+b)

        for i in range(len(alphas)):
            for j in range(i+1,len(alphas)):
                da = alphas[j]-alphas[i]

                for y,z in zip(rows[i],rows[j]):
                    bound = da*z[1]**2/2

                    require(
                        y[2]-z[2]+eps>=bound,
                        "scalar bound"
                    )
                    require(
                        y[3]-z[3]+eps>=0,
                        "baryon comparison"
                    )
                    require(
                        D(y)-D(z)+eps>=s/(s+b)*bound,
                        "matter bound"
                    )
                    checks += 3


        for i in range(len(alphas)):
            for j in range(i+1,len(alphas)):
                da = alphas[j]-alphas[i]

                for ref,x,y in zip(rows[0],rows[i],rows[j]):
                    diff = (D(x)-D(y))/D(ref)
                    upper = s/(s+b)*da*ref[1]**2/2
                    lower = upper/D(ref)

                    require(
                        lower-eps<=diff<=upper+eps,
                        "inverse Lipschitz bound"
                    )

                    checks += 2

        target = .37*G*s
        ref = rows[0][-1]
        truth = solve(bg,v,target,512)[-1]
        runs += 1
        observed = D(truth)/D(ref)

        lo,hi = 0.,G*s

        for iteration in range(20):
            mid = (lo+hi)/2
            val = D(solve(bg,v,mid,256)[-1])/D(ref)
            runs += 1

            if val > observed:
                lo = mid
            else:
                hi = mid

        require(
            lo-1e-8<=target<=hi+1e-8,
            "inverse recovery bracket"
        )

        print(
            "INVERSE_RECOVERY_PASS",
            "target=",target,
            "bracket=",lo,hi
        )

        for j in range(1,len(alphas)):
            for lo in range(17):
                for hi in range(lo+1,17):
                    u,w = rows[0][lo],rows[0][hi]
                    x,z = rows[j][lo],rows[j][hi]

                    ratio = D(z)*D(u)/(D(w)*D(x))

                    bound = (
                        1-alphas[j]*s/(s+b)
                        *(w[1]**2-u[1]**2)
                        /(2*D(w)**2)
                    )

                    require(
                        ratio<=bound+eps,
                        "two-epoch bound"
                    )
                    checks += 1

print("PYTHON :=",sys.version.split()[0])
print("INTEGRATIONS :=",runs)
print("INEQUALITY_CHECKS :=",checks)
print("MAX_REFINEMENT_DIFFERENCE := %.3e"%maxerr)
print("COMPUTATION_PASS := SCOPED_FLOATING_POINT")
print("LEAN := NOT_RUN")
