import os
import json
import signal
from pathlib import Path

R=Path(os.environ["R"])
CERT=Path(os.environ["CERT"])

source=(CERT/"verify.py").read_text()

marker='print("\\n=== EXACT RATIONAL KERNEL INTEGRATION ===")'

assert source.count(marker)==1

exec(
    compile(
        source.split(marker,1)[0],
        str(CERT/"verify.py"),
        "exec"
    ),
    globals()
)

signal.alarm(1800)

print("\n=== AUTHENTICATED NEGATIVE ENERGY ===")

previous=json.loads(
    (CERT/"VERIFICATION.json").read_text()
)

assert (
    previous["rigorous_negative_energy_enclosure"]
    =="PASS_CONDITIONAL"
)

full={}

for key in keys:
    row=previous["kernel_certificates"][key]["intersection"]

    full[key]=I(
        row["lower"],
        row["upper"]
    )

def energy(data):
    scalar=data["S"]+rho*Q(1,2)

    return (
        data["D"]
        -scalar*data["A1"].square()
        +data["A1"]*data["A2"]
        +data["A3"]*data["A4"]
    )

original=energy(full)

assert original.L==Q(previous["energy"]["lower"])
assert original.U==Q(previous["energy"]["upper"])
assert original.U<0

original.show("AUTHENTICATED_FULL_ENERGY")

print("EXACT_ENERGY_REPLAY := PASS")

print("\n=== SMOOTH CUTOFF FORMULATION ===")

# For any 0 <= chi <= 1:
#
# atom amplitude = 1
# band amplitude = original amplitude * chi
#
# chi(z)=1 below r
# chi(z)=0 above rprime
#
# The local energy kernel acquires chi^2.
# The four linear coupling kernels acquire chi.
# The background scalar S is unchanged.
#
# No derivatives in the spectral variable are
# introduced into the reconstructed quadratic form.

def removed_tail(interval):
    # For an unknown positive spectral submeasure
    # of total mass at most Kband.U and a multiplier
    # between zero and one.
    return I(
        min(Q(0),interval.L)*Kband.U,
        max(Q(0),interval.U)*Kband.U
    )

mass_function=s.cancel(3*z/P)

results=[]
selected=None

print("\n=== EXACT BOUNDED-MASS CUTOFF SEARCH ===")

for power in range(2,9):

    r=1-Q(1,2**power)
    rprime=(1+r)/2

    assert Q(2,3)<r<rprime<1

    print("\nCUTOFF_START :=",str(r),flush=True)
    print("CUTOFF_END :=",str(rprime))

    box[0]=(r,Q(1))

    truncated=dict(full)
    tails={}

    for key in ("D","A1","A2","A3","A4"):

        tail_range=rational_range(
            band[key],
            depth=4
        )

        removed=removed_tail(tail_range)

        truncated[key]=full[key]-removed

        tails[key]={
            "pointwise_tail_range":tail_range.record(),
            "removed_integral":removed.record(),
            "truncated_integral":truncated[key].record()
        }

        removed.show("REMOVED_TAIL_"+key)

    # The background and its scalar correction
    # are not changed by varying the trial function.
    assert truncated["S"].L==full["S"].L
    assert truncated["S"].U==full["S"].U

    bound=energy(truncated)

    bound.show("SMOOTH_CUTOFF_ENERGY")

    box[0]=(Q(2,3),rprime)

    supported_mass=rational_range(
        mass_function,
        depth=6
    )

    assert supported_mass.L>0

    mass_upper=max(
        Q(437283,117200),
        supported_mass.U
    )

    # The atom remains unchanged, so norm > 0.
    # The band cutoff cannot increase the norm.
    c=Q(-8859,2500)

    norm_lower=Kstar.L
    norm_upper=Kstar.U+c*c*Kband.U

    assert norm_lower>0

    record={
        "cutoff_start":str(r),
        "cutoff_end":str(rprime),
        "mass_upper_bound":str(mass_upper),
        "mass_upper_approx":float(mass_upper),
        "energy":bound.record(),
        "norm_squared":{
            "lower":str(norm_lower),
            "upper":str(norm_upper)
        },
        "tail_certificates":tails,
        "strictly_negative":bound.U<0
    }

    results.append(record)

    print("NORMALIZED_MASS_SUPPORT_UPPER :=",float(mass_upper))
    print("POSITIVE_WITNESS_NORM := PASS")

    (R/"PARTIAL.json").write_text(
        json.dumps(results,indent=2)+"\n"
    )

    if bound.U<0:
        selected=record
        print("BOUNDED_MASS_NEGATIVE_ENERGY := PASS_CONDITIONAL")
        break

classification=(
    "CONDITIONAL_SMOOTH_BOUNDED_MASS_NEGATIVE_WITNESS"
    if selected is not None
    else "BOUNDED_MASS_NEGATIVE_SIGN_UNRESOLVED"
)

report={
    "classification":classification,
    "original_energy":original.record(),
    "cutoff_results":results,
    "selected_certificate":selected,
    "smooth_cutoff_definition":{
        "eta":"exp(-1/x) for x>0; zero otherwise",
        "chi":"eta(rprime-z)/(eta(rprime-z)+eta(z-r))",
        "atom_amplitude":"1",
        "band_amplitude":"(-8859/2500)*t^2*chi(z)"
    },
    "background_preserved":"PASS",
    "bounded_mass_negative_energy":(
        "PASS_CONDITIONAL"
        if selected is not None else "OPEN"
    ),
    "physical_action_confirmation":"OPEN",
    "operator_domain_confirmation":"OPEN",
    "joint_mass_momentum_limit":"OPEN",
    "nonlinear_ghost_freedom":"OPEN",
    "independent_review":"NOT_RUN",
    "lean_verification":"NOT_RUN",
    "novelty":"NOT_ESTABLISHED",
    "repository_modification":"NONE"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("ORIGINAL_NEGATIVE_ENERGY_REPLAY := PASS")
print("BACKGROUND_PRESERVATION := PASS")
print("BOUNDED_MASS_NEGATIVE_ENERGY :=",
      report["bounded_mass_negative_energy"])
print("CLASSIFICATION :=",classification)

signal.alarm(0)
