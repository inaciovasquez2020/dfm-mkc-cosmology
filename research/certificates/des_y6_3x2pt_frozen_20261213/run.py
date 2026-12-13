"""Pinned official DES Y6 3x2pt pipeline; frozen cosmologies, common nuisance starts."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parent
PARENT=ROOT.parent/"dfm_frozen_observations_20261213"
sys.path.insert(0,str(PARENT))
from verify import FROZEN, background

PIN="a51c641cbd028f6d71629bd4072d2d0f6c6901c7"
FILES={
    "examples/desy6/desy6-3x2pt.ini":"4a4278b68122648179381c3d528c3ae8a7aa5554",
    "examples/desy6/desy6-3x2pt-values.ini":"abd4692df082c76a061ba10250b7e16a8f4dd3d6",
    "examples/desy6/desy6-3x2pt-priors.ini":"46145b22515c07e2d7b4f4df5e257fda1e97d4c8",
    "examples/desy6/desy6-3x2pt-scale-cuts.ini":"7cdbd09c44aa442187d2db9343ceea64954f50bf",
    "likelihood/des-y6/3x2pt/3x2pt_2025-07-28-20h_UNBLINDED_wmask_nob2.fits":"d23da5a36931cb01ab986af6d0b12d640bbfdd89",
    "likelihood/des-y6/3x2pt/U_lens_sompzwz.npz":"661b66199a34b2178ba763a6722abc9bf2f587d0",
    "likelihood/des-y6/3x2pt/U_source_v3d1.npz":"5f152d19083a63d44de5a8f3c994af9a5fcf368d",
    "likelihood/des-y6/3x2pt/covmat_multigauss.asc":"d59edd01995f297503b79c0c5ba497f1aaae3ee1",
    "likelihood/des-y6/3x2pt/mean_multigauss.asc":"6c553e482ce02c10b254ec8e81d332b12790e106",
    "boltzmann/camb/camb_interface.py":"64c71915b517221291c0b22f353092ec78e7fed3",
    "likelihood/2pt/2pt_point_mass/2pt_point_mass.py":"8821bbb8306470ea1ebdb151de81815a103a3e5c",
}
CONFIG="examples/desy6/desy6-3x2pt.ini"
VALUES="examples/desy6/desy6-3x2pt-values.ini"
INTERFACE="boltzmann/camb/camb_interface.py"
FITS="likelihood/des-y6/3x2pt/3x2pt_2025-07-28-20h_UNBLINDED_wmask_nob2.fits"

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

def blob(p):
    b=Path(p).read_bytes()
    return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()

def audit(out):
    from astropy.io import fits
    assert git("rev-parse","HEAD")==PIN
    assert not git("status","--porcelain","--untracked-files=no")
    report={"source_commit":PIN,"files":{}}
    for p,sha in FILES.items():
        assert blob(p)==sha,p
        b=Path(p).read_bytes()
        report["files"][p]={"git_blob":sha,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b)}
    with fits.open(FITS,memmap=True) as f:
        f.verify("exception")
        cov=np.array(f["COVMAT"].data,dtype=float)
        assert cov.ndim==2 and cov.shape[0]==cov.shape[1] and 0<cov.shape[0]<=3000
        assert np.isfinite(cov).all() and np.all(np.diag(cov)>0)
        assert np.allclose(cov,cov.T,rtol=1e-10,atol=1e-25)
        corr=cov/np.sqrt(np.outer(np.diag(cov),np.diag(cov)))
        np.linalg.cholesky(corr)
        counts={}
        for name in ("xip","xim","gammat","wtheta"):
            data=f[name].data
            assert len(data)>0 and np.isfinite(data["VALUE"]).all()
            counts[name]=len(data)
        report.update(covariance_shape=list(cov.shape),raw_counts=counts,
                      hdu_names=[h.name for h in f],covariance_positive_definite=True,
                      covariance_order_header={k:f["COVMAT"].header[k] for k in f["COVMAT"].header if k.startswith(("NAME_","STRT_"))})
    report["status"]="AUTHENTIC_INPUT_AUDIT_PASS"
    (out/"inputs.json").write_text(json.dumps(report,indent=2)+"\n")
    print("DES_AUTHENTIC_INPUT_AUDIT_PASS",report["covariance_shape"],counts,flush=True)

def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def patch_interface(out):
    p=Path(INTERFACE)
    assert blob(p)==FILES[INTERFACE]
    original=p.read_text()
    old="def extract_dark_energy_params(block, config, more_config):\n"
    new=old+"""    # Restricted archived quadratic scalar branch; leave standard pipeline unchanged.
    if block.has_value("dfm_archive", "fraction") and block["dfm_archive", "fraction"] > 0:
        de = camb.dark_energy.DFMQuadratic()
        de.href_mpc = block["dfm_archive", "href"] / C_KMS
        de.mass_ratio = 2.0
        de.vac_ref = block["dfm_archive", "vac_ref"]
        de.initial_phi = block["dfm_archive", "initial_phi"]
        de.n_table = 24001
        de.astart = 1e-14
        return de
"""
    fixed=replace_once(original,old,new)
    old2="        p = extract_camb_params(block, config, more_config)\n"
    new2=old2+"""        if block.has_value("dfm_archive", "fraction"):
            active = isinstance(p.DarkEnergy, camb.dark_energy.DFMQuadratic)
            assert active == (block["dfm_archive", "fraction"] > 0)
            block["dfm_archive", "active"] = int(active)
"""
    fixed=replace_once(fixed,old2,new2)
    assert fixed.replace(new2,old2).replace(new,old)==original
    p.write_text(fixed)
    (out/"interface.diff").write_text(git("diff","--",INTERFACE)+"\n")
    subprocess.run(["git","diff","--check"],check=True)
    print("DIRECT_FIELD_INTERFACE_PATCH_PASS",flush=True)

def make_config(mode,out):
    ini=Path(CONFIG).read_text()
    ini=replace_once(ini,"[pipeline]\n","[pipeline]\nlikelihoods = 2pt\n")
    if mode!="official":
        frozen=FROZEN["models"][mode]
        q=frozen["parameters"]
        H0,DM,V,X,*_=background(q,"DOP853")
        assert abs(H0-frozen["H0"])<1e-6
        v=Path(VALUES).read_text()
        newvals={"omega_m":q["omega_m_h2"]/(H0/100)**2,
                 "h0":H0/100,"omega_b":q["omega_b_h2"]/(H0/100)**2,
                 "n_s":q["ns"],"a_s_1e9":math.exp(q["ln10As"])/10,
                 "tau":q["tau"],"yhe":.2454,"num_massive_neutrinos":0,"mnu":0}
        head,sep,rest=v.partition("[bias_lens]")
        assert sep
        for key,value in newvals.items():
            pat=r"(?m)^"+re.escape(key)+r"\s*=.*$"
            head,count=re.subn(pat,key+" = "+repr(value),head)
            assert count==1,key
        v=head+sep+rest
        v+="\n[dfm_archive]\nfraction = "+repr(q["fraction"])+"\nhref = "+repr(q["Href"])+"\nvac_ref = "+repr(V)+"\ninitial_phi = "+repr(X)+"\n"
        target=out/(mode+"-values.ini")
        target.write_text(v)
        ini=replace_once(ini,"values = "+VALUES,"values = "+str(target))
        # Preserve archived helium instead of letting BBN consistency overwrite it.
        ini=replace_once(ini,"modules =  consistency bbn_consistency","modules =  consistency")
    target=out/(mode+".ini")
    target.write_text(ini)
    return target

def run_point(mode,out):
    import camb
    from cosmosis.runtime.pipeline import LikelihoodPipeline
    assert camb.__version__=="1.6.5"
    assert "upstream-camb" in str(Path(camb.__file__).resolve())
    assert hasattr(camb.dark_energy,"DFMQuadratic")
    start=time.monotonic()
    ini=make_config(mode,out)
    pipe=LikelihoodPipeline(str(ini))
    p=pipe.start_vector()
    like,_,b=pipe.likelihood(p,return_data=True)
    assert b is not None and math.isfinite(like)
    d="data_vector"
    theory=np.asarray(b[d,"2pt_theory"])
    observed=np.asarray(b[d,"2pt_data"])
    inv=np.asarray(b[d,"2pt_inverse_covariance"])
    N=int(b[d,"2pt_N"])
    assert 0<N<=3000 and theory.shape==observed.shape==(N,) and inv.shape==(N,N)
    assert np.isfinite(theory).all() and np.isfinite(observed).all() and np.isfinite(inv).all()
    residual=theory-observed
    chi2=float(b[d,"2pt_CHI2"])
    logdet=float(b[d,"2pt_LOG_DET"])
    norm=float(b[d,"2pt_NORM"])
    assert abs(float(residual@inv@residual)-chi2)<1e-7*(1+abs(chi2))
    assert abs(norm+.5*logdet)<1e-8 and abs(-2*like-chi2-logdet)<1e-7*(1+abs(chi2)+abs(logdet))
    rec={"model":mode,"n":N,"chi2":chi2,"logdet":logdet,"minus2loglike":-2*like,
         "h0":float(b["cosmological_parameters","h0"]),
         "sigma8":float(b["cosmological_parameters","sigma_8"]),
         "omega_m":float(b["cosmological_parameters","omega_m"]),
         "rdrag":float(b["distances","rdrag"]),
         "elapsed_seconds":time.monotonic()-start}
    if mode!="official":
        m=FROZEN["models"][mode]
        assert b["dfm_archive","active"]==int(m["parameters"]["fraction"]>0)
        assert abs(rec["h0"]*100-m["H0"])<1e-6
        assert abs(rec["rdrag"]-m["rdrag"])<.02
        z=np.asarray(b["distances","z"])
        dm=np.asarray(b["distances","d_m"])
        assert np.all(np.diff(z)>0)
        assert abs(np.interp(.851,z,dm)/m["DM_DES"]-1)<1e-4
        assert abs(float(b["cosmological_parameters","a_s"])/(math.exp(m["parameters"]["ln10As"])*1e-10)-1)<1e-10
    np.savez_compressed(out/(mode+".npz"),data=observed,theory=theory,precision=inv)
    (out/(mode+".json")).write_text(json.dumps(rec,indent=2)+"\n")
    print("DES_3X2PT_POINT_PASS",json.dumps(rec,sort_keys=True),flush=True)

def summarize(out):
    labels=("official","lcdm","scalar_fixed_mass")
    r={k:json.loads((out/(k+".json")).read_text()) for k in labels}
    with np.load(out/"lcdm.npz",allow_pickle=False) as a,np.load(out/"scalar_fixed_mass.npz",allow_pickle=False) as b:
        assert np.array_equal(a["data"],b["data"])
        assert r["lcdm"]["n"]==r["scalar_fixed_mass"]["n"]==r["official"]["n"]
    delta={k:r["scalar_fixed_mass"][k]-r["lcdm"][k] for k in ("chi2","logdet","minus2loglike")}
    assert abs(delta["minus2loglike"]-delta["chi2"]-delta["logdet"])<1e-7
    result={"status":"COMPUTATION_PASS_FIXED_NUISANCE_STANDARD_DES_PIPELINE",
            "models":r,"delta_scalar_minus_lcdm":delta,
            "nuisance_profile":"NOT_RUN","model_independent_likelihood":"NOT_RUN",
            "joint_posterior":"NOT_RUN","physical_nonlinear_validation":"OPEN"}
    (out/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print("DES_3X2PT_FIXED_POINT_COMPARISON_PASS",json.dumps(delta),flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=["audit","patch","official","lcdm","scalar_fixed_mass","summarize"])
    ap.add_argument("--library",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    os.chdir(a.library.resolve())
    if a.mode=="audit": audit(out)
    elif a.mode=="patch": patch_interface(out)
    elif a.mode=="summarize": summarize(out)
    else: run_point(a.mode,out)
