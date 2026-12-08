"""Full precision, fixed-geometry SN comparisons; no detector or physical-frame selection."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dovekie_source_audit_20261208"))
from verify import fetch, require, REV
import io, json, hashlib
import numpy as np
from scipy.integrate import cumulative_trapezoid, quad
from scipy.optimize import minimize_scalar
def main():
    hd=fetch("DES-Dovekie_HD.csv"); packed=fetch("STAT+SYS.npz")
    keys=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("VARNAMES:")]
    require(len(keys)==1,"header")
    rows=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("SN:")]
    n=len(rows); require(n==1820 and all(len(r)==len(keys[0]) for r in rows),"rows")
    z,zh,mu,err=[np.array([float(r[keys[0].index(k)]) for r in rows]) for k in ("zHD","zHEL","MU","MUERR")]
    require(np.isfinite(np.stack([z,zh,mu,err])).all() and np.all(z>0) and np.all(zh>-1) and np.all(err>0),"data")
    with np.load(io.BytesIO(packed),allow_pickle=False) as d:
        require(int(d[d.files[0]][0])==n,"dimension")
        u=np.asarray(d[d.files[1]],dtype=float)
    require(u.shape==(n*(n+1)//2,) and np.isfinite(u).all(),"precision")
    P=np.zeros((n,n)); P[np.triu_indices(n)]=u; P=P+np.triu(P,1).T
    L=np.linalg.cholesky(P); one=np.ones(n); v=P@one; den=float(one@v)
    require(den>0,"offset")
    def q(d):
        r=d-(v@d/den)
        a=float(r@P@r); b=float(np.sum((L.T@r)**2))
        require(abs(a-b)<1e-7*max(1,a),"quadratic replay")
        return a
    def mag(d):
        require(np.all(d>0),"distance")
        return 5*np.log10((1+zh)*d*299792.458/70)+25
    def lcdm(om,steps):
        g=np.linspace(0,float(z.max()),steps)
        return np.interp(z,g,cumulative_trapezoid(1/np.sqrt(om*(1+g)**3+1-om),g,initial=0))
    def fit(s):
        f=minimize_scalar(lambda om:q(mag(lcdm(om,s))-mu),bounds=(.05,.6),method="bounded",options={"xatol":1e-10,"maxiter":100})
        require(f.success and .05<f.x<.6,"fit")
        return float(f.x),float(f.fun)
    a,b=fit(8193),fit(16385)
    require(abs(a[0]-b[0])<1e-5 and abs(a[1]-b[1])<1e-3,"refinement")
    require(abs(b[1]-1631.4205375709712)<.001,"parent baseline")
    cases=[]
    for name,p,gw in [("expanding_J",0,.5),("expanding_E",1/3,0),("EMD_J",2/3,.25),("EMD_E",11/15,0)]:
        dc=np.expm1((1-p)*np.log1p(z))/(1-p)
        independent=np.array([quad(lambda x:(1+x)**(-p),0,float(x),epsabs=1e-12,epsrel=1e-12)[0] for x in z])
        require(np.max(np.abs(dc-independent))<1e-10,"distance replay")
        d=mag(dc)-mu; chi=q(d)
        require(abs(chi-q(d+5))<1e-7,"offset replay")
        cases.append({"model":name,"H_power":p,"gw_ratio_power":gw,"profile_chi2":chi,"delta_chi2":chi-b[1]})
    print("AUDIT_RESULT "+json.dumps({"status":"COMPUTATION_PASS_FIXED_GEOMETRY_ONLY","n":n,"source_revision":REV,"sha256":{"hubble":hashlib.sha256(hd).hexdigest(),"precision":hashlib.sha256(packed).hexdigest()},"lcdm":b,"cases":cases,"physical_coupling":"OPEN","siren_likelihood":"NOT_RUN","dfm_mkc_V1_fit":"NOT_RUN"},sort_keys=True))
if __name__=="__main__": main()
