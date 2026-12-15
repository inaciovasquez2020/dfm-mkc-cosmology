"""Read-only tracing of pinned DES projection grids; no optimization or model changes."""
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parent/"des_y6_nuisance_profile_20261213"/"profile.py"
PREFIX = "structure/projection/projection_tools/"
PK = PREFIX+"pk2cl_tools.py"
KERNEL = PREFIX+"kernel.py"
PINS = {
    PK: "a4aaf37365dd9257141db9259a8712b9139dd80b",
    KERNEL: "44008bb7b61d97481b8eb2ee4b288b6b806a8499",
    "structure/projection/project_2d.py": "0b21733f0d216b6945f77373848d76ec440558bd",
    "likelihood/des-y6/3x2pt/U_lens_sompzwz.npz": "661b66199a34b2178ba763a6722abc9bf2f587d0",
}
PROFILE_PIN = "be637b03f41f6dde6adfd2f32650ed08bd6339c1"
TARGETS = {
    "lcdm": ["u_0_0"],
    "scalar_fixed_mass": ["u_0_0","u_2_2","u_4_0","u_4_1"],
}
STEPS = (1e-4,5e-5,2.5e-5,1.25e-5,6.25e-6,3.125e-6)
MAX_POINTS = 64
MAX_SECONDS = 1500


def blob(path):
    b = Path(path).read_bytes()
    return hashlib.sha1(("blob %d\0"%len(b)).encode()+b).hexdigest()


def trace_point(point, u):
    events = []
    # Trace only the pinned projection source frames; leave all numerical code intact.
    def select(frame, event, arg):
        if event != "call":
            return None
        filename = frame.f_code.co_filename
        if filename.endswith(PK):
            return pk_trace
        if filename.endswith(KERNEL):
            return kernel_trace
        return None

    def add(site, frame, values):
        if len(events)>=20000:
            raise RuntimeError("projection trace event ceiling reached")
        events.append([site,frame.f_code.co_name,values])

    def pk_trace(frame, event, arg):
        if event=="line":
            n=frame.f_lineno
            v=frame.f_locals
            if n==124 and "nchi_orig" in v and "chi_vals" in v:
                add("exact_grid",frame,[int(v["nchi_orig"]),int(v["nchi"]),len(v["chi_vals"])])
            elif n==298 and "nchi" in v and "log_chi_vals" in v:
                add("alternate_exact_grid",frame,[int(v["nchi"]),len(v["log_chi_vals"])])
            elif n==446 and "chi_vals" in v:
                add("limber_grid",frame,[len(v["chi_vals"])])
        return pk_trace

    def kernel_trace(frame, event, arg):
        if event=="line":
            n=frame.f_lineno
            v=frame.f_locals
            if n==51 and "start" in v and "end" in v:
                add("support_slice",frame,[int(v["start"]),int(v["end"])])
            elif n==74 and "pos_diff" in v:
                # Count and digest of retained CDF knots, not their continuous values.
                mask=v["pos_diff"]
                add("cdf_mask",frame,[int(mask.sum()),hashlib.sha256(mask.tobytes()).hexdigest()])
            elif n in (161,192,220) and "chi_vals" in v:
                add("kernel_grid",frame,[int(v["i"]),len(v["chi_vals"])])
        return kernel_trace

    assert sys.gettrace() is None, "unexpected preexisting trace"
    sys.settrace(select)
    try:
        row,_=point(u)
    finally:
        sys.settrace(None)
    if not events:
        raise RuntimeError("no projection grid events captured")
    return row,events


def differences(a,b):
    changes=[]
    for i in range(max(len(a),len(b))):
        x=a[i] if i<len(a) else None
        y=b[i] if i<len(b) else None
        if x!=y:
            changes.append({"index":i,"left":x,"right":y})
    return {"count":len(changes),"first_20":changes[:20]}


def run_scan(point,warm,names,lo,hi,model,out,warm_objective):
    for path,pin in PINS.items():
        assert blob(path)==pin, (path,"pinned source mismatch")
    clock=time.monotonic()
    trace_path=out/"projection_trace.jsonl"
    assert not trace_path.exists()
    count=0
    scans=[]
    def measure(label,u):
        nonlocal count
        if count>=MAX_POINTS or time.monotonic()-clock>=MAX_SECONDS:
            raise RuntimeError("INCOMPLETE diagnostic resource guard")
        r,e=trace_point(point,u)
        count+=1
        record={"label":label,"point":r,"events":e}
        with trace_path.open("a") as f:
            f.write(json.dumps(record,sort_keys=True)+"\n")
        if time.monotonic()-clock>=MAX_SECONDS:
            raise RuntimeError("INCOMPLETE diagnostic time ceiling")
        return r,e
    base,base_events=measure("base",warm)
    replay,replay_events=measure("base_repeat",warm)
    assert abs(base["objective"]-warm_objective)<=1e-5
    assert abs(replay["objective"]-base["objective"])<=1e-7
    assert base_events==replay_events,"nonrepeatable baseline trace"
    kinds={e[0] for e in base_events}
    assert {"support_slice","cdf_mask","limber_grid","exact_grid"}<=kinds,kinds
    print("GRID_BASELINE_REPLAY_PASS",model,len(base_events),sorted(kinds),flush=True)
    for name in TARGETS[model]:
        i=names.index(("lens_photoz_u",name))
        assert 0<warm[i]-max(STEPS)<warm[i]+max(STEPS)<1
        for h in STEPS:
            minus=warm.copy();plus=warm.copy()
            minus[i]-=h;plus[i]+=h
            m,me=measure(f"{name}:{h}:minus",minus)
            p,pe=measure(f"{name}:{h}:plus",plus)
            f0=base["objective"];fm=m["objective"];fp=p["objective"]
            row={"name":name,"h":h,"physical_h":float((hi[i]-lo[i])*h),
                 "center_physical":float(lo[i]+(hi[i]-lo[i])*warm[i]),
                 "left_slope":(f0-fm)/(warm[i]-minus[i]),
                 "right_slope":(fp-f0)/(plus[i]-warm[i]),
                 "centered":(fp-fm)/(plus[i]-minus[i]),
                 "minus_vs_base":differences(base_events,me),
                 "plus_vs_base":differences(base_events,pe),
                 "minus_vs_plus":differences(me,pe)}
            scans.append(row)
            print("GRID_SCAN",model,json.dumps(row,sort_keys=True),flush=True)
    assert count==2+2*len(TARGETS[model])*len(STEPS)
    assert time.monotonic()-clock<MAX_SECONDS
    receipt={"status":"DIAGNOSTIC_COMPLETE","model":model,"points":count,
             "baseline_repeat":"PASS","baseline_objective":base["objective"],
             "baseline_event_count":len(base_events),"source_blobs":PINS,
             "profile_blob":PROFILE_PIN,"scans":scans,
             "trace_sha256":hashlib.sha256(trace_path.read_bytes()).hexdigest(),
             "elapsed_seconds":time.monotonic()-clock,
             "grid_transition_causality":"OPEN","optimization_convergence":"OPEN"}
    (out/"grid_scan_receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print("GRID_SCAN_COMPLETE",model,count,flush=True)


def main():
    assert blob(PROFILE)==PROFILE_PIN
    original=PROFILE.read_text()
    anchor='    print("DES_NUISANCE_WARM_REPLAY_PASS",model,warm_objective,flush=True)\n'
    assert original.count(anchor)==1
    injected=anchor+'    run_scan(point,warm,names,lo,hi,model,out,warm_objective)\n    return\n'
    source=original.replace(anchor,injected)
    assert source.replace(injected,anchor)==original
    # Only insert an early diagnostic return after authenticated warm replay.
    # Preserve the original __file__, CLI, import isolation, and physical pipeline.
    namespace={"__name__":"__main__","__file__":str(PROFILE),"run_scan":run_scan}
    exec(compile(source,str(PROFILE),"exec"),namespace)


if __name__=="__main__":
    main()
