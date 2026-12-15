"""Fixed-node Limber sensitivity experiment; not a production likelihood or fit."""
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
SCAN=HERE.parent/"des_y6_grid_scan_20261215"/"scan.py"
spec=importlib.util.spec_from_file_location("des_grid_scan",SCAN)
assert spec is not None and spec.loader is not None
scan=importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)
assert scan.blob(SCAN)=="eec7d42231ada34190e508586247a207b8caddcc"

FACTORS=(1,2,4)
STEPS=(5e-5,6.25e-6,3.125e-6)
MAX_POINTS=90
MAX_SECONDS=2400


def call_id(frame,ells):
    v=frame.f_locals
    return (frame.f_code.co_name,frame.f_lineno,
            str(getattr(v.get("self"),"section_name","")),
            int(v.get("bin1",-1)),int(v.get("bin2",-1)),
            hashlib.sha256(np.asarray(ells).tobytes()).hexdigest())


def capture(point,warm):
    records=[]
    contexts={}
    originals={}
    def select(frame,event,arg):
        if (event=="call" and frame.f_code.co_filename.endswith(scan.PK)
                and frame.f_code.co_name=="limber_integral"):
            return trace
        return None
    def trace(frame,event,arg):
        if event=="line" and frame.f_lineno==446:
            v=frame.f_locals
            caller=frame.f_back
            assert caller is not None
            g=caller.f_globals
            original=g["limber_integral"]
            assert original.__code__ is frame.f_code and v["method"]=="trapz"
            contexts[id(g)]=g
            originals[id(g)]=original
            nodes=np.asarray(v["chi_vals"],float).copy()
            assert 2<=len(nodes)<=10000 and np.all(np.diff(nodes)>0) and nodes[0]>0
            records.append({"id":call_id(caller,v["ells"]),"nodes":nodes,
                            "args":tuple(float(v[k]) for k in ("chimin","chimax","dchi"))})
        return trace
    assert sys.gettrace() is None
    sys.settrace(select)
    try:
        row,_=point(warm)
    finally:
        sys.settrace(None)
    assert records and contexts and len(records)<=1000
    assert len({id(f) for f in originals.values()})==1
    return row,records,contexts,originals


def refine(nodes,factor):
    if factor==1:
        return nodes.copy()
    result=np.linspace(nodes[0],nodes[-1],(len(nodes)-1)*factor+1)
    result[::factor]=nodes
    assert np.array_equal(result[::factor],nodes) and np.all(np.diff(result)>0)
    return result


def make_integrator(original):
    src=inspect.getsource(original)
    old="    chi_vals = np.arange(chimin, chimax+dchi, dchi)"
    new="    chi_vals = _fixed_nodes"
    sig="method=\"trapz\", verbose=False, interpolation_cache=None):"
    replacement="method=\"trapz\", verbose=False, interpolation_cache=None, *, _fixed_nodes):"
    assert src.count(old)==src.count(sig)==1
    patched=src.replace(old,new).replace(sig,replacement)
    assert patched.replace(new,old).replace(replacement,sig)==src
    namespace=dict(original.__globals__)
    exec(compile(patched,original.__code__.co_filename,"exec"),namespace)
    return namespace["limber_integral"]


def run_fixed(point,warm,names,lo,hi,model,out,warm_objective):
    for path,pin in scan.PINS.items():
        assert scan.blob(path)==pin,(path,"pinned blob mismatch")
    clock=time.monotonic()
    count=0
    history=out/"fixed_grid_points.jsonl"
    assert not history.exists()
    def guard():
        if count>=MAX_POINTS or time.monotonic()-clock>=MAX_SECONDS:
            raise RuntimeError("INCOMPLETE fixed-grid resource guard")
    def save(label,row):
        nonlocal count
        count+=1
        with history.open("a") as f:
            f.write(json.dumps({"label":label,"point":row},sort_keys=True)+"\n")
        if time.monotonic()-clock>=MAX_SECONDS:
            raise RuntimeError("INCOMPLETE fixed-grid time ceiling")
    guard()
    base,records,contexts,originals=capture(point,warm)
    save("official_capture",base)
    assert abs(base["objective"]-warm_objective)<=1e-5
    original=next(iter(originals.values()))
    integrator=make_integrator(original)
    signature=inspect.signature(original)
    grid_receipt=[{"id":r["id"],"args":r["args"],"length":len(r["nodes"]),
                   "first":float(r["nodes"][0]),"last":float(r["nodes"][-1]),
                   "sha256":hashlib.sha256(r["nodes"].tobytes()).hexdigest()} for r in records]
    (out/"fixed_grid_nodes.json").write_text(json.dumps(grid_receipt,indent=2)+"\n")
    results=[]
    for factor in FACTORS:
        nodes=[refine(r["nodes"],factor) for r in records]
        assert sum(map(len,nodes))<=2500000
        ncall=0
        # Fixed args also make the original cache key consistent with the fixed nodes.
        # Verify every call identity and count, fail closed on an altered call path.
        def wrapped(*args,**kwargs):
            nonlocal ncall
            bound=signature.bind(*args,**kwargs)
            bound.apply_defaults()
            assert ncall<len(records)
            r=records[ncall]
            assert call_id(sys._getframe(1),bound.arguments["ells"])==r["id"]
            assert bound.arguments["method"]=="trapz"
            a,b,d=r["args"]
            bound.arguments.update(chimin=a,chimax=b,dchi=d/factor)
            grid=nodes[ncall]
            ncall+=1
            return integrator(**bound.arguments,_fixed_nodes=grid)
        def measure(label,u):
            nonlocal ncall
            guard()
            ncall=0
            row,_=point(u)
            assert ncall==len(records),(ncall,len(records))
            save(label,row)
            return row["objective"]
        for key,g in contexts.items():
            assert g["limber_integral"] is originals[key]
            g["limber_integral"]=wrapped
        try:
            f0=measure(f"r{factor}:base",warm)
            repeat=measure(f"r{factor}:repeat",warm)
            assert abs(repeat-f0)<=1e-7
            if factor==1:
                assert abs(f0-base["objective"])<=1e-7
            print("FIXED_GRID_BASE",model,json.dumps({"factor":factor,"objective":f0,
                  "delta_from_official":f0-base["objective"],"calls":len(records),
                  "node_sum":sum(map(len,nodes))}),flush=True)
            for name in scan.TARGETS[model]:
                i=names.index(("lens_photoz_u",name))
                assert 0<warm[i]-max(STEPS)<warm[i]+max(STEPS)<1
                for h in STEPS:
                    a=warm.copy();b=warm.copy();a[i]-=h;b[i]+=h
                    fm=measure(f"r{factor}:{name}:{h}:minus",a)
                    fp=measure(f"r{factor}:{name}:{h}:plus",b)
                    row={"factor":factor,"name":name,"h":h,
                         "left":(f0-fm)/(warm[i]-a[i]),
                         "right":(fp-f0)/(b[i]-warm[i]),
                         "centered":(fp-fm)/(b[i]-a[i]),
                         "base_objective":f0,"minus_objective":fm,"plus_objective":fp}
                    results.append(row)
                    print("FIXED_GRID_SCAN",model,json.dumps(row,sort_keys=True),flush=True)
        finally:
            for key,g in contexts.items():
                g["limber_integral"]=originals[key]
    guard()
    restored,_=point(warm)
    save("official_restored",restored)
    assert abs(restored["objective"]-base["objective"])<=1e-7
    expected=2+len(FACTORS)*(2+2*len(scan.TARGETS[model])*len(STEPS))
    assert count==expected
    stability=[]
    for factor in FACTORS:
        for name in scan.TARGETS[model]:
            r=[x for x in results if x["factor"]==factor and x["name"]==name]
            assert len(r)==len(STEPS)
            stability.append({"factor":factor,"name":name,
                "small_step_difference":abs(r[-1]["centered"]-r[-2]["centered"]),
                "small_step_left_right_difference":abs(r[-1]["left"]-r[-1]["right"])})
    receipt={"status":"FIXED_GRID_DIAGNOSTIC_COMPLETE","model":model,
        "points":count,"official_replay":"PASS","restoration":"PASS",
        "factors":FACTORS,"steps":STEPS,"scans":results,"stability":stability,
        "grid_count":len(records),"elapsed_seconds":time.monotonic()-clock,
        "history_sha256":hashlib.sha256(history.read_bytes()).hexdigest(),
        "nodes_sha256":hashlib.sha256((out/"fixed_grid_nodes.json").read_bytes()).hexdigest(),
        "optimization_convergence":"OPEN","production_likelihood_change":"NONE",
        "causal_interpretation":"REQUIRES_AUDIT"}
    (out/"fixed_grid_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("FIXED_GRID_RESULT",json.dumps(receipt,sort_keys=True),flush=True)


def main():
    assert scan.blob(scan.PROFILE)==scan.PROFILE_PIN
    src=scan.PROFILE.read_text()
    anchor='    print("DES_NUISANCE_WARM_REPLAY_PASS",model,warm_objective,flush=True)\n'
    assert src.count(anchor)==1
    injection=anchor+"    run_fixed(point,warm,names,lo,hi,model,out,warm_objective)\n    return\n"
    assert src.replace(anchor,injection).replace(injection,anchor)==src
    exec(compile(src.replace(anchor,injection),str(scan.PROFILE),"exec"),
         {"__name__":"__main__","__file__":str(scan.PROFILE),"run_fixed":run_fixed})


if __name__=="__main__":
    main()
