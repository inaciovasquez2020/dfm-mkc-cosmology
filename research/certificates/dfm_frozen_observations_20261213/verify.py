"""Frozen archived-model DES BAO replay and bounded ACT lens-only rebuild."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import urllib.request
import zipfile
import numpy as np
from scipy.integrate import solve_ivp, quad
from scipy.linalg import solve_triangular

ROOT = Path(__file__).resolve().parent
FROZEN = json.loads((ROOT / "frozen.json").read_text())
C_LIGHT = 299792.458
WR = 8.113194226883829e-5 * (71.80028429660126 / 100)**2
Z_DES = 0.851
ACT_ROOT = "https://raw.githubusercontent.com/Lbalkenhol/candl_data/c4eb8fbc5b0eb259ba487494b3cff918eac5c47a/candl_data/ACT_DR6_Lens_v1/"
DES_URL = "https://raw.githubusercontent.com/cosmosis-developers/cosmosis-standard-library/a51c641cbd028f6d71629bd4072d2d0f6c6901c7/likelihood/bao/des/y6-no-desi/likelihood_DESY6_DR1tiles_noDESI.csv"

def fetch(url, size, sha):
    with urllib.request.urlopen(url, timeout=30) as response:
        raw = response.read(size + 1)
    assert len(raw) == size
    assert hashlib.sha1(("blob " + str(size) + "\0").encode() + raw).hexdigest() == sha
    return raw

def inputs():
    b = np.loadtxt(io.BytesIO(fetch(ACT_ROOT+"ACT_DR6_kk_bdp.txt",250,"63b6685ec2391f8a18e127673f7f16c664563c58")))
    cov = np.loadtxt(io.BytesIO(fetch(ACT_ROOT+"ACT_DR6_kk_cov_lens_only.txt",2514,"d69afb138b707a9d3cf84803a9476807a6b3dbf5")))
    windows = np.loadtxt(io.BytesIO(fetch(ACT_ROOT+"windows/kk_window_functions.txt",824999,"7e5502aad1b862b2e43ee4c845e43094c7f59013")))
    table = np.loadtxt(io.BytesIO(fetch(DES_URL,26011,"1b917e06e7220ab3ab9208b85e408d5e13c886d3")),delimiter=",",skiprows=1)
    assert b.shape == (10,) and cov.shape == (10,10) and np.array_equal(cov,cov.T)
    # Pinned release repeats the final multipole with zero weights.
    assert windows.shape == (3000,11)
    assert np.array_equal(windows[:-1,0],np.arange(2,3001))
    assert windows[-1,0]==3000 and np.all(windows[-2:,1:]==0)
    assert np.all(windows[:,1:] >= 0) and np.allclose(windows[:,1:].sum(axis=0),1,rtol=0,atol=1e-12)
    active = np.any(windows[:,1:] != 0,axis=1)
    ell = windows[active,0].astype(int)
    assert ell.min()==40 and ell.max()==763
    assert table.shape == (1000,2) and np.isfinite(table).all() and np.all(np.diff(table[:,0])>0)
    return b,cov,ell,windows[active,1:],table

def background(q, method):
    h = q["Href"]
    om,rad = q["omega_m_h2"]/(h/100)**2, WR/(h/100)**2
    f = q["fraction"]
    V = 3*(1-om-rad)*(1-f)
    X = math.sqrt(6*(1-om-rad)*f)/2
    def E(N,Y):
        a = np.exp(N)
        phi,j = Y
        return np.sqrt(om/a**3 + rad/a**4 + (.5*(j/a**3)**2+2*phi**2+V)/3)
    def rhs(N,Y):
        a = math.exp(N)
        phi,j = Y
        e = E(N,Y)
        return [j/a**3/e,-4*a**3*phi/e]
    sol = solve_ivp(rhs,(math.log(1e-14),0),[X,0],method=method,rtol=1e-12,atol=[1e-14,1e-24],max_step=.04,dense_output=True)
    assert sol.success and np.isfinite(sol.y).all()
    H0 = float(h*E(0,sol.y[:,-1]))
    DM = C_LIGHT/h*quad(lambda N: math.exp(-N)/float(E(N,sol.sol(N))),-math.log1p(Z_DES),0,epsabs=1e-12,epsrel=1e-12)[0]
    return H0,DM,V,X,sol,E

def des_score(dm,rd,table):
    a = dm/(1627.70*(1+Z_DES))*147.8/rd
    assert table[0,0]<a<table[-1,0], "outside DES profile"
    return a,float(np.interp(a,table[:,0],table[:,1]))

def metric(b,cov):
    L = np.linalg.cholesky(cov)
    hartlap = (792-10-2)/(792-1)
    def whiten(v):
        return solve_triangular(L,v,lower=True)*math.sqrt(hartlap)
    def chi(y):
        r = b-y
        t = whiten(r)
        v = float(t@t)
        assert abs(v-float(hartlap*r@np.linalg.solve(cov,r)))<1e-9
        return v
    return whiten,chi

def rebuild(m, settings, ell, W, table):
    import camb
    from camb.dark_energy import DFMQuadratic
    assert camb.__version__=="1.6.5"
    label,lmax,margin,lensacc,acc,kmax,hm = settings
    q=m["parameters"]
    H0,DM,V,X,sol,E=background(q,"DOP853")
    p=camb.CAMBparams()
    p.set_cosmology(H0=H0,ombh2=q["omega_b_h2"],omch2=q["omega_m_h2"]-q["omega_b_h2"],omk=0,mnu=0,num_massive_neutrinos=0,nnu=3.044,TCMB=2.7255,tau=q["tau"],YHe=.2454)
    p.InitPower.set_params(As=math.exp(q["ln10As"])*1e-10,ns=q["ns"])
    if q["fraction"]>0:
        de=DFMQuadratic()
        de.href_mpc=q["Href"]/C_LIGHT
        de.mass_ratio=2.
        de.vac_ref=V
        de.initial_phi=X
        de.n_table=24001
        de.astart=1e-14
        p.DarkEnergy=de
    p.set_for_lmax(lmax,lens_potential_accuracy=lensacc,lens_margin=margin)
    p.set_matter_power(redshifts=[0],kmax=kmax)
    p.NonLinearModel.set_params(halofit_version=hm)
    p.NonLinear=camb.model.NonLinear_lens
    p.set_accuracy(AccuracyBoost=acc,lAccuracyBoost=acc,lSampleBoost=acc)
    assert p.NonLinearModel.get_halofit_version()==hm
    result=camb.get_results(p)
    zz=np.geomspace(1e-5,1e5,150)
    ns=-np.log1p(zz)
    expected=q["Href"]*E(ns,sol.sol(ns))
    assert np.max(abs(result.hubble_parameter(zz)/expected-1))<1e-7
    pp=result.get_lens_potential_cls(lmax=763)[:,0]
    assert pp.shape==(764,) and np.isfinite(pp).all() and np.all(pp[ell]>0)
    y=W.T@(pp[ell]*(math.pi/2))
    rd=float(result.get_derived_params()["rdrag"])
    dm=float(result.comoving_radial_distance(Z_DES))
    assert abs(dm/DM-1)<1e-7
    alpha,des=des_score(dm,rd,table)
    return y,{"settings":list(settings),"H0":H0,"rdrag":rd,"DM_DES":dm,"alpha_DES":alpha,"chi2_DES":des,"ACT_bandpowers":y.tolist()}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path)
    ap.add_argument("--rebuild",action="store_true")
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    b,cov,ell,W,table=inputs()
    whiten,chi=metric(b,cov)
    results={}
    if args.archive:
        assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==FROZEN["archive"]["sha256"]
    for name,m in FROZEN["models"].items():
        a=background(m["parameters"],"DOP853")[:2]
        bck=background(m["parameters"],"RK45")[:2]
        assert np.max(abs(np.asarray(a)/bck-1))<1e-10
        H0,dm=a
        assert abs(H0-m["H0"])<1e-6 and abs(dm-m["DM_DES"])<1e-7
        alpha,des=des_score(dm,m["rdrag"],table)
        assert abs(alpha-m["alpha_DES"])<1e-12 and abs(des-m["chi2_DES"])<1e-9
        y=np.array(m["ACT_bandpowers"])
        if args.archive:
            with zipfile.ZipFile(args.archive) as z:
                assert z.testzip() is None
                r=json.loads(z.read("profile/receipt.json"))["models"][name]["accuracy3"]
                assert r["parameters"]==m["parameters"] and r["rdrag"]==m["rdrag"]
                with np.load(io.BytesIO(z.read("profile/"+name+"_fit_accuracy3_lensing.npz")),allow_pickle=False) as f:
                    y2=W.T@(f["pp"][ell]*(math.pi/2))
                assert np.allclose(y,y2,rtol=1e-12,atol=0)
        score=chi(y)
        assert abs(score-m["chi2_ACT"])<1e-10
        results[name]={"frozen":{"H0":H0,"DM_DES":dm,"alpha_DES":alpha,"chi2_DES":des,"chi2_ACT":score}}
    def delta(key,field):
        return results["scalar_fixed_mass"][key][field]-results["lcdm"][key][field]
    assert abs(delta("frozen","chi2_DES")-FROZEN["delta_DES"])<1e-9
    assert abs(delta("frozen","chi2_ACT")-FROZEN["delta_ACT"])<1e-10
    receipt={"status":"FROZEN_PASS","results":results,"full_DES_3x2pt":"BLOCKED","ACT_rebuild":"NOT_RUN"}
    def save():
        args.output.write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    save()
    print("FROZEN_REPLAY_PASS",flush=True)
    if not args.rebuild:
        return
    receipt["ACT_rebuild"]="INCOMPLETE"
    save()
    settings=[
        ("archive_settings",2800,150,1,3,2,"mead2020"),
        ("act_resolution",4000,1250,4,1,5,"mead2020"),
        ("refined",5000,1500,5,2,8,"mead2020"),
        ("act_hmcode_sensitivity",5000,1500,5,2,8,"mead2016"),
    ]
    for s in settings:
        for name,m in FROZEN["models"].items():
            y,r=rebuild(m,s,ell,W,table)
            r["chi2_ACT"]=chi(y)
            results[name][s[0]]=r
            save()
            print(name,s[0],r["chi2_ACT"],flush=True)
            if s[0]=="archive_settings":
                assert abs(r["chi2_ACT"]-m["chi2_ACT"])<.05
                assert np.linalg.norm(whiten(y-np.asarray(m["ACT_bandpowers"])))<.05
                assert abs(r["rdrag"]-m["rdrag"])<.001
            if s[0]=="refined":
                prev=results[name]["act_resolution"]
                assert abs(r["chi2_ACT"]-prev["chi2_ACT"])<.2
                assert np.linalg.norm(whiten(y-np.asarray(prev["ACT_bandpowers"])))<.1
        if s[0]=="refined":
            assert abs(delta("refined","chi2_ACT")-delta("act_resolution","chi2_ACT"))<.2
    receipt["ACT_rebuild"]="PASS_BOUNDED_REFINEMENT"
    receipt["delta_ACT"]={s[0]:delta(s[0],"chi2_ACT") for s in settings}
    receipt["status"]="COMPUTATION_PASS_SCOPED"
    save()

if __name__=="__main__":
    main()
