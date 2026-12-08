"""Canonical uncharged scalar DE diagnostic with separate dust; full SN and BAO precision."""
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
    def physical(M,f,om,samples,tol,independent=False):
        # All densities in 8piG=1, H_ref=1 units. Separate dust includes CDM.
        Ni=-math.log(21.0); a=math.exp(Ni)
        vac=3*(1-om-Or)*(1-f)
        phi=math.sqrt(6*(1-om-Or)*f)/M
        p=ChargeReducedParameters(alpha=1,beta=1,Lambda=vac,w0=-1,wa=0,rho_star=0,m_phi_squared=M*M,lambda_phi=0,Q_theta=0)
        init=ChargeReducedInitialData(phi=phi,v=0,theta=0,rho_m=3*om*a**-3,rho_r=3*Or*a**-4)
        cfg=ChargeReducedSolverConfig(N_initial=Ni,N_final=0,samples=samples,rtol=tol,atol=tol*.01)
        sol=solve_charge_reduced_background(p,init,cfg)
        require(sol.success and np.all(sol.phi>0) and np.all(sol.H>0),"positive radial branch")
        h=(sol.H/sol.H[-1])[::-1];zs=(1/sol.a-1)[::-1]
        D=PchipInterpolator(zs,cumulative_trapezoid(1/h,zs,initial=0))
        E=PchipInterpolator(zs,h)
        w=(.5*sol.v**2-.5*M*M*sol.phi**2-vac)/(.5*sol.v**2+.5*M*M*sol.phi**2+vac)
        require(np.min(w)>=-1-1e-12,"NEC")
        err=0.
        if independent:
            def rhs(N,Y):
                x,u=Y
                H=math.sqrt((.5*(u*u+M*M*x*x)+vac+3*om*math.exp(-3*N)+3*Or*math.exp(-4*N))/3)
                return [u/H,-3*u-M*M*x/H]
            b=solve_ivp(rhs,(Ni,0),[phi,0],method="DOP853",t_eval=sol.N,rtol=tol*.1,atol=tol*.001,max_step=.025)
            require(b.success and b.y.shape==(2,samples),"independent integration")
            H=np.sqrt((.5*(b.y[1]**2+M*M*b.y[0]**2)+vac+3*om/sol.a**3+3*Or/sol.a**4)/3)
            err=float(np.max(np.abs(H/sol.H-1)))
            require(err<1e-7,"independent H")
        return scores(E,D),float(w[-1]),float(om/sol.H[-1]**2),err
    results=[]
    for M in [.25,.5,1.,1.5,2.]:
        for f in [.25,.5,1.]:
            fit=minimize_scalar(lambda om:physical(M,f,om,1801,2e-9)[0][2],bounds=(.20,.45),method="bounded",options={"xatol":2e-7,"maxiter":45})
            require(fit.success and .20<fit.x<.45,"DE profile")
            s0,w0,_,_=physical(M,f,fit.x,1801,2e-9)
            s,w,om0,e=physical(M,f,fit.x,3601,2e-10,True)
            discrepancy=max(abs(a-b) for a,b in zip(s0[:3],s[:3]))
            require(discrepancy<.01,"refinement")
            result={"mass_over_Href":M,"initial_scalar_fraction_of_DE":f,"reference_om":float(fit.x),"actual_om0":om0,"w_today":w,"scores":s,"delta_vs_LCDM":s[2]-base_fit["scores"][2],"refinement_error":discrepancy,"independent_H_error":e}
            results.append(result);print("GRID_RESULT "+json.dumps(result,sort_keys=True),flush=True)
    require(len(results)==15,"full grid")
    print("AUDIT_RESULT "+json.dumps({"status":"COMPUTATION_PASS_RESTRICTED_DE_DIAGNOSTIC","grid_points":len(results),"n_sn":n,"n_bao":13,"lcdm":base_fit,"best_grid":min(results,key=lambda r:r["scores"][2]),"data_sha256":{k:hashlib.sha256(vv).hexdigest() for k,vv in [("sn",hd),("precision",packed),("bao_mean",bm),("bao_cov",bc)]},"max_refinement":max(r["refinement_error"] for r in results),"max_H_error":max(r["independent_H_error"] for r in results),"full_unified_model":"NOT_RUN","holdout":"NOT_RUN"},sort_keys=True))
if __name__=="__main__":main()
