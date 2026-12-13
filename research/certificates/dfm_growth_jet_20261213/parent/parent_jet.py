"""Independent exact formal-series recurrence; Python standard library only."""
from fractions import Fraction as F
from itertools import product
from math import factorial
N=4

def mul(a,b):
    return [sum((a[j]*b[i-j] for j in range(i+1)),F(0)) for i in range(N+1)]
def inv(a):
    b=[1/a[0]]+[F(0)]*N
    for i in range(1,N+1): b[i]=-sum(a[j]*b[i-j] for j in range(1,i+1))/a[0]
    return b

def jet(s,b,r,v,theta,z):
    O=s+b;c=s/O;alpha=theta*z
    a,H,x,u,y,w=[[q]+[F(0)]*N for q in (F(1),F(1),F(1),v,F(1),v)]
    for i in range(N):
        ai=inv(a);a2=mul(ai,ai);a3=mul(a2,ai);a4=mul(a3,ai)
        D=[c*xx+(1-c)*yy for xx,yy in zip(x,y)]
        grav=mul(a3,D)[i]*F(3,2)*O
        rhs=(mul(a,H)[i],-F(3,2)*O*a3[i]-2*r*a4[i],u[i],-2*mul(H,u)[i]+grav-alpha*mul(a4,x)[i],w[i],-2*mul(H,w)[i]+grav)
        for vec,val in zip((a,H,x,u,y,w),rhs):vec[i+1]=val/F(i+1)
    return [factorial(i)*(c*x[i]+(1-c)*y[i]) for i in range(N+1)]

def coeffs(zs,ys):
    a,b,c=zs;u,v,w=ys
    q=((w-v)/(c-b)-(v-u)/(b-a))/(c-a)
    l=(v-u)/(b-a)-q*(a+b)
    return u-l*a-q*a*a,l,q

def recover(zs,js):
    v=js[0][1]; B,L,Q=coeffs(zs,[j[2] for j in js]); assert Q==0
    A=-L; Om=(B+2*v)/F(3,2)
    C,L4,Q4=coeffs(zs,[j[4] for j in js]); theta=Q4/A;c=A/theta
    hp=(L4/A+28-12*v+3*Om)/8
    r=(-2*hp-3*Om)/4
    return c*Om,(1-c)*Om,r,1-Om-r,v,theta

def main():
    checks=0
    for s,b,r,v,theta,zs in product([F(1,20),F(1,5),F(2,5)],[F(1,20),F(1,4),F(2,5)],[F(0),F(1,10),F(1,5)],[F(0),F(1,7),F(1),F(3)],[F(1,100),F(1,10),F(1),F(7)],[(F(1),F(16),F(81)),(F(1,16),F(1),F(16)),(F(2),F(3),F(5))]):
        if s+b+r>1:continue
        js=[jet(s,b,r,v,theta,z) for z in zs]
        assert recover(zs,js)==(s,b,r,1-s-b-r,v,theta)
        A=s/(s+b)*theta
        # Verify D''' slope separately.
        _,l,q=coeffs(zs,[j[3] for j in js]);assert l==A*(6-v) and q==0
        checks+=1
    # theta=0 hides the split for fixed total matter.
    for r,v in product([F(0),F(1,10)],[F(0),F(1,7),F(1)]):
        assert jet(F(1,10),F(2,5),r,v,F(0),F(1))==jet(F(1,5),F(3,10),r,v,F(0),F(16))
    print('EXACT_PARAMETER_RECOVERY_CASES :=',checks)
    print('ZERO_PRESSURE_COLLISION_CASES := 6')
    print('STATUS := COMPUTATION_PASS')
if __name__=='__main__':main()
