from fractions import Fraction as F
from itertools import product
from parent_jet import jet


def reconstruct(zs, js):
    z1,z2=zs
    v=js[0][1]; assert js[1][1]==v
    A=(js[0][2]-js[1][2])/(z2-z1)
    B=js[0][2]+A*z1
    M=B+2*v
    assert A>0 and M>0
    C3=js[0][3]-A*(6-v)*z1
    assert js[1][3]-A*(6-v)*z2==C3
    u=C3+2*B-M*(v-3)
    C=4*B+M*(B-6*v+15)
    rows=[(-2*v,F(0),u)]
    for z,j in zip(zs,js):
        rows.append((20*v-7*M+8*A*z,A*z*z,j[4]-C-A*(-28+12*v-2*M)*z))
    aa=sum(a*a for a,b,y in rows); ab=sum(a*b for a,b,y in rows); bb=sum(b*b for a,b,y in rows)
    ay=sum(a*y for a,b,y in rows); by=sum(b*y for a,b,y in rows)
    det=aa*bb-ab*ab
    exceptional=v==0 and 8*A*z1*z2==7*M*(z1+z2)
    assert (det==0)==exceptional
    if exceptional:return None
    h=(bb*ay-ab*by)/det; theta=(aa*by-ab*ay)/det
    assert all(a*h+b*theta==y for a,b,y in rows)
    O=M*F(2,3); c=A/theta; r=(-2*h-3*O)/4
    return (c*O,(1-c)*O,r,1-O-r,v,theta)

def main():
    checks=coop=zero=0
    for s,b,r,v,theta,zs in product([F(1,20),F(1,5),F(2,5)],[F(1,20),F(1,4),F(2,5)],[F(0),F(1,10),F(1,5)],[F(0),F(1,7),F(1),F(3)],[F(1,100),F(1,10),F(1),F(7)],[(F(1),F(16)),(F(1,16),F(1)),(F(2),F(3))]):
        if s+b+r>1:continue
        js=[jet(s,b,r,v,theta,z) for z in zs]
        assert reconstruct(zs,js)==(s,b,r,1-s-b-r,v,theta)
        checks+=1; zero+=v==0; coop+=theta*zs[1]<=F(3,2)*s
    collisions=0
    # Singular locus, physical interior, and nonzero-velocity negative control.
    for O,zs,r,c in product([F(1,4),F(1,2),F(3,4)],[(F(1),F(2)),(F(2),F(5)),(F(1,3),F(3))],[F(1,32),F(1,16)],[F(1,3),F(1,2),F(3,4)]):
        M=F(3,2)*O; z1,z2=zs; A=7*M*(z1+z2)/(8*z1*z2); theta=A/c
        d=F(1,32); r2=r+d; theta2=theta+16*d/(z1+z2); c2=A/theta2
        assert O+r2<1 and 0<c2<c<1
        j1=[jet(c*O,(1-c)*O,r,F(0),theta,z) for z in zs]
        j2=[jet(c2*O,(1-c2)*O,r2,F(0),theta2,z) for z in zs]
        assert j1==j2 and reconstruct(zs,j1) is None
        j3=[jet(c*O,(1-c)*O,r,F(1,7),theta,z) for z in zs]
        assert reconstruct(zs,j3)==(c*O,(1-c)*O,r,1-O-r,F(1,7),theta)
        collisions+=1
    print('TWO_SCALE_EXACT_RECOVERY_CASES :=',checks)
    print('COOPERATIVE_SUBSET :=',coop)
    print('ZERO_INITIAL_VELOCITY_SUBSET :=',zero)
    print('EXCEPTIONAL_EXACT_COLLISIONS :=',collisions)
    print('NONZERO_VELOCITY_NEGATIVE_CONTROLS :=',collisions)
    print('STATUS := COMPUTATION_PASS; LEAN := NOT_RUN')
if __name__=='__main__':main()
