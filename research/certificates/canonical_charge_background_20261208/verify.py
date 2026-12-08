"""Bounded exploratory canonical quadratic charged-field background test.
Use the existing polar integrator and independently integrate Cartesian fields.
No CMB calibration, posterior inference, or perturbation validation.
"""
import hashlib, io, json, math, sys, urllib.request
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid, solve_ivp
from scipy.optimize import minimize_scalar
from scipy.interpolate import PchipInterpolator
from scipy.linalg import solve_triangular
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"src"))
sys.path.insert(0,str(ROOT/"research/certificates/dovekie_source_audit_20261208"))
from verify import fetch, require, REV
from dfm_mkc_solver.charge_reduced_background_v1 import (
    ChargeReducedParameters,ChargeReducedInitialData,ChargeReducedSolverConfig,
    solve_charge_reduced_background)
BAO_REV="bb0c1c9009dc76d1391300e169e8df38fd1096db"
BAO_ROOT="https://raw.githubusercontent.com/CobayaSampler/bao_data/"+BAO_REV+"/desi_bao_dr2/desi_gaussian_bao_ALL_GCcomb_"
def bao_fetch(key,n,sha):
    with urllib.request.urlopen(BAO_ROOT+key+".txt",timeout=25) as r: b=r.read(n+1)
    require(len(b)==n and hashlib.sha1(("blob "+str(n)+"\0").encode()+b).hexdigest()==sha,"BAO source")
    return b
def main():
    hd=fetch("DES-Dovekie_HD.csv"); packed=fetch("STAT+SYS.npz")
    bm=bao_fetch("mean",472,"8aff444fdb42c0946342aa0011ab287eda097c4c")
    bc=bao_fetch("cov",2547,"fd8e5697ab61379b07b52efb781ea6713417a4d9")
    header=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("VARNAMES:")]
    rows=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("SN:")]
    n=len(rows)
    require(len(header)==1 and n==1820 and all(len(r)==len(header[0]) for r in rows),"SN schema")
    z,zh,mu,err=[np.array([float(r[header[0].index(k)]) for r in rows]) for k in ("zHD","zHEL","MU","MUERR")]
    require(np.isfinite(np.stack([z,zh,mu,err])).all() and np.all(z>0) and np.all(zh>-1) and np.all(err>0),"SN data")
    with np.load(io.BytesIO(packed),allow_pickle=False) as d:
        require(int(d[d.files[0]][0])==n,"SN precision size"); u=np.asarray(d[d.files[1]],dtype=float)
    require(u.shape==(n*(n+1)//2,) and np.isfinite(u).all(),"SN packed precision")
    P=np.zeros((n,n));P[np.triu_indices(n)]=u;P=P+np.triu(P,1).T
    L=np.linalg.cholesky(P); one=np.ones(n); v=P@one; den=float(one@v)
    require(den>0,"SN offset")
    br=[l.split() for l in bm.decode().splitlines() if l.strip() and not l.startswith("#")]
    labels=[(float(r[0]),r[2]) for r in br]
    expected=[(.295,"DV_over_rs")]+[(zz,t) for zz in (.51,.706,.934,1.321,1.484) for t in ("DM_over_rs","DH_over_rs")]+[(2.33,"DH_over_rs"),(2.33,"DM_over_rs")]
    require(labels==expected,"BAO row labels")
    C=np.loadtxt(io.BytesIO(bc));require(C.shape==(13,13) and np.array_equal(C,C.T),"BAO covariance")
    B=np.linalg.cholesky(C); y=solve_triangular(B,[float(r[1]) for r in br],lower=True)
    def scores(E,D):
        d=5*np.log10((1+zh)*D(z)*299792.458/70)+25-mu
        r=d-(v@d/den)
        s=float(r@P@r)
        require(abs(s-float(np.sum((L.T@r)**2)))<1e-7*max(1,s),"SN quadratic")
        x=[]
        for zz,tag in labels:
            dm=float(D(zz));dh=1/float(E(zz))
            x.append({"DM_over_rs":dm,"DH_over_rs":dh,"DV_over_rs":(zz*dm*dm*dh)**(1/3)}[tag])
        x=solve_triangular(B,x,lower=True)
        A=float(x@y/(x@x));require(A>0,"BAO positive scale")
        b=float(np.sum((y-A*x)**2))
        return [s,b,s+b,A]
    Or=9e-5; Ob=.05; Ni=-math.log(3.33)
    def ref(om):
        g=np.linspace(0,2.33,16385)
        E=lambda z:np.sqrt(om*(1+z)**3+Or*(1+z)**4+1-om-Or)
        D=PchipInterpolator(g,cumulative_trapezoid(1/E(g),g,initial=0))
        return scores(E,D)
    opt=minimize_scalar(lambda x:ref(x)[2],bounds=(.20,.45),method="bounded",options={"xatol":1e-9,"maxiter":60})
    require(opt.success,"LCDM optimizer")
    base_fit={"omega_m":float(opt.x),"scores":ref(opt.x)}
    def physical(M,om,samples,rtol):
        # Units 8piG=1, H_ref=1. Reference densities, not physical calibration.
        c=3*(om-Ob); rad=3*Or; bary=3*Ob; vac=3*(1-om-Or)
        a=math.exp(Ni); Q=c/M; phi=math.sqrt(c)/M*a**(-1.5)
        Href=math.sqrt((3*om*a**-3+rad*a**-4+vac)/3)
        margin=1-3*phi*phi/8;require(margin>0,"initial Friedmann margin")
        H=Href/math.sqrt(margin); vel=-1.5*H*phi
        p=ChargeReducedParameters(alpha=1,beta=1,Lambda=vac,w0=-1,wa=0,rho_star=0,m_phi_squared=M*M,lambda_phi=0,Q_theta=Q)
        initial=ChargeReducedInitialData(phi=phi,v=vel,theta=0,rho_m=bary*a**-3,rho_r=rad*a**-4)
        cfg=ChargeReducedSolverConfig(N_initial=Ni,N_final=0,samples=samples,rtol=rtol,atol=rtol*.01)
        sol=solve_charge_reduced_background(p,initial,cfg)
        require(sol.success and np.all(sol.phi>0) and np.all(sol.H>0),"polar solution")
        # Independent local Cartesian equations, no division by radial amplitude.
        def rhs(N,Y):
            X,Yf,U,V=Y
            h=math.sqrt((.5*(U*U+V*V+M*M*(X*X+Yf*Yf))+bary*math.exp(-3*N)+rad*math.exp(-4*N)+vac)/3)
            return [U/h,V/h,-3*U-M*M*X/h,-3*V-M*M*Yf/h]
        cart=solve_ivp(rhs,(Ni,0),[phi,0,vel,Q/(a**3*phi)],method="DOP853",t_eval=sol.N,rtol=rtol*.1,atol=rtol*.001,max_step=.01)
        require(cart.success and cart.y.shape==(4,samples),"Cartesian integration")
        X,Y,U,V=cart.y
        qc=sol.a**3*(X*V-Y*U)
        e=.5*(U*U+V*V+M*M*(X*X+Y*Y))
        hc=np.sqrt((e+bary/sol.a**3+rad/sol.a**4+vac)/3)
        ce=float(np.max(np.abs(qc/Q-1))); he=float(np.max(np.abs(hc/sol.H-1)))
        require(ce<2e-6 and he<2e-6,"charge/independent H")
        zs=(1/sol.a-1)[::-1]; h=(sol.H/sol.H[-1])[::-1]
        require(abs(zs[0])<1e-12 and zs[-1]>=2.33-1e-12,"redshift coverage")
        # Integrated distance in N; monotone shape-preserving interpolation.
        d=cumulative_trapezoid(1/h,zs,initial=0)
        E=PchipInterpolator(zs,h); D=PchipInterpolator(zs,d)
        s=scores(E,D)
        return s,{"charge_relative_error":ce,"independent_H_relative_error":he,"H0_over_reference":float(sol.H[-1]),"max_relative_H_vs_matched_LCDM":float(np.max(np.abs(h/np.sqrt(om*(1+zs)**3+Or*(1+zs)**4+1-om-Or)-1)))}
    results=[]
    # Fixed grid, not tuned to these results. All points must complete.
    masses=[8,16,32,64,128,256]; oms=[.28,.30,.32,.34,.36]
    for om in oms:
        ref_score=ref(om)
        for M in masses:
            s0,_=physical(M,om,1201,2e-9)
            s,diag=physical(M,om,2401,2e-10)
            discrepancy=max(abs(a-b) for a,b in zip(s0[:3],s[:3]))
            require(discrepancy<.01,"grid refinement at "+str((M,om)))
            result={"M_over_Href":M,"reference_omega_m":om,"scores":s,"matched_LCDM_scores":ref_score,"delta_joint_vs_matched":s[2]-ref_score[2],"delta_joint_vs_optimized_LCDM":s[2]-base_fit["scores"][2],"max_chi2_refinement_error":discrepancy,**diag}
            results.append(result)
            print("GRID_RESULT "+json.dumps(result,sort_keys=True),flush=True)
    require(len(results)==30,"complete grid")
    print("AUDIT_RESULT "+json.dumps({"status":"COMPUTATION_PASS_EXPLORATORY_FIXED_GRID","n_sn":n,"n_bao":13,"grid_points":len(results),"best_grid":min(results,key=lambda r:r["scores"][2]),"lcdm":base_fit,"score_order":["SN","BAO","diagnostic_sum","BAO_amplitude"],"data_sha256":{k:hashlib.sha256(vv).hexdigest() for k,vv in [("sn",hd),("precision",packed),("bao_mean",bm),("bao_cov",bc)]},"max_refinement_error":max(r["max_chi2_refinement_error"] for r in results),"max_charge_error":max(r["charge_relative_error"] for r in results),"max_cartesian_H_error":max(r["independent_H_relative_error"] for r in results),"physical_calibration":"NOT_RUN","perturbations":"NOT_RUN","independent_holdout":"NOT_RUN"},sort_keys=True),flush=True)
if __name__=="__main__":main()
