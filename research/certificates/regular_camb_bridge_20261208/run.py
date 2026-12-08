"""Frozen regular canonical scalar DE -> CAMB linear fluid bridge.
Numerical predictions, not CMB likelihood or parameter inference.
"""
import hashlib,io,json,math,sys,urllib.request
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import solve_triangular
import camb
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"research/certificates/dovekie_source_audit_20261208"))
from verify import fetch,require
M,F,OM=2.,.25,.2674545820033088
OG=2.473e-5; OB=.02237; NEFF=3.044; WR=OG*(1+7/8*NEFF*(4/11)**(4/3))
NMIN=-math.log(1e13); C=299792.458
HREF={"scalar":71.80028429660126,"lcdm":68.08407557707486}
LCDM_OM=.305773294715705
OUT=Path(__file__).with_name("generated")
OUT.mkdir(exist_ok=True)
def background(kind):
    href=HREF[kind]; om=OM if kind=="scalar" else LCDM_OM
    r=WR/(href/100)**2
    if kind=="scalar":
        vac=3*(1-om-r)*(1-F); x0=math.sqrt(6*(1-om-r)*F)/M
        def h(n,y):
            a=np.exp(n); x,j=y
            return np.sqrt((.5*(j/a**3)**2+.5*M*M*x*x+vac+3*om/a**3+3*r/a**4)/3)
        def rhs(n,y):
            a=math.exp(n); x,j=y; H=h(n,y)
            return [j/(a**3*H),-a**3*M*M*x/H]
        sol=solve_ivp(rhs,(NMIN,0),[x0,0],method="DOP853",rtol=1e-12,atol=[1e-14,1e-22],max_step=.04,dense_output=True)
        require(sol.success,"scalar ODE")
        H=lambda n:href*h(n,sol.sol(n))
        def de(n):
            x,j=sol.sol(n); v=j/np.exp(3*n); rho=.5*v*v+.5*M*M*x*x+vac
            return rho, -1+v*v/rho
    else:
        H=lambda n:href*np.sqrt(om*np.exp(-3*n)+r*np.exp(-4*n)+1-om-r)
        def de(n):return 3*(1-om-r)*np.ones_like(n),-np.ones_like(n)
    return H,de,float(H(0)),om*(href/100)**2
def data():
    hd=fetch("DES-Dovekie_HD.csv"); packed=fetch("STAT+SYS.npz")
    keys=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("VARNAMES:")]
    rows=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("SN:")]
    n=len(rows); require(len(keys)==1 and n==1820 and all(len(r)==len(keys[0]) for r in rows),"SN schema")
    z,zh,mu=[np.array([float(r[keys[0].index(k)]) for r in rows]) for k in ("zHD","zHEL","MU")]
    require(np.isfinite(np.stack([z,zh,mu])).all() and np.all(z>0) and np.all(zh>-1),"SN data")
    with np.load(io.BytesIO(packed),allow_pickle=False) as d:
        require(int(d[d.files[0]][0])==n,"SN size"); u=d[d.files[1]]
    require(u.shape==(n*(n+1)//2,) and np.isfinite(u).all(),"SN precision")
    P=np.zeros((n,n));P[np.triu_indices(n)]=u;P+=np.triu(P,1).T
    L=np.linalg.cholesky(P);v=P@np.ones(n);den=float(np.sum(v));require(den>0,"SN offset")
    br=[]
    for key,n,sha in [("mean",472,"8aff444fdb42c0946342aa0011ab287eda097c4c"),("cov",2547,"fd8e5697ab61379b07b52efb781ea6713417a4d9")]:
        url="https://raw.githubusercontent.com/CobayaSampler/bao_data/bb0c1c9009dc76d1391300e169e8df38fd1096db/desi_bao_dr2/desi_gaussian_bao_ALL_GCcomb_"+key+".txt"
        with urllib.request.urlopen(url,timeout=25) as q:b=q.read(n+1)
        require(len(b)==n and hashlib.sha1(("blob "+str(n)+"\0").encode()+b).hexdigest()==sha,"BAO blob")
        br.append(b)
    rows=[l.split() for l in br[0].decode().splitlines() if l and not l.startswith("#")]
    labels=[(float(r[0]),r[2]) for r in rows]
    expected=[(.295,"DV_over_rs")]+[(z,t) for z in (.51,.706,.934,1.321,1.484) for t in ("DM_over_rs","DH_over_rs")]+[(2.33,"DH_over_rs"),(2.33,"DM_over_rs")]
    require(labels==expected,"BAO order")
    cov=np.loadtxt(io.BytesIO(br[1]));require(cov.shape==(13,13) and np.array_equal(cov,cov.T),"BAO cov")
    B=np.linalg.cholesky(cov); y=solve_triangular(B,[float(r[1]) for r in rows],lower=True)
    def score(d):
        ds=5*np.log10((1+zh)*d.comoving_radial_distance(z))+25-mu
        rr=ds-v@ds/den
        sn=float(rr@P@rr);require(abs(sn-np.sum((L.T@rr)**2))<1e-6,"SN norm")
        rd=d.get_derived_params()["rdrag"]
        x=[]
        for zz,t in labels:
            dm=d.comoving_radial_distance(zz);dh=C/d.hubble_parameter(zz)
            x.append({"DM_over_rs":dm,"DH_over_rs":dh,"DV_over_rs":(zz*dm*dm*dh)**(1/3)}[t]/rd)
        x=solve_triangular(B,x,lower=True); A=float(x@y/(x@x));require(A>0,"BAO amplitude")
        return {"SN":sn,"BAO_absolute":float(np.sum((x-y)**2)),"BAO_profiled":float(np.sum((A*x-y)**2)),"BAO_profile_multiplier":A}
    return score
def run(kind,n,accuracy,score):
    H,de,h0,wm=background(kind)
    p=camb.CAMBparams()
    if kind=="scalar":
        a=np.exp(np.linspace(-math.log(1e8),0,n)); a[-1]=1.
        w=de(np.log(a))[1]
        require(np.all(w>=-1) and np.all(np.diff(w)>=-1e-12),"nonphantom table")
        p.set_dark_energy_w_a(a,w,dark_energy_model="fluid")
    else:p.set_dark_energy(w=-1,dark_energy_model="fluid")
    p.set_cosmology(H0=h0,ombh2=OB,omch2=wm-OB,mnu=0,num_massive_neutrinos=0,nnu=NEFF,TCMB=2.7255,omk=0,tau=.0544,YHe=.2454)
    p.InitPower.set_params(As=2.1e-9,ns=.965)
    p.set_for_lmax(2200,lens_potential_accuracy=1)
    p.set_matter_power(redshifts=[20,2,1,.5,0],kmax=2)
    p.NonLinear=camb.model.NonLinear_none
    p.set_accuracy(AccuracyBoost=accuracy,lAccuracyBoost=accuracy,lSampleBoost=accuracy)
    d=camb.get_results(p)
    z=np.geomspace(1e-5,1e5,300); a=1/(1+z)
    hb=d.hubble_parameter(z); target=H(-np.log1p(z))
    err=float(np.max(np.abs(hb/target-1)))
    require(err<8e-4,"CAMB H transfer mismatch "+str(err))
    rhow,ww=d.get_dark_energy_rho_w(a); rho,w=de(np.log(a))
    erho=float(np.max(np.abs(rhow/(rho/de(0)[0])-1))); ew=float(np.max(np.abs(ww-w)))
    require(erho<2e-5 and ew<2e-6,"DE interpolation")
    cls=d.get_lensed_scalar_cls(lmax=2000,CMB_unit="muK"); lens=d.get_lens_potential_cls(lmax=1000)
    require(cls.shape==(2001,4) and np.isfinite(cls).all() and np.all(cls[2:,0]>0) and np.all(cls[2:,1]>0),"spectra")
    require(np.isfinite(lens).all() and np.all(lens[2:,0]>0),"lensing")
    kk=np.geomspace(.0035,.14,50)
    pk=d.get_matter_power_interpolator(nonlinear=False,hubble_units=False,k_hunit=False)
    power=np.array([pk.P(z,kk) for z in (0,20)])
    require(np.isfinite(power).all() and np.all(power>0),"matter power")
    sig=np.asarray(d.get_sigma8()); f8=np.asarray(d.get_fsigma8()); require(len(sig)==5 and np.all(sig>0) and np.all(np.isfinite(f8)),"growth")
    der=d.get_derived_params()
    metrics={"H0":h0,"omega_m_h2":wm,"omega_m":wm/(h0/100)**2,"sigma8":float(sig[-1]),"S8":float(sig[-1]*math.sqrt(wm/(h0/100)**2/.3)),"sigma8_z20":float(sig[0]),"fsigma8_z0":float(f8[-1]),"derived":{k:float(der[k]) for k in ("thetastar","zstar","rstar","zdrag","rdrag","zeq")},"background_relative_error":err,"rho_de_relative_error":erho,"w_absolute_error":ew,**score(d)}
    np.savez_compressed(OUT/f"{kind}_{n}.npz",ell=np.arange(len(cls)),cls=cls,lens=lens,k_Mpc=kk,power_Mpc3=power,sigma8=sig,fsigma8=f8)
    return metrics,cls,lens,power
def main():
    require(camb.__version__=="1.6.5","CAMB pin")
    score=data(); results={}; arrays={}
    for kind in ("lcdm","scalar"):
        lo,c0,l0,p0=run(kind,801,1,score)
        hi,c1,l1,p1=run(kind,1601,1.5,score)
        tt=float(np.max(np.abs(c1[30:,0]/c0[30:,0]-1)))
        ee=float(np.max(np.abs(c1[30:,1]/c0[30:,1]-1)))
        te=float(np.max(np.abs(c1[30:,3]-c0[30:,3])/np.sqrt(c1[30:,0]*c1[30:,1])))
        pp=float(np.max(np.abs(l1[10:,0]/l0[10:,0]-1)))
        pk=float(np.max(np.abs(p1/p0-1)))
        se=abs(hi["sigma8"]/lo["sigma8"]-1)
        checks={"TT":tt,"EE":ee,"TE_normalized":te,"lensing":pp,"matter_power":pk,"sigma8":se}
        print("CONVERGENCE "+json.dumps({"model":kind,**checks}),flush=True)
        require(max(checks.values())<.01 and se<.002,"resolution convergence")
        hi["convergence"]=checks;results[kind]=hi; arrays[kind]=(c1,l1,p1)
        print("MODEL_RESULT "+json.dumps({"model":kind,**hi},sort_keys=True),flush=True)
    a,b=results["scalar"],results["lcdm"]
    cs,ls,ps=arrays["scalar"];cl,ll,pl=arrays["lcdm"]
    ratios={"sigma8":a["sigma8"]/b["sigma8"],"S8":a["S8"]/b["S8"],"P0_ratio_endpoints":[float(ps[0,i]/pl[0,i]) for i in (0,-1)],"relative_growth_ratio_endpoints":[float((ps[0,i]/ps[1,i])/(pl[0,i]/pl[1,i])) for i in (0,-1)],"TT_ratio_l":[[i,float(cs[i,0]/cl[i,0])] for i in (2,30,200,1000,2000)],"SN_delta":a["SN"]-b["SN"],"BAO_absolute_delta":a["BAO_absolute"]-b["BAO_absolute"]}
    rec={"status":"COMPUTATION_PASS_FROZEN_LINEAR_SPECTRUM_DIAGNOSTIC","camb":camb.__version__,"numpy":np.__version__,"models":results,"ratios":ratios,"primordial":{"As":2.1e-9,"ns":.965,"tau":.0544,"YHe":.2454,"massive_neutrinos":0},"CMB_likelihood":"NOT_RUN","lensing_likelihood":"NOT_RUN","holdout":"NOT_RUN"}
    (OUT/"receipt.json").write_text(json.dumps(rec,indent=2)+"\n")
    print("AUDIT_RESULT "+json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
