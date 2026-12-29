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

CHECKPOINTS = json.loads("{\"lcdm\":{\"acceptance_epsilon\":0.00001,\"axis_direction_count\":80,\"bounds\":[[0.8,3],[0.8,3],[0.8,3],[0.8,3],[0.8,3],[-2,6],[-2,6],[-2,6],[-2,6],[-2,6],[-3,3],[-3,3],[-3,3],[-3,3],[-1,3],[-3,3],[-5,5],[-5,5],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3]],\"candidate_u\":[0.2702101816976203,0.49273472526884776,0.5089881366615842,0.4579994025815689,0.5807403133365266,0.4474310574912382,0.5051837527830108,0.5244522779754682,0.5628529303450983,0.5201482973339695,0.4753787970902069,0.46090190327604164,0.4475653703459255,0.5656064608011987,0.37387185035002857,0.3758419123907446,0.47001961131765924,0.3678197566353561,0.19425681851028254,0.23646143322452987,0.353348327949161,0.41686711720596814,0.40148168507235515,0.5969081599921564,0.462732887562219,0.3166666666666644,0.5154044586717883,0.47586871801043207,0.5948260493651085,0.5090990822107273,0.5999999999999966,0.5373675767376564,0.5804639380013962,0.42195050145235324,0.5583439028050375,0.5266835252427751,0.5023991401042444,0.37482582546680343,0.6099910231922694,0.4775224437181421],\"cosmology_refit\":\"NOT_RUN\",\"direction_normalization\":\"Euclidean unit\",\"elapsed_seconds\":3602.8496894170003,\"global_optimality\":\"NOT_ESTABLISHED\",\"history_sha256\":\"c7dfe1f89b713d5c9ff9ac5372a6dc66ce2a17e6f81bf2d493e1df667cd8b8a3\",\"max_displacement\":0.0005363564993788872,\"mixed_direction_count\":176,\"model\":\"lcdm\",\"official_warm\":-14926.560711723107,\"parameter_order\":[[\"bias_lens\",\"b1\"],[\"bias_lens\",\"b3\"],[\"bias_lens\",\"b4\"],[\"bias_lens\",\"b5\"],[\"bias_lens\",\"b6\"],[\"mag_alpha_lens\",\"alpha_1\"],[\"mag_alpha_lens\",\"alpha_3\"],[\"mag_alpha_lens\",\"alpha_4\"],[\"mag_alpha_lens\",\"alpha_5\"],[\"mag_alpha_lens\",\"alpha_6\"],[\"shear_calibration_parameters\",\"m1_uncorr\"],[\"shear_calibration_parameters\",\"m2_uncorr\"],[\"shear_calibration_parameters\",\"m3_uncorr\"],[\"shear_calibration_parameters\",\"m4_uncorr\"],[\"intrinsic_alignment_parameters\",\"a1\"],[\"intrinsic_alignment_parameters\",\"a2\"],[\"intrinsic_alignment_parameters\",\"alpha1\"],[\"intrinsic_alignment_parameters\",\"alpha2\"],[\"source_photoz_u\",\"u_0_uncorr\"],[\"source_photoz_u\",\"u_1_uncorr\"],[\"source_photoz_u\",\"u_2_uncorr\"],[\"source_photoz_u\",\"u_3_uncorr\"],[\"source_photoz_u\",\"u_4_uncorr\"],[\"source_photoz_u\",\"u_5_uncorr\"],[\"source_photoz_u\",\"u_6_uncorr\"],[\"lens_photoz_u\",\"u_0_0\"],[\"lens_photoz_u\",\"u_0_1\"],[\"lens_photoz_u\",\"u_0_2\"],[\"lens_photoz_u\",\"u_2_0\"],[\"lens_photoz_u\",\"u_2_1\"],[\"lens_photoz_u\",\"u_2_2\"],[\"lens_photoz_u\",\"u_3_0\"],[\"lens_photoz_u\",\"u_3_1\"],[\"lens_photoz_u\",\"u_3_2\"],[\"lens_photoz_u\",\"u_4_0\"],[\"lens_photoz_u\",\"u_4_1\"],[\"lens_photoz_u\",\"u_4_2\"],[\"lens_photoz_u\",\"u_5_0\"],[\"lens_photoz_u\",\"u_5_1\"],[\"lens_photoz_u\",\"u_5_2\"]],\"points\":842,\"prior_at_start\":-27.539100419663608,\"production_likelihood_change\":\"NONE\",\"reason\":\"Incomplete: elapsed guard: optimize\",\"reference\":\"428b9c575108bdca5a58c5d61912c7d3e1982357\",\"residual_limit\":0.5,\"stability_limit\":0.1,\"status\":\"INCOMPLETE\",\"trust\":0.006,\"warm_u\":[0.2702695642990761,0.4927178532226621,0.5089830788172783,0.457985121693173,0.5808790374897574,0.44742812542407007,0.5051837527830108,0.5244400783872375,0.5628744728269219,0.5201271761300472,0.47538206334424293,0.460903087413777,0.4475663485504702,0.565605940362697,0.3738469550931209,0.3758898643213087,0.4700444321770351,0.36781462759382266,0.1942615125674574,0.23646582073010497,0.35334249468544976,0.4168619927206562,0.4014751449744046,0.59691493992209,0.46273539710671413,0.3166415285374868,0.5154038906584616,0.47586734103998496,0.594819061632373,0.5091054456404909,0.5998213596737457,0.537359541395004,0.5804508341389988,0.42193955717472725,0.5583725696310312,0.5265634338142359,0.5023850757803036,0.3753621819661823,0.6100001949874659,0.477530628180689],\"cold_objective\":-14926.561030963054,\"job_id\":158486242855},\"scalar_fixed_mass\":{\"acceptance_epsilon\":0.00001,\"axis_direction_count\":80,\"bounds\":[[0.8,3],[0.8,3],[0.8,3],[0.8,3],[0.8,3],[-2,6],[-2,6],[-2,6],[-2,6],[-2,6],[-3,3],[-3,3],[-3,3],[-3,3],[-1,3],[-3,3],[-5,5],[-5,5],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3],[-3,3]],\"candidate_u\":[0.2737248687188508,0.49535679141272543,0.5108443881488803,0.4592756278422711,0.5804425160598025,0.4474347614961655,0.5051259301112264,0.5243966134606973,0.5625047556861681,0.5205461670355862,0.4647039775842007,0.46364189490068064,0.4633183855558651,0.5882435139296804,0.37473464214217495,0.3734773843484567,0.4689745083127186,0.38097429633791235,0.2463708971133901,0.25250527505124176,0.32639834596515754,0.43387044202848196,0.4066280462583333,0.6003812752845308,0.45932089759070777,0.3166666666666644,0.510444643777673,0.4761408258254208,0.5904458712795594,0.5089314492785354,0.6000018145414677,0.5352984379078142,0.5869357623087579,0.41948562550914104,0.558358294914242,0.536822945581953,0.5043725252005434,0.367902323559203,0.6055409324145324,0.47056938126059605],\"cosmology_refit\":\"NOT_RUN\",\"direction_normalization\":\"Euclidean unit\",\"elapsed_seconds\":3603.4980008380003,\"global_optimality\":\"NOT_ESTABLISHED\",\"history_sha256\":\"313980e2be754b039998530a60eefccf13e7939f5f7705ce70da3a9111597e2d\",\"max_displacement\":0.0005063461240915612,\"mixed_direction_count\":176,\"model\":\"scalar_fixed_mass\",\"official_warm\":-14928.224144125561,\"parameter_order\":[[\"bias_lens\",\"b1\"],[\"bias_lens\",\"b3\"],[\"bias_lens\",\"b4\"],[\"bias_lens\",\"b5\"],[\"bias_lens\",\"b6\"],[\"mag_alpha_lens\",\"alpha_1\"],[\"mag_alpha_lens\",\"alpha_3\"],[\"mag_alpha_lens\",\"alpha_4\"],[\"mag_alpha_lens\",\"alpha_5\"],[\"mag_alpha_lens\",\"alpha_6\"],[\"shear_calibration_parameters\",\"m1_uncorr\"],[\"shear_calibration_parameters\",\"m2_uncorr\"],[\"shear_calibration_parameters\",\"m3_uncorr\"],[\"shear_calibration_parameters\",\"m4_uncorr\"],[\"intrinsic_alignment_parameters\",\"a1\"],[\"intrinsic_alignment_parameters\",\"a2\"],[\"intrinsic_alignment_parameters\",\"alpha1\"],[\"intrinsic_alignment_parameters\",\"alpha2\"],[\"source_photoz_u\",\"u_0_uncorr\"],[\"source_photoz_u\",\"u_1_uncorr\"],[\"source_photoz_u\",\"u_2_uncorr\"],[\"source_photoz_u\",\"u_3_uncorr\"],[\"source_photoz_u\",\"u_4_uncorr\"],[\"source_photoz_u\",\"u_5_uncorr\"],[\"source_photoz_u\",\"u_6_uncorr\"],[\"lens_photoz_u\",\"u_0_0\"],[\"lens_photoz_u\",\"u_0_1\"],[\"lens_photoz_u\",\"u_0_2\"],[\"lens_photoz_u\",\"u_2_0\"],[\"lens_photoz_u\",\"u_2_1\"],[\"lens_photoz_u\",\"u_2_2\"],[\"lens_photoz_u\",\"u_3_0\"],[\"lens_photoz_u\",\"u_3_1\"],[\"lens_photoz_u\",\"u_3_2\"],[\"lens_photoz_u\",\"u_4_0\"],[\"lens_photoz_u\",\"u_4_1\"],[\"lens_photoz_u\",\"u_4_2\"],[\"lens_photoz_u\",\"u_5_0\"],[\"lens_photoz_u\",\"u_5_1\"],[\"lens_photoz_u\",\"u_5_2\"]],\"points\":863,\"prior_at_start\":-27.539100419663608,\"production_likelihood_change\":\"NONE\",\"reason\":\"Incomplete: elapsed guard: optimize\",\"reference\":\"428b9c575108bdca5a58c5d61912c7d3e1982357\",\"residual_limit\":0.5,\"stability_limit\":0.1,\"status\":\"INCOMPLETE\",\"trust\":0.006,\"warm_u\":[0.273720949584426,0.49535679141272543,0.5108443881488803,0.4592502660196676,0.5805850985952085,0.4474347614961655,0.5051259301112264,0.5244030486417988,0.5625000195198399,0.5205532577183064,0.4647032551905655,0.46364040949427204,0.46331901947599796,0.5882455596707508,0.3746326602276299,0.37363752685652124,0.4689697660479591,0.38097779069437865,0.24637369192633735,0.25250528504063635,0.3263967573949138,0.43387218827430446,0.4066282764648549,0.6003791187765555,0.459320999869344,0.3166745044917575,0.5104464483614951,0.47614083620261416,0.5904475549172654,0.5089288156227392,0.6000338788297881,0.5353005583661014,0.5869442317531953,0.41949291268525335,0.5585350716095386,0.5370024447737126,0.5043725252005434,0.36840866968329455,0.6055414046842441,0.4705693334812366],\"cold_objective\":-14928.224349257267,\"job_id\":158486243946}}")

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

# Recovery searches the low-side neighbourhood of the three archived
# unstable directions, without altering the likelihood or final audit.
def recover_lcdm(f, confirm, start, axes, mixed, lower, upper, knots, emit):
    base=confirm(start)
    away=np.zeros(len(start))
    away[34],away[35],away[36]=1.,-1.,-1.
    local=[(n,d) for n,d in axes+mixed
           if any(d[i]!=0 for i in (34,35,36)) and not n.startswith("dense_")]
    trials=[]
    for scale in (4,8,16):
        v=start+scale*H*away
        if np.any(v<lower) or np.any(v>upper):
            continue
        value=confirm(v)
        emit({"scale":scale,"u":v.tolist(),"cold_objective":value,
              "checkpoint_objective":base})
        if value<=base+EPS:
            trials.append((value,scale,v))
    for value,scale,v in sorted(trials,key=lambda item:item[:2]):
        result=audit(f,v,local,lower,upper,knots)
        emit({"scale":scale,"u":v.tolist(),"targeted_audit":result})
        if result["status"]=="PASS" and confirm(v)<=base+EPS:
            return v
    raise Incomplete("bounded LCDM recovery found no objective-preserving stable candidate")

def cold_jump_diagnostic(guarded, match, start, names, lower, upper, knots, out):
    # Re-evaluate the archived three directions independently with no
    # shortcut. Decompose chi-square changes using the actual theory and
    # precision arrays, including possible precision changes.
    targets=((34,-1,"u_4_0"),(35,1,"u_4_1"),(36,1,"u_4_2"))
    cached=guarded(start); cold=guarded(start,cold=True)
    match(cached,cold)
    r0,b0=cold
    obs=np.asarray(b0["data_vector","2pt_data"]).copy()
    y0=np.asarray(b0["data_vector","2pt_theory"]).copy()
    p0=np.asarray(b0["data_vector","2pt_inverse_covariance"]).copy()
    z0=y0-obs
    rows=[]
    for i,sign,name in targets:
        assert tuple(names[i])==("lens_photoz_u",name)
        d=np.zeros(len(start)); d[i]=sign
        cap,cell=ray(start,d,lower,upper,knots)
        h=min(H,cap/3,cell/3)
        assert h>=MIN_H
        for j in range(3):
            step=h/2**j
            v=start+step*d
            cc=guarded(v); cd=guarded(v,cold=True)
            match(cc,cd)
            r,b=cd
            assert np.array_equal(obs,b["data_vector","2pt_data"])
            y=np.asarray(b["data_vector","2pt_theory"])
            p=np.asarray(b["data_vector","2pt_inverse_covariance"])
            dy=y-y0; z=y-obs
            linear=float(2*z0@p0@dy)
            quadratic=float(dy@p0@dy)
            precision=float(z@(p-p0)@z)
            delta={k:r[k]-r0[k] for k in
                   ("objective","chi2","logdet","relative_prior_penalty")}
            error=abs(delta["chi2"]-linear-quadratic-precision)
            replay=abs(delta["objective"]-(cc[0]["objective"]-cached[0]["objective"]))/step
            rows.append({"parameter":name,"sign":sign,"step":step,
                         "delta":delta,"theory_linear":linear,
                         "theory_quadratic":quadratic,"precision_change":precision,
                         "chi2_decomposition_error":error,"cold_secant_error":replay})
            write(out/"lcdm_jump_diagnostic.json",{"rows":rows})
            if error>1e-7 or replay>STABILITY:
                raise Incomplete("cold jump diagnostic failed decomposition/replay gate")
    return rows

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
        cp=CHECKPOINTS[model]
        assert cp["reference"]==REFERENCE and cp["model"]==model
        assert cp["parameter_order"]==json.loads(json.dumps(names))
        assert np.array_equal(np.asarray(cp["bounds"]),np.column_stack([lo,hi]))
        assert np.array_equal(np.asarray(cp["warm_u"]),warm)
        assert abs(cp["prior_at_start"]-prior0)<=1e-7
        endpoint=np.asarray(cp["candidate_u"],float)
        assert endpoint.shape==warm.shape and np.all(endpoint>=lower) and np.all(endpoint<=upper)
        reason="recovered checkpoint certification only"
        receipt.update(search_reason=reason,checkpoint_job=cp["job_id"],checkpoint_run=51304083337,checkpoint_history_sha256=cp["history_sha256"],checkpoint_expected_objective=cp["cold_objective"],checkpoint_source="GitHub job logs; artifact bytes not authenticated")
        phase="audit"
        assert abs(confirm(endpoint)-cp["cold_objective"])<=EPS
        if model=="lcdm":
            cold_jump_diagnostic(guarded,match,endpoint,names,audit_lower,audit_upper,knots,out)
            recovery=[]
            def record(row):
                recovery.append(row)
                write(out/"lcdm_recovery.json",recovery)
            endpoint=recover_lcdm(f,confirm,endpoint,axes,mixed,lower,upper,knots,record)
            reason="bounded cold-confirmed LCDM neighbourhood recovery"
            receipt["search_reason"]=reason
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
    # Synthetic discontinuity: move away from the low-side boundary;
    # reject all candidates if their objective increase exceeds EPS.
    knots=[np.array([0.,1.]) for _ in u]
    def jump_recovery(x):
        return 1e-4*float(x[34]<.5 or x[35]>.5 or x[36]>.5)
    assert audit(jump_recovery,u,axes,lower,upper,knots)["status"]=="INCOMPLETE"
    v=recover_lcdm(jump_recovery,jump_recovery,u,axes,mixed,lower,upper,knots,lambda r:None)
    assert audit(jump_recovery,v,axes,lower,upper,knots)["status"]=="PASS"
    def costly(x): return 10000*float(np.sum((x-u)**2))
    try:
        recover_lcdm(costly,costly,u,axes,mixed,lower,upper,knots,lambda r:None)
    except Incomplete:
        pass
    else:
        raise AssertionError("recovery accepted excessive objective increase")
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
