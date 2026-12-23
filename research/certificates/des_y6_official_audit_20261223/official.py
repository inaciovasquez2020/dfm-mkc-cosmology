"""Bounded official DES Y6 nuisance-objective audit at frozen cosmologies.

No integration-grid substitution. A PASS certifies only the documented
finite directional tests, not a smooth gradient, local/global minimum or
model preference significance.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent / "des_y6_coordinate_descent_20261215" / "local.py"
PIN = "15387ce7dd5cf9acfacaf3810426b4758110920e"
PROFILE_PIN = "be637b03f41f6dde6adfd2f32650ed08bd6339c1"
REFERENCE = "428b9c575108bdca5a58c5d61912c7d3e1982357"
H, MIN_H, TRUST = 6.25e-6, 1e-7, .006
TARGET, LIMIT, STABILITY = .30, .5, .1
EPS = 1e-5  # existing warm/cold replay tolerance; measured cold descent must exceed it
KNOT_TOL = 1e-12
MAX_SWEEPS, MAX_ACTIVE = 6, 8
PASS = "PASS_OFFICIAL_FINITE_DIRECTIONAL_STATIONARITY"
WARM = {"lcdm": -14926.560711723108,
        "scalar_fixed_mass": -14928.22414646386}

class Incomplete(Exception):
    pass

def blob(path):
    data = path.read_bytes()
    return hashlib.sha1(("blob %d\0" % len(data)).encode() + data).hexdigest()

def write(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(path)

def directions(n):
    axes = []
    mixed = []
    for i in range(n):
        e = np.zeros(n); e[i] = 1
        for sign in (-1, 1):
            axes.append(("axis_%02d_%+d" % (i, sign), sign*e))
    # All signs of cyclic adjacent pairs, plus eight deterministic dense
    # lines with both signs. Every coordinate occurs in mixed directions.
    for i in range(n):
        j = (i+1) % n
        for a in (-1, 1):
            for b in (-1, 1):
                d = np.zeros(n); d[i] = a; d[j] = b
                mixed.append(("pair_%02d_%+d_%+d" % (i,a,b), d/np.linalg.norm(d)))
    rng = np.random.default_rng(20261223)
    for i in range(8):
        d = rng.choice([-1.,1.], n); d /= np.linalg.norm(d)
        for sign in (-1,1):
            mixed.append(("dense_%02d_%+d" % (i,sign), sign*d))
    return axes, mixed

def ray(u, d, lower, upper, knots):
    """Feasible distance to a bound and distance before next known knot."""
    cap = math.inf
    cell = math.inf
    for i in np.flatnonzero(d):
        x, s = float(u[i]), float(d[i])
        distance = ((upper[i]-x) if s>0 else (x-lower[i]))/abs(s)
        cap = min(cap, max(0.,distance))
        k = knots[i]
        ahead = k[k>x+KNOT_TOL] if s>0 else k[k<x-KNOT_TOL]
        if len(ahead):
            next_k = ahead[0] if s>0 else ahead[-1]
            cell = min(cell, abs(next_k-x)/abs(s))
    return cap, cell

def sample(f, u, d, f0, name, lower, upper, knots, audit=False):
    cap, cell = ray(u,d,lower,upper,knots)
    row = {"name":name,"direction":d.tolist()}
    if cap<=KNOT_TOL:
        # Physical-bound feasibility is allowed. Artificial trust-bound
        # blockage cannot be counted as a physical stationarity certificate.
        physical = any((d[i]<0 and u[i]<=KNOT_TOL) or
                       (d[i]>0 and u[i]>=1-KNOT_TOL)
                       for i in np.flatnonzero(d))
        row["status"] = "PHYSICAL_BOUND_BLOCKED" if physical else "TRUST_BOUND_BLOCKED"
        return row
    h = min(H,cap/3,cell/3)
    if h<MIN_H:
        row["status"]="UNRESOLVED_STENCIL"
        return row
    vals=[float(f(u+h*d))]
    if audit:
        vals.extend([float(f(u+(h/2)*d)),float(f(u+(h/4)*d))])
    secants=[(v-f0)/(h/(2**j)) for j,v in enumerate(vals)]
    if not np.isfinite(secants).all():
        raise Incomplete("nonfinite directional stencil")
    row.update(status="MEASURED", h=h, values=vals, secants=secants,
               residual=max(0.,-secants[0]), cap=cap)
    if audit:
        g1=2*secants[1]-secants[0]
        g2=2*secants[2]-secants[1]
        row.update(slope_coarse=g1,slope_fine=g2,
                   residual=max(0.,-g1,-g2),
                   stability=abs(g2-g1),
                   measured_decrease=max(0.,f0-min(vals)))
    return row

def audit(f,u,dirs,lower,upper,knots):
    f0=float(f(u))
    rows=[sample(f,u,d,f0,n,lower,upper,knots,True) for n,d in dirs]
    measured=[r for r in rows if r["status"]=="MEASURED"]
    valid=bool(measured) and all(r["status"] in ("MEASURED","PHYSICAL_BOUND_BLOCKED") for r in rows)
    residual=max((r["residual"] for r in measured),default=None)
    stability=max((r["stability"] for r in measured),default=None)
    decrease=max((r["measured_decrease"] for r in measured),default=None)
    ok=valid and residual<=LIMIT and stability<=STABILITY and decrease<=EPS
    return {"status":"PASS" if ok else "INCOMPLETE","rows":rows,"base":f0,
            "residual":residual,"stability":stability,"measured_decrease":decrease}

def optimize(f,confirm,start,lower,upper,knots,axes,mixed,emit):
    u=start.copy()
    f0=float(f(u))
    for sweep in range(MAX_SWEEPS+1):
        # Official one-sided slopes guide the search, not acceptance.
        rows=[sample(f,u,d,f0,n,lower,upper,knots) for n,d in axes]
        measurable=[r for r in rows if r["status"]=="MEASURED"]
        emit({"sweep":sweep,"objective":f0,"u":u.tolist(),
              "coordinate_residual":max((r["residual"] for r in measurable),default=None)})
        if sweep==MAX_SWEEPS:
            return u,"sweep ceiling"
        order=sorted(measurable,key=lambda r:-r["residual"])
        # Include aggregate descent and deterministic mixed polls even when
        # all axis residuals are small (a coordinatewise minimum can be a saddle).
        g=np.zeros(len(u))
        for r in order:
            g+=r["residual"]*np.asarray(r["direction"])
        choices=[(r["name"],np.asarray(r["direction"])) for r in order[:MAX_ACTIVE]]
        if np.linalg.norm(g)>0:
            choices.insert(0,("combined_axis_descent",g/np.linalg.norm(g)))
        # Bounded rotating sample of mixed directions. Final independent audit
        # tests the entire declared direction set regardless of the search.
        choices.extend(mixed[(sweep+22*i)%len(mixed)] for i in range(8))
        accepted=0
        for name,d in choices:
            if accepted>=MAX_ACTIVE: break
            cap,cell=ray(u,d,lower,upper,knots)
            cap=min(cap,cell)
            if cap<=KNOT_TOL: continue
            # Actual nonlinear values at several scales; no interpolation
            # or quadratic surrogate is used to accept a step.
            trial=[]
            for step in sorted({min(cap,s) for s in (.001,.00025,.0000625,4*H,H)},reverse=True):
                if step<=KNOT_TOL: continue
                v=np.clip(u+step*d,lower,upper)
                val=float(f(v))
                if val<f0-EPS: trial.append((val,v))
            if not trial: continue
            val,v=min(trial,key=lambda item:item[0])
            cold_old=confirm(u); cold_new=confirm(v)
            if cold_new<cold_old-EPS and val<f0-EPS:
                u=v; f0=val; accepted+=1
                emit({"sweep":sweep,"accepted":name,"u":u.tolist(),
                      "objective":val,"cold_before":cold_old,"cold_after":cold_new})
        if not accepted:
            return u,"no accepted official-objective step"
    raise AssertionError("unreachable")

def run_official(point,warm,names,lo,hi,model,out,warm_objective,match,prior0):
    assert blob(LOCAL)==PIN
    spec=importlib.util.spec_from_file_location("pinned_local",LOCAL)
    assert spec and spec.loader
    local=importlib.util.module_from_spec(spec); spec.loader.exec_module(local)
    assert local.scan.blob(local.scan.PROFILE)==PROFILE_PIN
    for path,pin in local.scan.PINS.items(): assert local.scan.blob(path)==pin
    assert len(names)==40 and abs(warm_objective-WARM[model])<=EPS
    knots=local.knot_arrays(names,lo,hi)
    axes,mixed=directions(len(warm))
    # Reserve H for the independent audit at an artificial trust boundary.
    lower=np.maximum(0.,warm-TRUST+H)
    upper=np.minimum(1.,warm+TRUST-H)
    audit_lower=np.maximum(0.,warm-TRUST)
    audit_upper=np.minimum(1.,warm+TRUST)
    clock=time.monotonic()
    count=0; phase="optimize"; endpoint=warm.copy()
    history=out/"official_points.jsonl"
    assert not history.exists()
    receipt={"status":"INCOMPLETE","reason":"audit not completed",
             "reference":REFERENCE,"model":model,"parameter_order":names,
             "bounds":np.column_stack([lo,hi]).tolist(),"prior_at_start":float(prior0),
             "warm_u":warm.tolist(),"official_warm":float(warm_objective),
             "trust":TRUST,"residual_limit":LIMIT,"stability_limit":STABILITY,
             "acceptance_epsilon":EPS,"global_optimality":"NOT_ESTABLISHED",
             "cosmology_refit":"NOT_RUN","production_likelihood_change":"NONE",
             "direction_normalization":"Euclidean unit","axis_direction_count":len(axes),
             "mixed_direction_count":len(mixed)}
    write(out/"official_receipt.json",receipt)
    def guarded(u,cold=False):
        nonlocal count
        limit,seconds=(1500,3600) if phase=="optimize" else (2650,5700)
        if count>=limit or time.monotonic()-clock>=seconds:
            raise Incomplete("resource guard: "+phase)
        if not np.isfinite(u).all() or np.max(abs(u-warm))>TRUST+KNOT_TOL or np.any(u<0) or np.any(u>1):
            raise Incomplete("outside original feasible trust region")
        ans=point(u,cold=cold); count+=1
        if not math.isfinite(ans[0]["objective"]): raise Incomplete("nonfinite objective")
        with history.open("a") as fp:
            fp.write(json.dumps({"phase":phase,"point":ans[0]},sort_keys=True,allow_nan=False)+"\n")
        if time.monotonic()-clock>=seconds: raise Incomplete("elapsed guard: "+phase)
        return ans
    def f(u): return float(guarded(u)[0]["objective"])
    def confirm(u):
        cached=guarded(u); cold=guarded(u,cold=True)
        match(cached,cold)
        return float(cold[0]["objective"])
    iterations=[]
    def emit(row):
        nonlocal endpoint
        endpoint=np.asarray(row["u"],float)
        iterations.append(row)
        write(out/"official_progress.json",iterations)
        print("OFFICIAL_SEARCH",model,json.dumps(row,sort_keys=True),flush=True)
    try:
        assert abs(confirm(warm)-warm_objective)<=EPS
        endpoint,reason=optimize(f,confirm,warm,lower,upper,knots,axes,mixed,emit)
        receipt["search_reason"]=reason
        phase="audit"
        # Fresh evaluations; no objective caching in this audit wrapper.
        a=audit(f,endpoint,axes,audit_lower,audit_upper,knots)
        write(out/"official_coordinate_audit.json",a)
        b=audit(f,endpoint,mixed,audit_lower,audit_upper,knots)
        write(out/"official_mixed_audit.json",b)
        cached=guarded(endpoint); cold=guarded(endpoint,cold=True)
        match(cached,cold)
        row,block=cold
        # Check warm/cold reproducibility at the derivative scale, not just
        # the pre-existing 1e-5 objective replay tolerance. Check the worst
        # measured coordinate and mixed directions independently.
        verified=[]
        for test in (a,b):
            measured=[r for r in test["rows"] if r["status"]=="MEASURED"]
            if not measured: raise Incomplete("no measured directions")
            worst=max(measured,key=lambda r:max(r["residual"],r["stability"]))
            d=np.asarray(worst["direction"])
            h=worst["h"]/4
            p=endpoint+h*d
            cc=guarded(p); cd=guarded(p,cold=True)
            match(cc,cd)
            err=abs((cc[0]["objective"]-cached[0]["objective"])-
                    (cd[0]["objective"]-row["objective"]))/h
            repeats=abs((cc[0]["objective"]-cached[0]["objective"])-
                        (worst["values"][-1]-test["base"]))/h
            verified.append({"name":worst["name"],"cold_secant_difference":err,
                             "repeat_secant_difference":repeats})
        receipt.update(endpoint=row,coordinate_residual=a["residual"],
                       coordinate_stability=a["stability"],mixed_residual=b["residual"],
                       mixed_stability=b["stability"],cold_stencil_checks=verified)
        np.savez_compressed(out/"official_endpoint.npz",
            theory=block["data_vector","2pt_theory"],data=block["data_vector","2pt_data"],
            precision=block["data_vector","2pt_inverse_covariance"])
        if (reason!="sweep ceiling" and a["status"]==b["status"]=="PASS"
            and row["objective"]<=warm_objective+EPS
            and all(max(r["cold_secant_difference"],r["repeat_secant_difference"])<=STABILITY for r in verified)):
            receipt.update(status=PASS,reason="finite coordinate/mixed multiscale official directional tests passed")
        else:
            receipt["reason"]="official finite directional, stability, descent or cold replay gate failed"
    except Exception as err:
        receipt["reason"]=type(err).__name__+": "+str(err)
    finally:
        receipt.update(points=count,elapsed_seconds=time.monotonic()-clock,
                       candidate_u=endpoint.tolist(),max_displacement=float(np.max(abs(endpoint-warm))),
                       history_sha256=hashlib.sha256(history.read_bytes()).hexdigest() if history.exists() else None)
        write(out/"official_receipt.json",receipt)
        print("OFFICIAL_AUDIT_RESULT",json.dumps(receipt,sort_keys=True),flush=True)
    if receipt["status"]!=PASS: raise SystemExit(2)

def selftest():
    u=np.full(40,.5)
    axes,mixed=directions(40)
    assert len(axes)==80 and len(mixed)==176
    assert all(abs(np.linalg.norm(d)-1)<1e-12 for _,d in axes+mixed)
    knots=[np.array([0.,1.]) for _ in u]
    lower=np.zeros_like(u); upper=np.ones_like(u)
    def f(x): return float(1000*np.sum((x-u)**2))
    assert audit(f,u,axes,lower,upper,knots)["status"]=="PASS"
    assert audit(f,u,mixed,lower,upper,knots)["status"]=="PASS"
    def tilt(x): return f(x)+2*(x[0]-.5)
    assert audit(tilt,u,axes,lower,upper,knots)["status"]=="INCOMPLETE"
    opt,_=optimize(tilt,tilt,u,u-TRUST+H,u+TRUST-H,knots,axes,mixed,lambda r:None)
    assert tilt(opt)<tilt(u)-EPS
    # At a physical bound, outward direction is excluded, inward is tested.
    v=u.copy(); v[0]=0.
    def bound(x): return float(x[0]+1000*np.sum((x[1:]-v[1:])**2))
    assert audit(bound,v,axes,lower,upper,knots)["status"]=="PASS"
    # At a kink, use independent one-sided stencils.
    knots[0]=np.array([0.,.5,1.])
    def kink(x): return abs(x[0]-.5)+f(x)
    assert audit(kink,u,axes,lower,upper,knots)["status"]=="PASS"
    # A mixed unstable discontinuity must fail, not silently become stationary.
    def jump(x): return f(x)-(1e-4 if x[0]>.5 and x[1]>.5 else 0.)
    assert audit(jump,u,mixed,lower,upper,knots)["status"]=="INCOMPLETE"
    print("OFFICIAL_AUDIT_SYNTHETIC_CONTROLS_PASS",flush=True)

def main():
    profile=HERE.parent/"des_y6_nuisance_profile_20261213"/"profile.py"
    assert blob(profile)==PROFILE_PIN
    src=profile.read_text()
    anchor='    print("DES_NUISANCE_WARM_REPLAY_PASS",model,warm_objective,flush=True)\n'
    assert src.count(anchor)==1
    inject=anchor+"    run_official(point,warm,names,lo,hi,model,out,warm_objective,match,prior0)\n    return\n"
    changed=src.replace(anchor,inject)
    assert changed.replace(inject,anchor)==src
    exec(compile(changed,str(profile),"exec"),
         {"__name__":"__main__","__file__":str(profile),"run_official":run_official})

if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]: selftest()
    else: main()
