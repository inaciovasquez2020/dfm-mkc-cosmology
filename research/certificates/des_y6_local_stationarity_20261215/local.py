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


def slope_bundle(f,u,knots,audit=False):
    f0=float(f(u))
    items=[]
    for i,k in enumerate(knots):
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


def optimize(f,start,knots,emit):
    u=np.asarray(start,float).copy()
    for sweep in range(MAX_SWEEPS+1):
        # Resolve near-knot arithmetic without silently treating a nearby point as a knot.
        for i,k in enumerate(knots):
            j=int(np.argmin(abs(k-u[i])))
            if KNOT_TOL<abs(k[j]-u[i])<3*MIN_H and 0<j<len(k)-1:
                v=u.copy();v[i]=k[j]
                if f(v)<=f(u)+1e-10:
                    u=v
                else:
                    raise Incomplete("near-knot snap not accepted")
        f0,items=slope_bundle(f,u,knots)
        res=max(a["residual"] for a in items)
        emit({"sweep":sweep,"objective":f0,"u":u.tolist(),"residual":res,"coordinates":items})
        if res<=TARGET:
            return u,True,"internal directional target reached"
        if sweep==MAX_SWEEPS:
            return u,False,"sweep limit"
        active=sorted(items,key=lambda a:-a["residual"])
        active=[a for a in active if a["residual"]>.20][:MAX_ACTIVE]
        ids=np.array([a["i"] for a in active],int)
        signs=np.array([a["direction"] for a in active],float)
        g=-np.array([a["residual"] for a in active],float)
        diag=np.array([a["diagonal"] for a in active],float)
        A=np.diag(diag)
        for i,a in enumerate(active):
            for j in range(i+1,len(active)):
                b=active[j]
                v=u.copy();v[a["i"]]+=a["direction"]*a["h"];v[b["i"]]+=b["direction"]*b["h"]
                A[i,j]=A[j,i]=((f(v)-a["single"])-(b["single"]-f0))/(a["h"]*b["h"])
        scale=1/np.sqrt(np.maximum(abs(diag),100.))
        eig,Q=np.linalg.eigh(scale[:,None]*A*scale[None,:])
        floor=max(.05,.001*float(np.max(abs(eig))))
        p=-scale*(Q@((Q.T@(scale*g))/np.maximum(eig,floor)))
        p=np.maximum(p,0.)
        diagonal=-g/np.maximum(abs(diag),100.)
        # Clip at the first interpolation boundary. A subsequent sweep uses the
        # actual two-sided derivatives at that boundary, not a cross-knot secant.
        cap=np.array([a["upper"]-a["x"] if a["direction"]>0 else a["x"]-a["lower"] for a in active])
        accepted=False
        for label,trial in (("block",p),("diagonal",diagonal),
                            ("single",np.r_[diagonal[0],np.zeros(len(active)-1)])):
            trial=np.minimum(np.maximum(trial,0.),cap)
            length=float(np.max(trial))
            if not np.isfinite(length) or length<=0:
                continue
            trial*=min(1.,.001/length)
            for back in range(8):
                d=trial*(.5**back)
                v=u.copy();v[ids]+=signs*d
                for j,a in enumerate(active):
                    if abs(d[j]-cap[j])<=KNOT_TOL and d[j]>0:
                        v[ids[j]]=a["upper"] if signs[j]>0 else a["lower"]
                if np.any(v<=0) or np.any(v>=1) or np.max(abs(v-start))>TRUST-H:
                    continue
                slope=float(g@d)
                fv=f(v)
                if slope<0 and fv<f0-1e-10 and fv<=f0+1e-4*slope:
                    u=v
                    emit({"sweep":sweep,"accepted":label,"backtracks":back,
                          "u":u.tolist(),"objective":fv,"decrease":f0-fv,
                          "active":ids.tolist(),"scaled_eigenvalues":eig.tolist()})
                    accepted=True
                    break
            if accepted:break
        if not accepted:
            return u,False,"no measured active-block descent"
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
        if np.max(abs(u-warm))>TRUST+1e-12:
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
            candidate,solver,reason=optimize(f,warm,knots,emit)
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
    print("SYNTHETIC_KNOT_AND_COUPLING_PASS",flush=True)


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
