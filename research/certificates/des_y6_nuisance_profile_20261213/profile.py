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
MAX_EVALS=3000
MAX_SECONDS=7200
# Cumulative ceilings, including the independent audit and cold endpoint.
PHASE_LIMITS={"optimization":(2900,6300),"audit":(2998,7080),"endpoint":(3000,7200)}
FD_STEP=1e-6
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
    phase="optimization"
    best=None
    history=out/"evaluations.jsonl"
    def physical(u):
        return np.clip(lo+width*np.asarray(u),lo,hi)
    def point(u, cold=False):
        nonlocal neval
        max_evals,max_seconds=PHASE_LIMITS[phase]
        if neval>=max_evals or time.monotonic()-clock>=max_seconds:
            raise Budget("resource guard: "+phase+" incomplete")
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
    parent=json.loads((ROOT/"continuation_checkpoint.json").read_text())
    assert parent["source_head"]=="bb25ba76eb5269c94d5788eeac23c95fdea9147c"
    assert parent["run"]==49128265716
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
    def grad(u,step=FD_STEP):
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
    optimizer_success=False
    budget_hit=False
    gradient_stability={"status":"NOT_RUN"}
    scale=np.asarray(checkpoint["coordinate_scale"],float)
    curvature=np.asarray(checkpoint["curvature_diagonal"],float)
    assert scale.shape==curvature.shape==warm.shape
    assert np.isfinite(curvature).all() and np.all(scale>=.001) and np.all(scale<=1)
    try:
        # Compare forward h and h/2 and centered h at the same warm point.
        h=FD_STEP
        assert np.all(warm>h) and np.all(warm<1-h)
        base=objective(warm)
        errors=[]
        for i in range(len(warm)):
            a=warm.copy(); z=warm.copy(); half=warm.copy()
            a[i]-=h; z[i]+=h; half[i]+=h/2
            fa=objective(a); fz=objective(z); fh=objective(half)
            forward=(fz-base)/h
            half_forward=(fh-base)/(h/2)
            centered=(fz-fa)/(2*h)
            errors.append([abs(forward-centered),abs(forward-half_forward)])
        err=np.max(np.asarray(errors),axis=0)
        gradient_stability={"status":"PASS" if np.all(err<=.1) else "INCOMPLETE",
                            "step":h,"max_forward_centered":float(err[0]),
                            "max_step_halving":float(err[1]),"tolerance":.1}
        print("DES_NUISANCE_GRADIENT_STABILITY",model,gradient_stability,flush=True)
        if gradient_stability["status"]!="PASS":
            reason="finite-difference stability check failed"
        else:
            def to_u(v):
                return np.clip(warm+scale*np.asarray(v),0,1)
            result=minimize(lambda v:objective(to_u(v)),np.zeros_like(warm),
                            jac=lambda v:scale*grad(to_u(v)),method="L-BFGS-B",
                            bounds=list(zip(-warm/scale,(1-warm)/scale)),callback=callback,
                            options={"maxiter":60,"maxfun":MAX_EVALS,"ftol":1e-13,
                                     "gtol":.2*float(scale.min()),"maxls":20})
            result.x=to_u(result.x)
            optimizer_success=bool(result.success)
            reason=str(result.message)
    except Budget as err:
        budget_hit=True
        reason=str(err)

    # Audit the optimizer endpoint or best point after an incomplete run.
    # An exhausted or unsuccessful optimization cannot become PASS.
    phase="audit"
    audited_u=np.clip(result.x,0,1) if optimizer_success else np.asarray(best["u"])
    try:
        g=np.empty_like(audited_u)
        for i in range(len(audited_u)):
            a=audited_u.copy(); z=audited_u.copy()
            a[i]=max(0,audited_u[i]-5e-5); z[i]=min(1,audited_u[i]+5e-5)
            fz=point(z)[0]["objective"]; fa=point(a)[0]["objective"]
            g[i]=(fz-fa)/(z[i]-a[i])
        assert np.isfinite(g).all()
        pg=g.copy()
        pg[(audited_u<=1e-7)&(g>0)]=0
        pg[(audited_u>=1-1e-7)&(g<0)]=0
        projected=float(np.max(np.abs(pg)))
        if optimizer_success and not budget_hit and gradient_stability["status"]=="PASS" and projected<=.5:
            status="PASS_LOCAL_NUISANCE_STATIONARITY"
        elif projected>.5:
            reason+="; independent projected gradient exceeds 0.5"
    except Budget as err:
        budget_hit=True
        reason+="; "+str(err)

    phase="endpoint"
    u=audited_u if status.startswith("PASS") else np.asarray(best["u"])
    cached=point(u)
    cold=point(u,cold=True)
    match(cached,cold)
    final,block=cold
    assert final["objective"]<=warm_objective+1e-6
    if time.monotonic()-clock>=MAX_SECONDS or neval>MAX_EVALS:
        status="INCOMPLETE"
        budget_hit=True
        reason+="; total resource ceiling reached"
    endpoint_projected=projected if np.array_equal(u,audited_u) else None
    np.savez_compressed(out/"profile_endpoint.npz",
        theory=block["data_vector","2pt_theory"],data=block["data_vector","2pt_data"],
        precision=block["data_vector","2pt_inverse_covariance"])
    receipt={"status":status,"reason":reason,"model":model,"parameter_order":names,
             "bounds":np.column_stack([lo,hi]).tolist(),"prior_at_start":prior0,
             "initial":initial,"warm_checkpoint_objective":warm_objective,
             "warm_replay":"PASS","endpoint":final,"best_evaluated":best,
             "curvature_diagonal":None if curvature is None else curvature.tolist(),
             "coordinate_scale":None if scale is None else scale.tolist(),
             "projected_gradient_inf_norm":endpoint_projected,"evaluation_count":neval,
             "audit_target_u":audited_u.tolist(),"audit_projected_gradient_inf_norm":projected,
             "optimizer_success":optimizer_success,"gradient_stability":gradient_stability,
             "budget_hit":budget_hit,"phase_limits":PHASE_LIMITS,
             "checkpoint_source_head":parent["source_head"],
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
