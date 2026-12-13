"""Bounded exploratory nested profile; fixed scalar mass ratio and common tau/YHe."""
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
from scipy.optimize import least_squares
from scipy.integrate import solve_ivp
import time
require(camb.__version__=="1.6.5","CAMB pin")
PL=np.linalg.cholesky((like.fisher+like.fisher.T)/2)
WR=orad*(rb.H/100)**2
LOW=np.array([63.,.13,.020,2.85,.92,0.])
HIGH=np.array([75.,.15,.025,3.20,1.01,.35])
M=2.;ASTART=1e-14
names=["Href","omega_m_h2","omega_b_h2","ln10As","ns","fraction"]
EVALS=0;MAX_EVALS=250;BEGIN=time.monotonic()
def evaluate(q,acc,nt,save=None):
 global EVALS
 EVALS+=1;require(EVALS<=MAX_EVALS and time.monotonic()-BEGIN<850,"resource guard: INCOMPLETE")
 href,wm,wb,lnAs,ns,f=map(float,q)
 require(np.all(q>=LOW-1e-12) and np.all(q<=HIGH+1e-12),"parameter bounds")
 om=wm/(href/100)**2;rad=WR/(href/100)**2
 require(0<wb<wm and om+rad<1,"density domain")
 V=3*(1-om-rad)*(1-f);X=math.sqrt(6*(1-om-rad)*f)/M
 def rhs(N,Y):
  a=math.exp(N);x,j=Y;v=j/a**3;E=math.sqrt(om/a**3+rad/a**4+(.5*v*v+.5*M*M*x*x+V)/3)
  return [v/E,-a**3*M*M*x/E]
 if f>0:
  sol=solve_ivp(rhs,(math.log(ASTART),0),[X,0],method="DOP853",rtol=1e-12,atol=[1e-14,1e-24],max_step=.04,dense_output=True)
  require(sol.success and np.min(sol.y[0])>0,"positive scalar branch")
  def physical(a):
   x,j=sol.sol(np.log(a));v=j/a**3;rho=.5*v*v+.5*M*M*x*x+V
   return href*np.sqrt(om/a**3+rad/a**4+rho/3),rho,-1+v*v/rho
  h0=float(physical(1.)[0])
 else:h0=href
 p=camb.CAMBparams()
 p.set_cosmology(H0=h0,ombh2=wb,omch2=wm-wb,omk=0,mnu=0,num_massive_neutrinos=0,nnu=3.044,TCMB=2.7255,tau=.0544,YHe=.2454)
 p.InitPower.set_params(As=math.exp(lnAs)*1e-10,ns=ns)
 if f>0:
  de=DFMQuadratic();de.href_mpc=href/rb.C;de.mass_ratio=M;de.vac_ref=V;de.initial_phi=X;de.n_table=nt;de.astart=ASTART;p.DarkEnergy=de
 p.set_for_lmax(2800,lens_potential_accuracy=1)
 p.set_matter_power(redshifts=[0],kmax=2)
 p.NonLinear=camb.model.NonLinear_none
 p.set_accuracy(AccuracyBoost=acc,lAccuracyBoost=acc,lSampleBoost=acc)
 d=camb.get_results(p)
 err=0.
 if f>0:
  zz=np.geomspace(1e-5,1e5,150);hh,rho,w=physical(1/(1+zz));raw,ww=d.get_dark_energy_rho_w(1/(1+zz));raw0,_=d.get_dark_energy_rho_w(1.)
  err=max(float(np.max(np.abs(d.hubble_parameter(zz)/hh-1))),float(np.max(np.abs(raw/raw0/(rho/physical(1.)[1])-1))),float(np.max(np.abs(ww-w))),abs(raw0/(physical(1.)[1]*(href/rb.C)**2)-1))
  require(err<1e-7,"physical closure")
 cls=d.get_lensed_scalar_cls(lmax=2508,CMB_unit="muK")
 require(cls.shape==(2509,4) and np.isfinite(cls).all() and np.all(cls[2:,:2]>0),"spectra")
 planck=-2*float(like.loglike(cls[2:,0],cls[2:,3],cls[2:,1],2))
 ell=np.arange(2,2509);cl=cls[2:,:]/(ell*(ell+1)/(2*np.pi))[:,None]
 bins=[]
 for col,count in [(0,215),(3,199),(1,199)]:
  for i in range(count):
   l,r=int(like.blmin[i]),int(like.blmax[i]);bins.append(float(cl[l+28:r+29,col]@like.bin_w[l:r+1]))
 residual=like.X_data-np.array(bins);pr=PL.T@residual
 require(abs(float(pr@pr)-planck)<1e-7,"independent band score")
 ds=5*np.log10((1+zh)*d.comoving_radial_distance(z))+25-mu
 rr=ds-v@ds/den;sr=L.T@rr;sn=float(rr@P@rr);require(abs(sn-float(sr@sr))<1e-6,"SN norm")
 rd=d.get_derived_params()["rdrag"];x=[]
 for zz,t in labels:
  dm=d.comoving_radial_distance(zz);dh=rb.C/d.hubble_parameter(zz)
  x.append({"DM_over_rs":dm,"DH_over_rs":dh,"DV_over_rs":(zz*dm*dm*dh)**(1/3)}[t]/rd)
 br=solve_triangular(B,x,lower=True)-y;bao=float(br@br);res=np.concatenate([pr,sr,br])
 sigma=float(d.get_sigma8()[-1]);om0=wm/(h0/100)**2
 rec={"parameters":dict(zip(names,map(float,q))),"H0":h0,"omega_m":om0,"sigma8":sigma,"S8":sigma*math.sqrt(om0/.3),"w0":float(physical(1.)[2]) if f>0 else -1.,"thetastar":float(d.get_derived_params()["thetastar"]),"rdrag":float(rd),"physical_error":err,"plik":planck,"SN":sn,"BAO":bao,"sum":planck+sn+bao,"accuracy":acc,"nt":nt}
 require(np.isfinite(res).all() and abs(float(res@res)-rec["sum"])<1e-6,"joint norm")
 with (out/"evaluations.jsonl").open("a") as log:log.write(json.dumps({"index":EVALS,**rec},sort_keys=True)+"\n")
 if save:
  np.savez_compressed(out/(save+".npz"),cls=cls,residual=res)
  print("VALIDATED_POINT "+json.dumps({"label":save,**rec},sort_keys=True),flush=True)
 return res,rec,cls
def unpack(x,n):
 q=LOW.copy();q[:n]+=x*(HIGH[:n]-LOW[:n]);return q
def fit(label,n,seed):
 cache={}
 calls_before=EVALS
 def fun(x):
  key=tuple(map(float,x))
  if key not in cache:cache[key]=evaluate(unpack(x,n),1.5,12001)[:2]
  return cache[key][0]
 def jac(x):
  r=fun(x);cols=[]
  for i in range(n):
   h=.004 if x[i]<=.996 else -.004
   y=x.copy();y[i]+=h
   cols.append((fun(y)-r)/h)
  return np.stack(cols,axis=1)
 x=np.clip((seed[:n]-LOW[:n])/(HIGH[:n]-LOW[:n]),0,1)
 sol=least_squares(fun,x,jac=jac,bounds=(np.zeros(n),np.ones(n)),method="trf",max_nfev=16,ftol=3e-5,xtol=2e-4,gtol=.05)
 q=unpack(sol.x,n);key=tuple(map(float,sol.x));r=fun(sol.x)
 best=min(cache.values(),key=lambda t:t[1]["sum"])[1]
 # The objective is deterministic at fixed settings; a derivative probe can be better
 # than the returned iterate. Preserve both, do not silently select after refinement.
 record={"label":label,"success":bool(sol.success),"status":int(sol.status),"message":str(sol.message),"nfev":int(sol.nfev),"njev":int(sol.njev),"actual_evaluations":EVALS-calls_before,"optimality":float(sol.optimality),"active_mask":sol.active_mask.tolist(),"returned":cache[key][1],"best_evaluated":best}
 print("FIT_RESULT "+json.dumps(record,sort_keys=True),flush=True)
 return q,record
seed=np.array([rb.LCDM_H,rb.LCDM_WM,rb.OB,math.log(21),.965,0.])
q0,r0=fit("lcdm",5,seed)
seed1=q0.copy();seed1[0]=min(74.,q0[0]*1.035);seed1[5]=.15
q1,r1=fit("scalar_fixed_mass",6,seed1)
# Include exact nested LCDM endpoint as a candidate; no inference if solver fails.
results={}
for label,q,rr in [("lcdm",q0,r0),("scalar_fixed_mass",q1,r1)]:
 _,lo,c0=evaluate(q,2,12001,label+"_accuracy2")
 _,hi,c1=evaluate(q,3,24001,label+"_accuracy3")
 conv=max(float(np.max(np.abs(c1[30:,j]/c0[30:,j]-1))) for j in (0,1))
 change=abs(hi["plik"]-lo["plik"])
 require(conv<.01 and change<2.,"likelihood refinement")
 results[label]={"fit":rr,"accuracy2":lo,"accuracy3":hi,"TT_EE_max":conv,"plik_abs_change":change}
a,b=[results[k]["accuracy3"] for k in ("scalar_fixed_mass","lcdm")]
delta={k:a[k]-b[k] for k in ("plik","SN","BAO","sum","S8")}
status="COMPUTATION_PASS_BOUNDED_LOCAL_PROFILE" if r0["success"] and r1["success"] else "INCOMPLETE_OPTIMIZER_LIMIT"
rec={"status":status,"evaluations":EVALS,"bounds":dict(zip(names,zip(LOW.tolist(),HIGH.tolist()))),"fixed_mass_ratio":M,"models":results,"scalar_minus_lcdm":delta,"nested_endpoint_sum":b["sum"],"global_optimum":"NOT_ESTABLISHED","tau":.0544,"YHe":.2454,"A_planck":1.,"low_ell":"NOT_RUN","lensing_likelihood":"NOT_RUN","DES_Y6":"NOT_USED","model_selection":"NOT_RUN"}
(out/"receipt.json").write_text(json.dumps(rec,indent=2)+"\n");print("AUDIT_RESULT "+json.dumps(rec,sort_keys=True),flush=True)
require(status.startswith("COMPUTATION_PASS"),status)
