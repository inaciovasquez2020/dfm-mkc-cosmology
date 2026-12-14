"""Reproduce a necessary BBN charge-budget bound; no stiff ODE integration."""
import math,json
from fractions import Fraction as Q
from scipy.integrate import quad
T0=2.7255*8.617333262e-11
H0ev=70/3.0856775814913673e19*6.582119569e-16
ai=1/3.33; c=.75
def thermo(T):
    y=.51099895069/T
    def f(x,p):
        E=math.hypot(x,y); b=math.exp(-E)/(1+math.exp(-E))
        return x*x*E*b if p==0 else x**4/E*b
    r=2/math.pi**2*quad(lambda x:f(x,0),0,math.inf,epsabs=1e-12,epsrel=1e-11)[0]
    p=2/(3*math.pi**2)*quad(lambda x:f(x,1),0,math.inf,epsabs=1e-12,epsrel=1e-11)[0]
    return r,p,2+45*(r+p)/(2*math.pi**2)
def main():
    r,p,g=thermo(1.)
    a=T0*(2/g)**(1/3)
    tn=(g/thermo(3.)[2])**(1/3)
    rg=3*9e-5/(1+(7/8)*3.044*(4/11)**(4/3))/T0**4
    rad=rg*(1+r/(math.pi**2/15)+(7/8)*3*tn**4)
    L=math.sqrt(6)*math.log(ai/a); C=math.sqrt(c)*ai**(-1.5)
    def lower(M):return c*c/(2*a**6*(C+M*L)**2*rad)
    floor=(c/math.sqrt(.2*a**6*rad)-C)/L
    if not (abs(a-1.6863910024865736e-10)<1e-20 and abs(rad/2.773112348672425e35-1)<1e-9 and abs(floor*H0ev/1.9003774468321685e-23-1)<1e-8):raise RuntimeError("thermodynamic replay")
    # Rational conditional certificate: if a <= 2e-10, a >= 1e-10,
    # rad <= 4e35, then L < 60 (ln(ai/a)<24), C < 6.
    # ln(ai/a)<24 follows from ai<1 and exp(24) > 10^10.
    exp24=sum(Q(24)**j/math.factorial(j) for j in range(81))
    if not (exp24>10**10 and Q(6)**2>Q(3,4)*Q(333,100)**3):raise RuntimeError("log/radius")
    M=4*10**9
    lo=Q(3,4)**2/(2*Q(2,10**10)**6*Q(4*10**35)*(6+60*M)**2)
    if not lo>Q(1,10):raise RuntimeError("rational exclusion")
    # Prove the same conservative cooperative late-time power bound:
    # 1-R^2 <= c_fraction * alpha * I^2. With a normalized to a_i,
    # I_phys = int dt/a^2 <= (2/sqrt(Om))*(a_i^-1/2-1).
    # 1-R^2 <= c_fraction K^4/(4 M^2) I_phys^2.
    # Use K <= 600, a_i^-1/2 < 2, sqrt(Om) > 1/2.
    upper=Q(5,6)*Q(600)**4*Q(4)**2/(4*M*M)
    if not upper<Q(3,10**8):raise RuntimeError("growth bound")
    print("BBN_RESULT "+json.dumps({"a":a,"radiation":rad,"H0_eV":H0ev,"mass_floor_eV":floor*H0ev,"ratios":[[M,lower(M)] for M in [1e6,3e6,1e7,1e8,1e9,1e10,1e11]],"conservative_mass_H0_floor":M,"conservative_ratio_lower":str(lo),"conservative_power_suppression_upper":str(upper),"status":"COMPUTATION_PASS_CONDITIONAL_BOUND_ONLY"}))
if __name__=="__main__":main()
