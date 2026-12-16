"""Conditional late-time growth with physical units; no observed-spectrum fit."""
import math,json
import numpy as np
import scipy
from scipy.integrate import solve_ivp
H0=70/3.0856775814913673e19
HBAR=6.582119569e-16
H0_EV=H0*HBAR
AI=1/3.33
OM,OS,OB,OR=.30,.25,.05,9e-5
OL=1-OM-OR
KS=np.array([.02,.05,.1,.2])
K=KS*299792.458/100
MIN_M=K*K/np.sqrt(6*OS*AI)
N0=math.log(AI)
NS=[N0,-math.log(2),-math.log(1.5),0.]
C=OS/OM
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def solve(M,k,rtol,method):
    def rhs(N,y):
        a=math.exp(N); E2=OM/a**3+OR/a**4+OL
        friction=2-(3*OM/a**3+4*OR/a**4)/(2*E2)
        x,u,yb,v=y
        src=1.5*(OS*x+OB*yb)/a**3/E2
        p=0 if math.isinf(M) else k**4/(4*M*M*a**4*E2)
        return [u,src-friction*u-p*x,v,src-friction*v]
    r=solve_ivp(rhs,(N0,0),[1,1,1,1],t_eval=NS,rtol=rtol,atol=rtol/100,method=method,max_step=.02)
    need(r.success and r.y.shape==(4,4),"integration")
    return C*r.y[0]+(1-C)*r.y[2]
def main():
    base=solve(float("inf"),0,1e-12,"DOP853")
    results=[]; mx=0.; skipped=[]
    for M in [1e4,3e4,1e5,3e5,1e6,3e6,1e7]:
        vals=[]
        for k,Kv,mm in zip(KS,K,MIN_M):
            if M<mm or Kv/(AI*M)>.1:
                skipped.append([float(M),float(k)])
                continue
            a=solve(M,Kv,1e-10,"RK45")
            b=solve(M,Kv,1e-12,"DOP853")
            mx=max(mx,float(np.max(np.abs(a-b))))
            need(np.max(np.abs(a-b))<1e-8 and np.all(b>0) and np.all(b<=base+1e-9),"independent replay")
            vals.append((float(k),float(100*(1-(b[-1]/base[-1])**2)),b))
        cross=None
        if len(vals)>=2:
            cross=100*(1-(vals[-1][2][-1]/vals[-1][2][1]/(vals[0][2][-1]/vals[0][2][1]))**2)
        results.append({"mass_H0":M,"mass_eV":M*H0_EV,"suppression_pct":[[k,s] for k,s,_ in vals],"cross_attenuation_pct":cross})
    count=sum(len(r["suppression_pct"]) for r in results)
    need(count==19 and len(skipped)==9,"coverage")
    for r,target in zip(results[-3:],[9.519205495585204,1.0952989497363674,.09896990666053984]):
        need(abs(r["suppression_pct"][-1][1]-target)<1e-6,"independent session receipt")
    print("AUDIT_RESULT "+json.dumps({"status":"COMPUTATION_PASS_CONDITIONAL_GROWTH_ONLY","numpy":np.__version__,"scipy":scipy.__version__,"H0_eV":H0_EV,"cooperative_mass_eV":(MIN_M*H0_EV).tolist(),"old_grid_max_NR_ratio":(K/(AI*256)).tolist(),"H_rec_H0":math.sqrt(OM*1101**3+OR*1101**4+OL),"count":count,"skipped":skipped,"max_solver_disagreement":mx,"results":results,"empirical_growth_fit":"NOT_RUN"},sort_keys=True))
if __name__=="__main__":main()
