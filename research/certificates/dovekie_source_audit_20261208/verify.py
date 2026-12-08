"""Pinned DES-Dovekie precision and flat-LCDM baseline audit; no DFM fit."""
import hashlib, json, math, pathlib, tempfile, urllib.request
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import minimize_scalar
REV = "c9a4fcafc4cbd19bd750dee47fc76194a45c181f"
ROOT = "https://raw.githubusercontent.com/des-science/DES-SN5YR/"+REV+"/4_DISTANCES_COVMAT/"
FILES = {"DES-Dovekie_HD.csv": (148002,"f80ec4e2795edcbf3442f460c539bea56226027a"), "STAT+SYS.npz": (6244951,"4289666487f427782ec81c327ae7f7741f0f5fe5")}
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def fetch(name):
    n, sha = FILES[name]
    with urllib.request.urlopen(ROOT+name.replace("+","%2B"),timeout=25) as r:
        b=r.read(n+1)
    require(len(b)==n,"size mismatch: "+name)
    require(hashlib.sha1(("blob "+str(n)+"\0").encode()+b).hexdigest()==sha,"blob mismatch")
    return b
def main():
    import io
    hd=fetch("DES-Dovekie_HD.csv")
    packed=fetch("STAT+SYS.npz")
    header=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("VARNAMES:")]
    require(len(header)==1,"header")
    rows=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("SN:")]
    n=len(rows)
    require(n==1820 and all(len(r)==len(header[0]) for r in rows),"row schema")
    col=lambda k: np.array([float(r[header[0].index(k)]) for r in rows])
    z,zh,mu,err=map(col,("zHD","zHEL","MU","MUERR"))
    require(np.isfinite(np.stack((z,zh,mu,err))).all() and np.all(z>0) and np.all(1+zh>0) and np.all(err>0),"invalid measurements")
    with np.load(io.BytesIO(packed),allow_pickle=False) as d:
        require(len(d.files)>=2 and int(d[d.files[0]][0])==n,"precision dimension")
        u=np.asarray(d[d.files[1]],dtype=float)
    require(u.shape==(n*(n+1)//2,) and np.isfinite(u).all(),"packed precision")
    P=np.zeros((n,n)); P[np.triu_indices(n)]=u
    P=P+np.triu(P,1).T
    L=np.linalg.cholesky(P)
    ones=np.ones(n); v=P@ones; den=float(ones@v)
    require(den>0,"offset denominator")
    def model(om,steps):
        grid=np.linspace(0,float(z.max()),steps)
        dc=np.interp(z,grid,cumulative_trapezoid(1/np.sqrt(om*(1+grid)**3+1-om),grid,initial=0))*299792.458/70
        return 5*np.log10((1+zh)*dc)+25
    def q(delta):
        r=delta-(v@delta/den)
        return float(r@P@r)
    def fit(steps):
        r=minimize_scalar(lambda om:q(model(om,steps)-mu),bounds=(0.05,0.6),method="bounded",options={"xatol":1e-10,"maxiter":100})
        require(r.success and 0.05<r.x<0.6,"optimizer")
        return float(r.x),float(r.fun)
    a,b=fit(8193),fit(16385)
    require(abs(a[0]-b[0])<1e-5 and abs(a[1]-b[1])<1e-3,"grid convergence")
    d=model(b[0],16385)-mu
    require(abs(q(d)-q(d+5))<1e-7,"offset invariance")
    require(abs(q(d)-float(np.sum((L.T@(d-(v@d/den)))**2)))<1e-6,"independent quadratic evaluation")
    out={"status":"COMPUTATION_PASS_BASELINE_ONLY","source_revision":REV,"sha256":{k:hashlib.sha256(vv).hexdigest() for k,vv in zip(FILES,(hd,packed))},"n":n,"precision_packed_length":len(u),"z_range":[float(z.min()),float(z.max())],"omega_m":b[0],"profile_chi2":b[1],"grid_comparison":[a,b],"numpy":np.__version__,"dfm_fit":"NOT_RUN","independent_dataset":"NO: recalibration of DES-SN5YR, not independent of original sample"}
    print("AUDIT_RESULT "+json.dumps(out,sort_keys=True))
if __name__=="__main__": main()
