"""Local fixed-node coordinate-stationarity experiment; never a production fit."""
import contextlib
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
FIXED=HERE.parent/"des_y6_fixed_grid_20261215"/"fixed.py"
spec=importlib.util.spec_from_file_location("des_fixed_grid",FIXED)
assert spec is not None and spec.loader is not None
fixed=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixed)
scan=fixed.scan
assert scan.blob(FIXED)=="2c00b9eae3bbfd969c51587ae55832571f07aaaf"
H=6.25e-6
MIN_H=1e-7
KNOT_TOL=1e-12
TRUST=.003
TOTAL_TRUST=2*TRUST
ARMIJO=1e-4
MAX_BACKTRACK=8
PARENT_RECEIPT_SHA256="8fb032c2a47500b1bb4c1c05cae102b11a9d0babc080041c9d86a5fb240a6a57"
PARENT_GRID_SHA256="e58287a11513bf8ad63d72f78acb1470647a01634b827f4b8b1b5326f09e4d8b"
TARGET=.30
LIMIT=.5
STABILITY=.1
MAX_SWEEPS=6
MAX_ACTIVE=8
LENS="likelihood/des-y6/3x2pt/U_lens_sompzwz.npz"
SOURCE="likelihood/des-y6/3x2pt/U_source_v3d1.npz"
BASES={"lcdm":{1:-14926.560711723108,2:-14926.546980895471,4:-14926.545010850918},
       "scalar_fixed_mass":{1:-14928.22414646386,2:-14928.2084964195,4:-14928.206737271386}}


class Incomplete(Exception):
    pass


def knot_arrays(names,lo,hi):
    assert scan.blob(LENS)==scan.PINS[LENS]
    assert scan.blob(SOURCE)=="5f152d19083a63d44de5a8f3c994af9a5fcf368d"
    with np.load(SOURCE,allow_pickle=False) as a:
        assert "g_convention" not in a and "pctile" not in a
    with np.load(LENS,allow_pickle=False) as a:
        gmax,dg=a["g_convention"]
        gg=np.arange(-gmax,gmax+dg/2,dg)
        pct=a["pctile"]
        assert bool(a["perbin"]) and pct.shape==(3,6,101) and len(gg)==101
        result=[]
        for i,(section,name) in enumerate(names):
            knots=np.array([],float)
            if section=="lens_photoz_u":
                _,b,m=name.split("_")
                uu=pct[int(m),int(b)]
                keep=np.r_[uu[1:]!=uu[:-1],True]
                knots=(gg[keep]-lo[i])/(hi[i]-lo[i])
                knots=knots[(knots>0)&(knots<1)]
            result.append(np.r_[0.,knots,1.])
    assert sum(len(k)>2 for k in result)==15
    return result


def cell(x,k):
    close=np.flatnonzero(np.abs(k-x)<=KNOT_TOL)
    if len(close):
        j=int(close[0])
        if not 0<j<len(k)-1:
            raise Incomplete("physical bound encountered; interior diagnostic only")
        return True,float(k[j-1]),float(k[j+1])
    j=int(np.searchsorted(k,x))
    if not 0<j<len(k):
        raise Incomplete("outside interpolation cell")
    return False,float(k[j-1]),float(k[j])


def slope_bundle(f,u,knots,audit=False,indices=None):
    f0=float(f(u))
    items=[]
    for i,k in enumerate(knots):
        if indices is not None and i not in indices:
            continue
        x=float(u[i])
        kink,lower,upper=cell(x,k)
        h=min(H,(x-lower)/3,(upper-x)/3)
        if h<MIN_H:
            raise Incomplete("unresolved near-knot stencil at coordinate "+str(i))
        def eval_at(d):
            v=u.copy();v[i]+=d
            return float(f(v))
        fm,fp=eval_at(-h),eval_at(h)
        if kink:
            fm2,fp2=eval_at(-h/2),eval_at(h/2)
            left=2*(f0-fm2)/(h/2)-(f0-fm)/h
            right=2*(fp2-f0)/(h/2)-(fp-f0)/h
            err=None
            if audit:
                fm4,fp4=eval_at(-h/4),eval_at(h/4)
                l2=2*(f0-fm4)/(h/4)-(f0-fm2)/(h/2)
                r2=2*(fp4-f0)/(h/4)-(fp2-f0)/(h/2)
                err=max(abs(l2-left),abs(r2-right))
                left,right=l2,r2
            direction=-1 if left>=-right else 1
            diagonal=((fm-2*fm2+f0) if direction<0 else (fp-2*fp2+f0))/(h/2)**2
        else:
            g=(fp-fm)/(2*h)
            err=None
            if audit:
                fm2,fp2=eval_at(-h/2),eval_at(h/2)
                g2=(fp2-fm2)/h
                err=abs(g2-g)
                g=g2
            left=right=g
            direction=-1 if g>=0 else 1
            diagonal=((fp-f0)+(fm-f0))/h**2
        residual=max(0.,left,-right)
        item={"i":i,"x":x,"knot":kink,"lower":lower,"upper":upper,"h":h,
              "left":left,"right":right,"residual":residual,"direction":direction,
              "diagonal":diagonal,"single":fm if direction<0 else fp,
              "step_difference":err}
        if not np.isfinite([left,right,diagonal,residual]).all():
            raise Incomplete("nonfinite stencil")
        items.append(item)
    return f0,items


def optimize(f,start,knots,emit,center=None):
    """Gauss-Southwell coordinate sweeps; independent box clipping, actual descent."""
    u=np.asarray(start,float).copy()
    center=u.copy() if center is None else np.asarray(center,float)
    lower=np.maximum(1e-8,center-TRUST+H)
    upper=np.minimum(1-1e-8,center+TRUST-H)
    assert np.all(u>=lower) and np.all(u<=upper)
    def snap(i):
        k=knots[i]
        j=int(np.argmin(abs(k-u[i])))
        if KNOT_TOL<abs(k[j]-u[i])<3*MIN_H and 0<j<len(k)-1:
            v=u.copy();v[i]=k[j]
            if lower[i]<=v[i]<=upper[i] and f(v)<=f(u)+1e-10:
                u[i]=v[i]
            else:
                raise Incomplete("near-knot snap not accepted")
    for sweep in range(MAX_SWEEPS+1):
        for i in range(len(u)):snap(i)
        f0,items=slope_bundle(f,u,knots)
        residual=max(a["residual"] for a in items)
        emit({"sweep":sweep,"objective":f0,"u":u.tolist(),"residual":residual,
              "coordinates":items})
        if residual<=TARGET:return u,True,"internal directional target reached"
        if sweep==MAX_SWEEPS:return u,False,"sweep limit"
        accepted=0
        # Every selected direction is recomputed after prior coordinate changes.
        # Saturated coordinates cannot throttle any other coordinate's movement.
        for prev in sorted(items,key=lambda a:-a["residual"]):
            if accepted>=MAX_ACTIVE:break
            if prev["residual"]<=.20:break
            i=prev["i"]
            snap(i)
            base,rows=slope_bundle(f,u,knots,indices={i})
            a=rows[0]
            if a["residual"]<=.20:continue
            x=float(u[i]);direction=a["direction"]
            bound=min(upper[i],a["upper"]) if direction>0 else max(lower[i],a["lower"])
            cap=direction*(bound-x)
            if cap<=1e-12:
                emit({"sweep":sweep,"saturated":i,"residual":a["residual"],"u":u.tolist()})
                continue
            # Safeguarded Newton proposal, then measured Armijo backtracking.
            # Never cross a cell boundary or the continuation trust box.
            nstep=min(cap,TRUST,a["residual"]/max(abs(a["diagonal"]),100.))
            best=None
            for back in range(MAX_BACKTRACK+1):
                step=nstep*.5**back
                t=bound if back==0 and nstep==cap else x+direction*step
                if not lower[i]<=t<=upper[i] or direction*(t-x)<=1e-12:continue
                v=u.copy();v[i]=t
                fv=float(f(v))
                if fv<base-1e-10 and fv<=base-ARMIJO*a["residual"]*abs(t-x):
                    best=(fv,v,back);break
            if best is not None:
                fv,u,back=best;accepted+=1
                emit({"sweep":sweep,"accepted":"coordinate","i":i,"objective":fv,
                      "decrease":base-fv,"u":u.tolist(),"step":float(u[i]-x),"backtracks":back,
                      "hit_knot":bool(np.any(abs(knots[i][1:-1]-u[i])<=KNOT_TOL)),
                      "hit_trust_bound":bool(min(abs(u[i]-lower[i]),abs(u[i]-upper[i]))<=KNOT_TOL)})
        if not accepted:return u,False,"no admissible measured coordinate descent"
    raise AssertionError("unreachable")


@contextlib.contextmanager
def fixed_measure(point,records,contexts,originals,factor):
    original=next(iter(originals.values()))
    integrator=fixed.make_integrator(original)
    signature=inspect.signature(original)
    nodes=[fixed.refine(r["nodes"],factor) for r in records]
    assert sum(map(len,nodes))<=2500000
    ncall=0
    def wrapped(*args,**kwargs):
        nonlocal ncall
        bound=signature.bind(*args,**kwargs);bound.apply_defaults()
        assert ncall<len(records)
        r=records[ncall]
        assert fixed.call_id(sys._getframe(1),bound.arguments["ells"])==r["id"]
        assert bound.arguments["method"]=="trapz"
        a,b,d=r["args"]
        bound.arguments.update(chimin=a,chimax=b,dchi=d/factor)
        grid=nodes[ncall];ncall+=1
        return integrator(**bound.arguments,_fixed_nodes=grid)
    def measure(u,cold=False):
        nonlocal ncall
        ncall=0
        ans=point(u,cold=cold)
        assert ncall==len(records),(ncall,len(records))
        return ans
    for key,g in contexts.items():
        assert g["limber_integral"] is originals[key]
        g["limber_integral"]=wrapped
    try:
        yield measure
    finally:
        for key,g in contexts.items():g["limber_integral"]=originals[key]


def run_local(point,warm,names,lo,hi,model,out,warm_objective,match):
    assert model=="lcdm"
    for path,pin in scan.PINS.items():assert scan.blob(path)==pin
    knots=knot_arrays(names,lo,hi)
    clock=time.monotonic();count=0;phase="optimize"
    history=out/"local_points.jsonl"
    assert not history.exists()
    def guarded(measure,u,cold=False):
        nonlocal count
        limit,seconds=(1700,3900) if phase=="optimize" else (2650,5700)
        if count>=limit or time.monotonic()-clock>=seconds:
            raise Incomplete("resource guard "+phase)
        if np.max(abs(u-warm))>TOTAL_TRUST+1e-12:
            raise Incomplete("local trust radius exceeded")
        ans=measure(u,cold=cold);count+=1
        with history.open("a") as f:
            f.write(json.dumps({"phase":phase,"point":ans[0]},sort_keys=True)+"\n")
        if time.monotonic()-clock>=seconds:raise Incomplete("elapsed guard "+phase)
        return ans
    base,records,contexts,originals=fixed.capture(lambda u:guarded(point,u),warm)
    assert abs(base["objective"]-warm_objective)<=1e-5
    assert len(records)==241
    grids=[{"id":r["id"],"args":r["args"],"nodes":len(r["nodes"]),
            "sha256":hashlib.sha256(r["nodes"].tobytes()).hexdigest()} for r in records]
    (out/"local_grid_manifest.json").write_text(json.dumps(grids,indent=2)+"\n")
    assert hashlib.sha256((out/"local_grid_manifest.json").read_bytes()).hexdigest()==PARENT_GRID_SHA256
    with fixed_measure(point,records,contexts,originals,1) as measure:
        assert abs(guarded(measure,warm)[0]["objective"]-base["objective"])<=1e-7
    iterations=[];audits={};candidate=warm.copy();solver=False;reason=""
    def emit(row):
        nonlocal candidate
        iterations.append(row)
        if "u" in row:candidate=np.array(row["u"],float)
        (out/"local_progress.json").write_text(json.dumps(iterations,indent=2)+"\n")
        print("LOCAL_SWEEP",model,json.dumps({k:v for k,v in row.items() if k!="coordinates"},sort_keys=True),flush=True)
    status="INCOMPLETE"
    try:
        with fixed_measure(point,records,contexts,originals,4) as measure:
            f=lambda u:guarded(measure,u)[0]["objective"]
            f0=f(warm)
            assert abs(f0-BASES[model][4])<=1e-5
            archived=(HERE/"parent_receipt.json").read_bytes()
            assert hashlib.sha256(archived).hexdigest()==PARENT_RECEIPT_SHA256
            cp=json.loads(archived)
            assert cp["status"]=="INCOMPLETE" and cp["model"]==model
            assert cp["grid_manifest_sha256"]==PARENT_GRID_SHA256
            assert all([r["i"] for r in a["coordinates"] if r["residual"]>LIMIT]==[28] for a in cp["audits"].values())
            assert names[28][0]=="lens_photoz_u" and names[28][1]=="u_2_0"
            assert [list(n) for n in names]==cp["parameter_order"]
            assert np.array_equal(np.column_stack([lo,hi]),np.array(cp["bounds"]))
            assert np.max(abs(warm-np.array(cp["warm_u"])))<=1e-12
            restart=np.array(cp["candidate_u"],float)
            restart_value=f(restart)
            assert np.max(abs(restart-warm))<=TRUST-H+1e-12
            assert abs(restart_value-cp["audits"]["4"]["endpoint"])<=1e-5
            assert restart_value<=f0+1e-7
            emit({"restart_replay":"PASS","objective":restart_value,"u":restart.tolist()})
            candidate,solver,reason=optimize(f,restart,knots,emit,center=restart)
            assert np.max(abs(candidate-restart))<=TRUST-H+1e-12
            assert f(candidate)<=restart_value+1e-7
        phase="audit"
        for factor in (2,4,8):
            with fixed_measure(point,records,contexts,originals,factor) as measure:
                f=lambda u:guarded(measure,u)[0]["objective"]
                f0=f(warm)
                if factor in BASES[model]:assert abs(f0-BASES[model][factor])<=1e-5
                value,items=slope_bundle(f,candidate,knots,audit=True)
                cold=guarded(measure,candidate,cold=True)
                cached=guarded(measure,candidate)
                match(cached,cold)
                assert abs(cold[0]["objective"]-value)<=1e-7
                audits[str(factor)]={"warm":f0,"endpoint":value,"decrease":f0-value,
                    "cold":"PASS","residual":max(a["residual"] for a in items),
                    "step_difference":max(a["step_difference"] for a in items),"coordinates":items}
                print("LOCAL_AUDIT",model,factor,json.dumps({k:v for k,v in audits[str(factor)].items() if k!="coordinates"}),flush=True)
        a,b,c=(audits[str(k)] for k in (2,4,8))
        cross=max(abs(x[s]-y[s]) for first,second in ((a,b),(b,c))
                  for x,y in zip(first["coordinates"],second["coordinates"]) for s in ("left","right"))
        objective_refine=abs(b["endpoint"]-c["endpoint"])
        if (solver and all(t["residual"]<=LIMIT and t["step_difference"]<=STABILITY
                           and t["decrease"]>=-1e-7 for t in (a,b,c))
                and cross<=STABILITY and objective_refine<=.01):
            status="PASS_LOCAL_FIXED_GRID_COORDINATE_STATIONARITY"
        else:reason+="; independent directional/refinement gate not passed"
    except (Incomplete,np.linalg.LinAlgError) as err:
        reason+="; "+str(err)
    finally:
        # No acceptance if the original official integrator cannot be restored.
        assert all(g["limber_integral"] is originals[key] for key,g in contexts.items())
    phase="audit"
    restored=None;official_endpoint=None
    try:
        restored=guarded(point,warm)[0]["objective"]
        assert abs(restored-base["objective"])<=1e-7
        official_endpoint=guarded(point,candidate,cold=True)[0]["objective"]
    except Incomplete as err:
        status="INCOMPLETE";reason+="; "+str(err)
    receipt={"status":status,"reason":reason,"model":model,"optimizer_success":solver,
        "points":count,"elapsed_seconds":time.monotonic()-clock,"audits":audits,
        "candidate_u":candidate.tolist(),"warm_u":warm.tolist(),"parameter_order":names,
        "bounds":np.column_stack([lo,hi]).tolist(),"knots":[x.tolist() for x in knots],
        "max_displacement":float(np.max(abs(candidate-warm))),
        "continuation_trust":TRUST,"total_trust":TOTAL_TRUST,
        "parent_receipt_sha256":PARENT_RECEIPT_SHA256,
        "backtracking_acceptances":sum("backtracks" in i for i in iterations),
        "backtracking_halvings":sum(i.get("backtracks",0) for i in iterations),
        "official_warm":base["objective"],"official_restored":restored,
        "official_candidate":official_endpoint,"official_likelihood_stationarity":"OPEN",
        "cross_resolution_slope_difference":locals().get("cross"),
        "high_resolution_objective_difference":locals().get("objective_refine"),
        "history_sha256":hashlib.sha256(history.read_bytes()).hexdigest(),
        "grid_manifest_sha256":hashlib.sha256((out/"local_grid_manifest.json").read_bytes()).hexdigest(),
        "global_optimality":"NOT_ESTABLISHED","cosmology_refit":"NOT_RUN",
        "production_likelihood_change":"NONE"}
    (out/"local_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("LOCAL_STATIONARITY_RESULT",json.dumps(receipt,sort_keys=True),flush=True)
    if not status.startswith("PASS"):raise SystemExit(2)


def selftest():
    u=np.full(40,.5)
    k=[np.array([0.,1.]) for _ in u]
    k[0]=np.array([0.,.5001,1.])
    # Convex kink with known minimizer, plus a coupled smooth block.
    def f(v):
        x=v-u
        return float(2*abs(x[0]-.0001)+5000*x[0]**2+
                     3000*(x[1]-.0002)**2+2000*(x[2]+.0003)**2+1000*x[1]*x[2])
    _,at_knot=slope_bundle(f,np.r_[.5001,u[1:]],k,audit=True)
    assert at_knot[0]["knot"] and at_knot[0]["left"]<0<at_knot[0]["right"]
    v,ok,why=optimize(f,u,k,lambda row:None)
    _,a=slope_bundle(f,v,k,audit=True)
    assert ok and f(v)<f(u) and max(r["residual"] for r in a)<=LIMIT,why
    assert max(r["step_difference"] for r in a)<=STABILITY
    # A saturated descent coordinate must not block another coordinate.
    center=np.full(40,.5);start=center.copy()
    start[0]=center[0]+TRUST-H
    def bounded(v):
        return float(-2*v[0]+5000*(v[1]-.5002)**2)
    v,ok,why=optimize(bounded,start,[np.array([0.,1.]) for _ in start],
                      lambda row:None,center=center)
    assert not ok and v[0]==start[0] and abs(v[1]-.5002)<5e-5,why
    # Nonquadratic objective: full Newton proposal must be rejected and halved.
    log=[]
    def quartic(v):
        t=v[0]-.5
        return float(-t+50*t*t+1e9*t**4+5000*np.sum((v[1:]-.5)**2))
    start=np.full(40,.5)
    v,ok,why=optimize(quartic,start,[np.array([0.,1.]) for _ in start],log.append)
    assert ok and quartic(v)<quartic(start) and any(r.get("backtracks",0)>0 for r in log),why
    assert all(r.get("decrease",1)>0 for r in log)
    # Recenter a saturated coordinate without pretending the old box was stationary.
    start=np.full(40,.5);start[28]-=TRUST-H
    optimum=start.copy();optimum[28]-=.0020358
    def reference(v):return float(126.1*(v[28]-optimum[28])**2+5000*np.sum(np.delete(v-optimum,28)**2))
    v,ok,why=optimize(reference,start,[np.array([0.,1.]) for _ in start],lambda row:None,center=start)
    assert ok and reference(v)<reference(start) and abs(v[28]-optimum[28])<1e-5,why
    assert np.max(abs(v-start))<=TRUST-H+1e-12 and np.max(abs(v-.5))<=TOTAL_TRUST
    print("SYNTHETIC_ARMIJO_AND_RECENTER_PASS",flush=True)
    print("SYNTHETIC_KNOT_AND_COUPLING_PASS",flush=True)
    print("SYNTHETIC_SATURATED_COORDINATE_PASS",flush=True)


def main():
    assert scan.blob(scan.PROFILE)==scan.PROFILE_PIN
    src=scan.PROFILE.read_text()
    anchor='    print("DES_NUISANCE_WARM_REPLAY_PASS",model,warm_objective,flush=True)\n'
    assert src.count(anchor)==1
    inject=anchor+"    run_local(point,warm,names,lo,hi,model,out,warm_objective,match)\n    return\n"
    assert src.replace(anchor,inject).replace(inject,anchor)==src
    exec(compile(src.replace(anchor,inject),str(scan.PROFILE),"exec"),
         {"__name__":"__main__","__file__":str(scan.PROFILE),"run_local":run_local})


if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]:selftest()
    else:main()
