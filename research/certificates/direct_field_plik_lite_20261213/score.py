"""Frozen direct field vs LCDM: actual Plik-lite high-l, SN/BAO. No fit."""
import hashlib,io,json,math,sys,urllib.request
from pathlib import Path
import numpy as np
from scipy.linalg import solve_triangular
import camb
from camb.dark_energy import DFMQuadratic
repo=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(sys.argv[1])))
import run_bridge as rb
sys.path.insert(0,str(Path(sys.argv[2])))
from planck_lite_py import PlanckLitePy
sys.path.insert(0,str(repo/"research/certificates/dovekie_source_audit_20261208"))
from verify import fetch,require
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=False)
data=Path(sys.argv[2])/"data"
like=PlanckLitePy(data_directory=str(data),year=2018,spectra="TTTEEE",use_low_ell_bins=False)
ls,tt,te,ee=np.loadtxt(data/"Dl_planck2015fit.dat",unpack=True)
test=float(like.loglike(tt,te,ee,int(ls[0])))
require(abs(test+291.33481235418026)<1e-8,"Plik-lite known reference")
print("PLIK_REFERENCE "+str(test),flush=True)
hd=fetch("DES-Dovekie_HD.csv"); packed=fetch("STAT+SYS.npz")
header=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("VARNAMES:")]
rows=[l.split()[1:] for l in hd.decode().splitlines() if l.startswith("SN:")]
n=len(rows);require(len(header)==1 and n==1820 and all(len(r)==len(header[0]) for r in rows),"SN schema")
z,zh,mu=[np.array([float(r[header[0].index(k)]) for r in rows]) for k in ("zHD","zHEL","MU")]
with np.load(io.BytesIO(packed),allow_pickle=False) as d:
 require(int(d[d.files[0]][0])==n,"SN size");u=d[d.files[1]]
require(u.shape==(n*(n+1)//2,) and np.isfinite(u).all(),"SN precision")
P=np.zeros((n,n));P[np.triu_indices(n)]=u;P+=np.triu(P,1).T
L=np.linalg.cholesky(P);v=P@np.ones(n);den=float(np.sum(v));require(den>0,"SN offset")
br=[]
for key,n,sha in [("mean",472,"8aff444fdb42c0946342aa0011ab287eda097c4c"),("cov",2547,"fd8e5697ab61379b07b52efb781ea6713417a4d9")]:
 url="https://raw.githubusercontent.com/CobayaSampler/bao_data/bb0c1c9009dc76d1391300e169e8df38fd1096db/desi_bao_dr2/desi_gaussian_bao_ALL_GCcomb_"+key+".txt"
 with urllib.request.urlopen(url,timeout=25) as q:b=q.read(n+1)
 require(len(b)==n and hashlib.sha1(("blob "+str(n)+"\0").encode()+b).hexdigest()==sha,"BAO blob")
 br.append(b)
rows=[l.split() for l in br[0].decode().splitlines() if l.strip() and not l.startswith("#")]
labels=[(float(r[0]),r[2]) for r in rows]
expected=[(.295,"DV_over_rs")]+[(z,t) for z in (.51,.706,.934,1.321,1.484) for t in ("DM_over_rs","DH_over_rs")]+[(2.33,"DH_over_rs"),(2.33,"DM_over_rs")]
require(labels==expected,"BAO order")
cov=np.loadtxt(io.BytesIO(br[1]));require(cov.shape==(13,13) and np.array_equal(cov,cov.T),"BAO cov")
B=np.linalg.cholesky(cov);y=solve_triangular(B,[float(r[1]) for r in rows],lower=True)
probe=camb.get_background(rb.params(rb.LCDM_H,rb.LCDM_WM))
orad=(float(probe.get_Omega("photon",0))+float(probe.get_Omega("neutrino",0)))*(rb.LCDM_H/rb.H)**2
require(abs(orad/rb.q["or_ref"]-1)<1e-3,"radiation")
def run(kind,nt,accuracy,astart):
 ref=rb.background(orad,astart)
 scalar_h=float(ref(1.)[0]);h0=rb.LCDM_H if kind=="lcdm" else scalar_h
 wm=rb.LCDM_WM if kind=="lcdm" else rb.WM
 p=rb.params(h0,wm)
 if kind=="scalar":
  de=DFMQuadratic();de.href_mpc=rb.H/rb.C;de.mass_ratio=rb.M;de.vac_ref=rb.V;de.initial_phi=rb.X;de.n_table=nt;de.astart=astart;p.DarkEnergy=de
 p.set_for_lmax(2800,lens_potential_accuracy=1)
 p.set_matter_power(redshifts=[20,0],kmax=2)
 p.NonLinear=camb.model.NonLinear_none;p.set_accuracy(AccuracyBoost=accuracy,lAccuracyBoost=accuracy,lSampleBoost=accuracy)
 d=camb.get_results(p)
 if kind=="scalar":
  zz=np.geomspace(1e-5,1e5,400);hh,rho,w=ref(1/(1+zz));raw,ww=d.get_dark_energy_rho_w(1/(1+zz));raw0,_=d.get_dark_energy_rho_w(1.)
  err=max(float(np.max(np.abs(d.hubble_parameter(zz)/hh-1))),float(np.max(np.abs(raw/raw0/(rho/ref(1.)[1])-1))),float(np.max(np.abs(ww-w))),abs(raw0/(ref(1.)[1]*(rb.H/rb.C)**2)-1))
  require(err<1e-7,"physical closure")
 else:err=0.
 cls=d.get_lensed_scalar_cls(lmax=2508,CMB_unit="muK")
 require(cls.shape==(2509,4) and np.isfinite(cls).all() and np.all(cls[2:,:2]>0),"full Plik ell range")
 planck=-2*float(like.loglike(cls[2:,0],cls[2:,3],cls[2:,1],2))
 # Independent quadratic check from direct band-vector construction.
 ell=np.arange(2,2509);cl=cls[2:,:]/(ell*(ell+1)/(2*np.pi))[:,None]
 bins=[]
 for col,count in [(0,215),(3,199),(1,199)]:
  for i in range(count):
   l,r=int(like.blmin[i]),int(like.blmax[i]);bins.append(float(cl[l+28:r+29,col]@like.bin_w[l:r+1]))
 residual=like.X_data-np.array(bins)
 independent=float(residual@like.fisher@residual)
 require(abs(independent-planck)<1e-7,"independent band score")
 ds=5*np.log10((1+zh)*d.comoving_radial_distance(z))+25-mu
 rr=ds-v@ds/den;sn=float(rr@P@rr);require(abs(sn-np.sum((L.T@rr)**2))<1e-6,"SN norm")
 rd=d.get_derived_params()["rdrag"];x=[]
 for zz,t in labels:
  dm=d.comoving_radial_distance(zz);dh=rb.C/d.hubble_parameter(zz)
  x.append({"DM_over_rs":dm,"DH_over_rs":dh,"DV_over_rs":(zz*dm*dm*dh)**(1/3)}[t]/rd)
 x=solve_triangular(B,x,lower=True);bao=float(np.sum((x-y)**2));A=float(x@y/(x@x));require(A>0,"BAO amplitude")
 sigma=float(d.get_sigma8()[-1]);om=wm/(h0/100)**2
 rec={"kind":kind,"accuracy":accuracy,"H0":h0,"omega_m_h2":wm,"omega_m":om,"S8":sigma*math.sqrt(om/.3),"sigma8":sigma,"thetastar":float(d.get_derived_params()["thetastar"]),"rdrag":float(rd),"physical_error":err,"plik_highl_TTTEEE":planck,"SN":sn,"BAO_absolute":bao,"BAO_profiled":float(np.sum((A*x-y)**2)),"diagnostic_sum":planck+sn+bao}
 require(all(math.isfinite(v) for v in rec.values() if isinstance(v,(int,float))),"finite scores")
 np.savez_compressed(out/f"{kind}_{nt}.npz",cls=cls)
 print("MODEL_RESULT "+json.dumps(rec,sort_keys=True),flush=True)
 return rec,cls
results={}
for kind in ("lcdm","scalar","matched_lcdm"):
 lo,c0=run(kind,6001,1,1e-13);hi,c1=run(kind,12001,1.5,1e-14)
 conv=max(float(np.max(np.abs(c1[30:,j]/c0[30:,j]-1))) for j in (0,1))
 delta=abs(hi["plik_highl_TTTEEE"]-lo["plik_highl_TTTEEE"])
 print("REFINEMENT "+json.dumps({"model":kind,"TT_EE_max":conv,"plik_abs_change":delta}),flush=True)
 require(conv<.01 and delta<2.0,"likelihood refinement")
 results[kind]={"coarse":lo,"fine":hi,"TT_EE_max":conv,"plik_abs_change":delta}
a,b,c=[results[k]["fine"] for k in ("scalar","lcdm","matched_lcdm")]
keys=["plik_highl_TTTEEE","SN","BAO_absolute","diagnostic_sum","S8"]
rec={"status":"COMPUTATION_PASS_FROZEN_HIGH_L_DIAGNOSTIC","planck_reference_loglike":test,"models":results,"scalar_minus_lcdm":{k:a[k]-b[k] for k in keys},"scalar_minus_matched_lcdm":{k:a[k]-c[k] for k in keys},"lensing_likelihood":"NOT_RUN","low_ell_likelihood":"NOT_RUN","optimization":"NOT_RUN","model_selection":"NOT_RUN","calibration_nuisance":1.0}
(out/"receipt.json").write_text(json.dumps(rec,indent=2)+"\n");print("AUDIT_RESULT "+json.dumps(rec,sort_keys=True),flush=True)
