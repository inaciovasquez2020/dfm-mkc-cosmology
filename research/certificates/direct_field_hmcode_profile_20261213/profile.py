"""Local nonlinear joint profile: common tau and calibration, fixed scalar mass."""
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
LOW=np.array([63.,.13,.020,2.85,.92,.040,.990,0.])
HIGH=np.array([75.,.15,.025,3.20,1.01,.080,1.010,.35])
M=2.;ASTART=1e-14
names=["Href","omega_m_h2","omega_b_h2","ln10As","ns","tau","A_planck","fraction"]
EVALS=0;MAX_EVALS=250;BEGIN=time.monotonic()
# Planck native low multipoles and reconstruction likelihoods.
import zipfile
from scipy.interpolate import InterpolatedUnivariateSpline
here=Path(__file__).resolve().parent
parent=json.loads((here/"parent_receipt.json").read_text())
require(parent["status"]=="COMPUTATION_PASS_FROZEN_HMCODE_SENSITIVITY","parent status")
inputs=out/"inputs";inputs.mkdir()
source={}
def download(url,n):
 with urllib.request.urlopen(url,timeout=40) as r: b=r.read(n+1)
 require(len(b)==n,"data byte count")
 return b
def release(name,size,required):
 url="https://github.com/CobayaSampler/planck_native_data/releases/download/v1/"+name
 b=download(url,size);require(hashlib.sha256(b).hexdigest()==parent["data_sources"][name]["sha256"],"parent release digest");source[name]={"url":url,"size":size,"sha256":hashlib.sha256(b).hexdigest(),"upstream_digest":"NOT_PUBLISHED"}
 with zipfile.ZipFile(io.BytesIO(b)) as zf:
  require(zf.testzip() is None,"release CRC")
  ans={}
  for f in required:
   keys=[k for k in zf.namelist() if Path(k).name==f]
   require(len(keys)==1,"release member "+f)
   info=zf.getinfo(keys[0]);require(info.file_size<20_000_000,"member cap")
   raw=zf.read(keys[0]);ans[f]=np.loadtxt(io.BytesIO(raw));(inputs/f).write_bytes(raw)
 return ans
E=release("planck_2018_lowE.zip",841455,["prob_table.txt"])["prob_table.txt"]
require(E.shape==(3000,28) and not np.isnan(E).any(),"SimAll table")
Emax=np.max(E,axis=0);require(np.isfinite(Emax).all(),"SimAll maximum")
T=release("planck_2018_lowT.zip",5523441,["cov.txt","mu.txt","mu_sigma.txt","cl2x_1.txt","cl2x_2.txt"])
TC=T["cov.txt"][:28,:28];TL=np.linalg.cholesky(TC);TM=T["mu.txt"][:28];TS=T["mu_sigma.txt"][:28]
TX=T["cl2x_1.txt"][:,:28];TY=T["cl2x_2.txt"][:,:28]
require(TX.shape==TY.shape==(1000,28),"Gibbs spline shape")
spl=[];dspl=[];limits=[]
for i in range(28):
 lo=0;hi=999
 while abs(TY[lo,i]+5)<1e-4:lo+=1
 while abs(TY[hi,i]-5)<1e-4:hi-=1
 limits.append((TX[lo+2,i],TX[hi-2,i]))
 sp=InterpolatedUnivariateSpline(TX[:,i],TY[:,i]);spl.append(sp);dspl.append(sp.derivative())
limits=np.asarray(limits)
def gibbs_logl(theory):
 require(np.all(theory>=limits[:,0]) and np.all(theory<=limits[:,1]),"Gibbs range")
 x=np.array([s(v) for s,v in zip(spl,theory)]);der=np.array([s(v) for s,v in zip(dspl,theory)])
 require(np.all(der>0),"Gibbs Jacobian")
 r=x-TM;v=solve_triangular(TL,r,lower=True)
 return float(np.log(der).sum()-.5*(v@v))
offset=gibbs_logl(TS)
stem="lensing/2018/smicadx12_Dec5_ftl_mv2_ndclpp_p_teb_consext8"
pin="621f4c5db33b08f4d28527e3459a922476f49618"
files={}
for row in json.loads((here/"lensing_manifest.json").read_text()):
 path=row["path"];url="https://raw.githubusercontent.com/CobayaSampler/planck_supp_data_and_covmats/"+pin+"/"+path
 raw=download(url,row["size"]);require(hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==row["sha"],"lensing blob "+path)
 files[path]=raw; dest=inputs/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
def arr(suffix):return np.loadtxt(io.BytesIO(files[stem+suffix]))
cfg=files[stem+".dataset"].decode();require("nbins= 9" in cfg and "linear_correction_bin_window_in_order = TT EE TE PP" in cfg and "cl_lmax = 2500" in cfg,"dataset contract")
bands=arr("_bandpowers.dat");covl=arr("_cov.dat");fid=arr("_lensing_fiducial_correction.dat")[:,1]
require(bands.shape==(9,7) and covl.shape==(9,9) and fid.shape==(9,),"lensing schema")
LL=np.linalg.cholesky(covl);W=[];D=[]
for i in range(1,10):
 w=arr("_window/window%d.dat"%i);delta=arr("_lens_delta_window/window%d.dat"%i)
 require(w.shape[1]==2 and delta.shape[1]==5,"window schema")
 require(np.all(delta[delta[:,0]<2,1:]==0) and np.all(delta[delta[:,0]>2500,1:]==0),"window support")
 W.append(w);D.append(delta[(delta[:,0]>=2)&(delta[:,0]<=2500)])
def additional(cls,pp):
 idx=(cls[2:30,1]/.0001).astype(int)
 require(np.all(idx>=0) and np.all(idx<3000),"SimAll domain")
 cols=np.arange(28);u=cls[2:30,1]/.0001
 require(np.all(idx<2999),"SimAll interpolation domain")
 exact=E[idx,cols];interp=exact+(u-idx)*(E[idx+1,cols]-exact)
 require(np.isfinite(interp).all() and np.isfinite(exact).all(),"SimAll finite")
 lowE=-2*float(exact.sum());lowE_interp=-2*float(interp.sum())
 eres=np.sqrt(np.maximum(0.,2*(Emax-interp)))
 lowT=-2*(gibbs_logl(cls[2:30,0])-offset)
 # CAMB default PP is [L(L+1)]^2 C_L^phiphi/(2pi), and CMB D_L in microK^2.
 require(len(pp)>=2501 and np.isfinite(pp).all() and np.all(pp[2:2501]>0),"PP spectrum")
 th=np.column_stack([cls[:2501,0],cls[:2501,1],cls[:2501,3],pp[:2501]])
 base=np.array([w[:,1]@pp[w[:,0].astype(int)] for w in W])
 corr=np.array([np.sum(v[:,1:]*th[v[:,0].astype(int)]) for v in D])-fid
 predicted=base+corr;r=predicted-bands[:,4];wr=solve_triangular(LL,r,lower=True);chi=float(wr@wr)
 require(abs(chi-float(r@np.linalg.solve(covl,r)))<1e-8,"lensing quadratic check")
 require(lowT+100>0,"lowT residual shift")
 return {"lowE":lowE,"lowE_interp":lowE_interp,"lowT":lowT,"lensing":chi,"lensing_bandpowers":predicted.tolist(),"lensing_base":base.tolist(),"lensing_correction":corr.tolist()},np.concatenate([eres,[math.sqrt(lowT+100)],wr])
def evaluate(q,acc,nt,save=None,nonlinear=True):
 global EVALS
 EVALS+=1;require(EVALS<=MAX_EVALS and time.monotonic()-BEGIN<850,"resource guard: INCOMPLETE")
 href,wm,wb,lnAs,ns,tau,cal,f=map(float,q)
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
 p.set_cosmology(H0=h0,ombh2=wb,omch2=wm-wb,omk=0,mnu=0,num_massive_neutrinos=0,nnu=3.044,TCMB=2.7255,tau=tau,YHe=.2454)
 p.InitPower.set_params(As=math.exp(lnAs)*1e-10,ns=ns)
 if f>0:
  de=DFMQuadratic();de.href_mpc=href/rb.C;de.mass_ratio=M;de.vac_ref=V;de.initial_phi=X;de.n_table=nt;de.astart=ASTART;p.DarkEnergy=de
 p.set_for_lmax(2800,lens_potential_accuracy=1)
 p.set_matter_power(redshifts=[0],kmax=2)
 p.NonLinearModel.set_params(halofit_version="mead2020")
 p.NonLinear=camb.model.NonLinear_lens if nonlinear else camb.model.NonLinear_none
 require(p.NonLinearModel.get_halofit_version()=="mead2020","HMcode version")
 p.set_accuracy(AccuracyBoost=acc,lAccuracyBoost=acc,lSampleBoost=acc)
 d=camb.get_results(p)
 err=0.
 if f>0:
  zz=np.geomspace(1e-5,1e5,150);hh,rho,w=physical(1/(1+zz));raw,ww=d.get_dark_energy_rho_w(1/(1+zz));raw0,_=d.get_dark_energy_rho_w(1.)
  err=max(float(np.max(np.abs(d.hubble_parameter(zz)/hh-1))),float(np.max(np.abs(raw/raw0/(rho/physical(1.)[1])-1))),float(np.max(np.abs(ww-w))),abs(raw0/(physical(1.)[1]*(href/rb.C)**2)-1))
  require(err<1e-7,"physical closure")
 cls=d.get_lensed_scalar_cls(lmax=2508,CMB_unit="muK")
 require(cls.shape==(2509,4) and np.isfinite(cls).all() and np.all(cls[2:,:2]>0),"spectra")
 like.calPlanck=cal
 planck=-2*float(like.loglike(cls[2:,0],cls[2:,3],cls[2:,1],2))
 ell=np.arange(2,2509);cl=cls[2:,:]/(ell*(ell+1)/(2*np.pi))[:,None]
 bins=[]
 for col,count in [(0,215),(3,199),(1,199)]:
  for i in range(count):
   l,r=int(like.blmin[i]),int(like.blmax[i]);bins.append(float(cl[l+28:r+29,col]@like.bin_w[l:r+1]))
 residual=like.X_data-np.array(bins)/cal**2;pr=PL.T@residual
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
 pp=d.get_lens_potential_cls(lmax=2508)[:,0]
 rec["nonlinear"]=bool(nonlinear);rec["effective_CPL"]=[rec["w0"],-1.-rec["w0"]]
 extra,er=additional(cls/cal**2,pp);rec.update(extra);rec["extended_sum"]=rec["sum"]+rec["lowE"]+rec["lowT"]+rec["lensing"]
 calprior=((cal-1)/.0025)**2
 rec["calibration_prior"]=calprior;rec["objective_exact"]=rec["extended_sum"]+calprior
 rec["objective_interp"]=rec["objective_exact"]-rec["lowE"]+rec["lowE_interp"]
 res=np.concatenate([res,er,[(cal-1)/.0025]])
 require(abs(float(res@res)-(rec["objective_interp"]+2*float(Emax.sum())+100))<1e-6,"extended residual norm")
 require(math.isfinite(rec["extended_sum"]),"extended score")
 if save:np.savez_compressed(out/(save+"_lensing.npz"),pp=pp,cls=cls,calibrated_cls=cls/cal**2,A_planck=cal)
 with (out/"evaluations.jsonl").open("a") as log:log.write(json.dumps({"index":EVALS,**rec},sort_keys=True)+"\n")
 if save:
  np.savez_compressed(out/(save+".npz"),cls=cls,residual=res)
  print("VALIDATED_POINT "+json.dumps({"label":save,**rec},sort_keys=True),flush=True)
 return res,rec,cls
# Optimizer uses linearly interpolated SimAll log probabilities only for its smooth
# local search. Exact native floor-index table scores are always retained and used
# for final reporting. No inference of an exact-table global or local optimum.
def unpack(x,n):
 q=LOW.copy();q[:n]+=x*(HIGH[:n]-LOW[:n]);return q
def fit(label,n,seed):
 cache={};calls_before=EVALS
 def fun(x):
  key=tuple(map(float,x))
  if key not in cache:cache[key]=evaluate(unpack(x,n),1.5,12001)[:2]
  return cache[key][0]
 def jac(x):
  r=fun(x);cols=[]
  for i in range(n):
   h=.004 if x[i]<=.996 else -.004
   y=x.copy();y[i]+=h;cols.append((fun(y)-r)/h)
  return np.stack(cols,axis=1)
 x=np.clip((seed[:n]-LOW[:n])/(HIGH[:n]-LOW[:n]),0,1)
 sol=least_squares(fun,x,jac=jac,bounds=(np.zeros(n),np.ones(n)),method="trf",max_nfev=14,ftol=3e-5,xtol=2e-4,gtol=.05)
 q=unpack(sol.x,n);r=fun(sol.x);key=tuple(map(float,sol.x))
 rr={"label":label,"success":bool(sol.success),"status":int(sol.status),"message":str(sol.message),"nfev":int(sol.nfev),"njev":int(sol.njev),"actual_evaluations":EVALS-calls_before,"optimality":float(sol.optimality),"active_mask":sol.active_mask.tolist(),"returned":cache[key][1],"best_evaluated_interp":min(cache.values(),key=lambda t:t[1]["objective_interp"])[1],"best_evaluated_exact":min(cache.values(),key=lambda t:t[1]["objective_exact"])[1]}
 print("FIT_RESULT "+json.dumps(rr,sort_keys=True),flush=True)
 return q,rr
def seed(label):
 p=parent["models"][label]["hmcode_accuracy3"]["parameters"].copy();p.update(tau=.0544,A_planck=1.)
 return np.array([p[k] for k in names])
results={}
for label,n in (("lcdm",7),("scalar_fixed_mass",8)):
 qold=seed(label);old=parent["models"][label]["hmcode_accuracy3"]
 _,control,_=evaluate(qold,3,24001,label+"_parent")
 for k in ("plik","SN","BAO","lowE","lowT","lensing","extended_sum"):
  require(abs(control[k]-old[k])<.1,"parent replay "+k)
 q,rr=fit(label,n,qold)
 _,lo,c0=evaluate(q,2,12001,label+"_fit_accuracy2")
 _,hi,c1=evaluate(q,3,24001,label+"_fit_accuracy3")
 conv=max(float(np.max(np.abs(c1[30:,j]/c0[30:,j]-1))) for j in (0,1))
 change=max(abs(hi[k]-lo[k]) for k in ("lowE","lowT","lensing"))
 require(conv<.01 and abs(hi["plik"]-lo["plik"])<2 and change<.5,"nonlinear refinement")
 results[label]={"parent":control,"fit":rr,"accuracy2":lo,"accuracy3":hi,"TT_EE_max":conv,"extra_max_delta":change,"exact_improvement_over_parent":control["objective_exact"]-hi["objective_exact"],"interp_minus_exact":hi["objective_interp"]-hi["objective_exact"]}
a,b=[results[k]["accuracy3"] for k in ("scalar_fixed_mass","lcdm")]
status="COMPUTATION_PASS_BOUNDED_NONLINEAR_PROFILE" if all(x["fit"]["success"] for x in results.values()) else "INCOMPLETE_OPTIMIZER_LIMIT"
rec={"status":status,"models":results,"evaluations":EVALS,"scalar_minus_lcdm":{k:a[k]-b[k] for k in ("plik","lowE","lowT","lensing","SN","BAO","extended_sum","calibration_prior","objective_exact","objective_interp","S8")},"data_sources":source,"bounds":dict(zip(names,zip(LOW.tolist(),HIGH.tolist()))),"prescription":"HMcode2020 with early-time-matched effective CPL","calibration_prior":{"mean":1.,"sigma":.0025,"source":"Cobaya planck_calib.yaml at b76b6fed2a6c8c5594c6f92d5058bef10079746a"},"fixed_mass_ratio":M,"lowE_search":"LINEAR_INTERPOLATION_LOGP","lowE_report":"EXACT_NATIVE_FLOOR_TABLE","global_optimum":"NOT_ESTABLISHED","exact_objective_stationarity":"NOT_ESTABLISHED","official_clik_crosscheck":"NOT_RUN","DES_Y6":"NOT_USED"}
(out/"receipt.json").write_text(json.dumps(rec,indent=2)+"\n")
print("AUDIT_RESULT "+json.dumps(rec,sort_keys=True),flush=True)
require(status.startswith("COMPUTATION_PASS"),status)
