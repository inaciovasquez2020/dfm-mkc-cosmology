"""Bounded local DES Y6 nuisance MAP optimization at each frozen cosmology."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time
import numpy as np
from scipy.optimize import minimize

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"des_y6_3x2pt_frozen_20261213"))
from run import make_config, FROZEN, replace_once

REFERENCE={"lcdm":-14606.6568992022,"scalar_fixed_mass":-14613.60581885223}
SECTIONS={"bias_lens","mag_alpha_lens","shear_calibration_parameters",
          "intrinsic_alignment_parameters","source_photoz_u","lens_photoz_u"}
MAX_EVALS=1500
MAX_SECONDS=3600
class Budget(Exception):
    pass

def execute(model,out):
    from cosmosis.runtime.pipeline import LikelihoodPipeline
    import camb
    assert camb.__version__=="1.6.5" and "upstream-camb" in str(Path(camb.__file__).resolve())
    ini=make_config(model,out)
    ini.write_text(replace_once(ini.read_text(),"[pipeline]\n","[pipeline]\nshortcut = fits_nz\n"))
    pipe=LikelihoodPipeline(str(ini))
    params=pipe.varied_params
    names=[(p.section,p.name) for p in params]
    assert len(names)==40 and set(x[0] for x in names)==SECTIONS and len(set(names))==len(names),names
    lo,hi=np.array([p.limits for p in params],float).T
    assert np.all(hi>lo) and np.isfinite(lo).all() and np.isfinite(hi).all()
    width=hi-lo
    start=np.asarray(pipe.start_vector(),float)
    u0=(start-lo)/width
    prior0=float(pipe.prior(start))
    assert math.isfinite(prior0)
    assert pipe.shortcut_module>0 and pipe.modules[pipe.shortcut_module].name=="fits_nz"
    ref=FROZEN["models"][model]
    ref_score=REFERENCE[model]
    clock=time.monotonic()
    neval=0
    best=None
    history=out/"evaluations.jsonl"
    def physical(u):
        return np.clip(lo+width*np.asarray(u),lo,hi)
    def point(u, cold=False, guard=True):
        nonlocal neval
        if guard and (neval>=MAX_EVALS or time.monotonic()-clock>MAX_SECONDS):
            raise Budget("resource guard: incomplete")
        u=np.asarray(u,float)
        assert u.shape==u0.shape and np.all(u>=-1e-12) and np.all(u<=1+1e-12)
        p=physical(u)
        prev=pipe.shortcut_module
        if cold:
            pipe.shortcut_module=0
        try:
            like,_,b=pipe.likelihood(p,return_data=True)
        finally:
            pipe.shortcut_module=prev
        neval+=1
        assert b is not None and math.isfinite(like)
        prior=float(pipe.prior(p))
        assert math.isfinite(prior)
        d="data_vector"
        obs=np.asarray(b[d,"2pt_data"])
        y=np.asarray(b[d,"2pt_theory"])
        inv=np.asarray(b[d,"2pt_inverse_covariance"])
        assert obs.shape==y.shape==(602,) and inv.shape==(602,602)
        assert np.isfinite(y).all() and np.isfinite(inv).all()
        chi=float(b[d,"2pt_CHI2"])
        ld=float(b[d,"2pt_LOG_DET"])
        assert abs(chi+ld+2*like)<1e-7
        assert abs(float((y-obs)@inv@(y-obs))-chi)<1e-7*(1+abs(chi))
        assert b["dfm_archive","active"]==int(ref["parameters"]["fraction"]>0)
        assert abs(float(b["cosmological_parameters","h0"])*100-ref["H0"])<1e-6
        assert abs(float(b["distances","rdrag"])-ref["rdrag"])<.02
        penalty=-2*(prior-prior0)
        obj=-2*like+penalty
        row={"index":neval,"u":u.tolist(),"parameters":p.tolist(),"chi2":chi,"logdet":ld,
             "minus2loglike":-2*like,"relative_prior_penalty":penalty,"objective":obj,
             "cold":cold}
        with history.open("a") as f:
            f.write(json.dumps(row,sort_keys=True)+"\n")
        return row,b
    initial,b0=point(u0)
    assert abs(initial["minus2loglike"]-ref_score)<1e-4
    # Every optimized parameter must first be read at or after the cache boundary.
    usage=b0.get_first_parameter_use(params)
    early={m.name for m in pipe.modules[:pipe.shortcut_module]}
    assert not any(usage.get(m,[]) for m in early),usage
    assert set(tuple(v) for k,vs in usage.items() for v in vs)==set(names),usage
    assert pipe.shortcut_data is not None
    def match(cached,cold):
        r,b=cached
        s,c=cold
        assert abs(r["objective"]-s["objective"])<1e-5
        assert np.array_equal(b["data_vector","2pt_data"],c["data_vector","2pt_data"])
        y=np.asarray(b["data_vector","2pt_theory"])
        x=np.asarray(c["data_vector","2pt_theory"])
        inv=np.asarray(c["data_vector","2pt_inverse_covariance"])
        dif=x-y
        assert abs(float(dif@inv@dif))<1e-10
    # Deterministic simultaneous nuisance perturbation; verify actual cache invariance.
    control=np.clip(u0+np.where(np.arange(len(u0))%2==0,.007,-.009),.001,.999)
    match(point(control),point(control,cold=True))
    print("DES_NUISANCE_CACHE_AUDIT_PASS",model,len(names),flush=True)
    parent=json.loads((ROOT/"budget_checkpoint.json").read_text())
    assert parent["source_head"]=="afd5f3096eec9ce49547756684687af7ba038cb6"
    checkpoint=parent["models"][model]["receipt"]
    assert checkpoint["status"]=="INCOMPLETE" and checkpoint["cold_endpoint"]=="PASS"
    assert checkpoint["parameter_order"]==[list(x) for x in names]
    assert checkpoint["bounds"]==np.column_stack([lo,hi]).tolist()
    warm=np.asarray(checkpoint["endpoint"]["u"],float)
    assert np.all(warm>0) and np.all(warm<1)
    assert np.allclose(physical(warm),checkpoint["endpoint"]["parameters"],rtol=0,atol=1e-12)
    warm_cached=point(warm)
    warm_cold=point(warm,cold=True)
    match(warm_cached,warm_cold)
    assert abs(warm_cold[0]["objective"]-checkpoint["endpoint"]["objective"])<1e-5
    best=warm_cold[0]
    warm_objective=best["objective"]
    (out/"best.json").write_text(json.dumps(best,indent=2)+"\n")
    print("DES_NUISANCE_WARM_REPLAY_PASS",model,warm_objective,flush=True)
    def objective(u):
        nonlocal best
        row,_=point(u)
        if row["objective"]<best["objective"]:
            best=row
            (out/"best.json").write_text(json.dumps(best,indent=2)+"\n")
        return row["objective"]-initial["objective"]
    # Use absolute finite differences in normalized coordinates to avoid zero-relative steps.
    def grad(u,step=1e-5):
        u=np.asarray(u,float)
        base=objective(u)
        g=np.empty_like(u)
        for i in range(len(u)):
            v=u.copy()
            h=step if u[i]+step<=1 else -step
            v[i]+=h
            g[i]=(objective(v)-base)/h
        return g
    def callback(u):
        print("DES_NUISANCE_ITER",model,neval,best["objective"],flush=True)
    status="INCOMPLETE"
    reason=""
    projected=None
    result=None
    scale=None
    curvature=None
    try:
        # Diagonal curvature preconditioning changes coordinates only.
        # Negative or nearly flat curvatures use a positive floor.
        step=1e-3
        base=objective(warm)
        curvature=np.empty_like(warm)
        for i in range(len(warm)):
            a=warm.copy(); z=warm.copy()
            h=min(step,warm[i]/2,(1-warm[i])/2)
            a[i]-=h; z[i]+=h
            curvature[i]=(objective(z)+objective(a)-2*base)/(h*h)
        assert np.isfinite(curvature).all()
        scale=np.clip(np.sqrt(100/np.clip(curvature,100,1e8)),.001,1.)
        print("DES_NUISANCE_CURVATURE_SCALE",model,scale.tolist(),flush=True)
        def to_u(v):
            return np.clip(warm+scale*np.asarray(v),0,1)
        result=minimize(lambda v:objective(to_u(v)),np.zeros_like(warm),
                        jac=lambda v:scale*grad(to_u(v)),method="L-BFGS-B",
                        bounds=list(zip(-warm/scale,(1-warm)/scale)),callback=callback,
                        options={"maxiter":60,"maxfun":MAX_EVALS,"ftol":1e-13,
                                 "gtol":.2*float(scale.min()),"maxls":20})
        result.x=to_u(result.x)
        reason=str(result.message)
        if result.success:
            # Independent, symmetric derivative check of the projected KKT residual.
            u=np.clip(result.x,0,1)
            g=np.empty_like(u)
            for i in range(len(u)):
                a=u.copy(); z=u.copy()
                a[i]=max(0,u[i]-5e-5); z[i]=min(1,u[i]+5e-5)
                g[i]=(objective(z)-objective(a))/(z[i]-a[i])
            projected=float(np.max(np.abs(u-np.clip(u-g,0,1))))
            # This projected gradient uses unit normalized step and a stricter
            # direct sign-aware residual below to avoid hiding large interior slopes.
            pg=g.copy()
            pg[(u<=1e-7)&(g>0)]=0
            pg[(u>=1-1e-7)&(g<0)]=0
            kkt=float(np.max(np.abs(pg)))
            if kkt<=.5:
                status="PASS_LOCAL_NUISANCE_STATIONARITY"
            else:
                reason+="; independent projected gradient exceeds 0.5"
            projected=kkt
    except Budget as err:
        reason=str(err)
    # Preserve best evaluated point even when the optimizer exhausts its budget.
    # A converged result is audited at its own endpoint rather than a trial gradient point.
    u=np.clip(result.x,0,1) if status.startswith("PASS") else np.asarray(best["u"])
    cached=point(u,guard=False)
    cold=point(u,cold=True,guard=False)
    match(cached,cold)
    final,block=cold
    assert final["objective"]<=warm_objective+1e-6
    np.savez_compressed(out/"profile_endpoint.npz",
        theory=block["data_vector","2pt_theory"],data=block["data_vector","2pt_data"],
        precision=block["data_vector","2pt_inverse_covariance"])
    receipt={"status":status,"reason":reason,"model":model,"parameter_order":names,
             "bounds":np.column_stack([lo,hi]).tolist(),"prior_at_start":prior0,
             "initial":initial,"warm_checkpoint_objective":warm_objective,
             "warm_replay":"PASS","endpoint":final,"best_evaluated":best,
             "curvature_diagonal":None if curvature is None else curvature.tolist(),
             "coordinate_scale":None if scale is None else scale.tolist(),
             "projected_gradient_inf_norm":projected,"evaluation_count":neval,
             "elapsed_seconds":time.monotonic()-clock,
             "cache_control":"PASS","cold_endpoint":"PASS",
             "global_optimality":"NOT_ESTABLISHED","cosmology_refit":"NOT_RUN",
             "physical_nonlinear_validation":"OPEN"}
    (out/"profile_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("DES_NUISANCE_PROFILE_RESULT",json.dumps(receipt,sort_keys=True),flush=True)
    if status!="PASS_LOCAL_NUISANCE_STATIONARITY":
        sys.exit(2)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",choices=list(REFERENCE))
    p.add_argument("--library",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    os.chdir(a.library.resolve())
    execute(a.model,out)
