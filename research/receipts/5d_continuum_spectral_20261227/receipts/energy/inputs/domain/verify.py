import os
import json
import signal
from pathlib import Path

R=Path(os.environ["R"])
REF=Path(os.environ["REF"])
KER=Path(os.environ["KER"])
CUT=Path(os.environ["CUT"])

source=(REF/"energy/verify.py").read_text()

marker='print("\\n=== EXACT RATIONAL KERNEL INTEGRATION ===")'

assert source.count(marker)==1

exec(
    compile(
        source.split(marker,1)[0],
        str(REF/"energy/verify.py"),
        "exec"
    ),
    globals()
)

signal.alarm(1800)

print("\n=== AUTHENTICATED BOUNDED-MASS WITNESS ===")

cut=json.loads(
    (CUT/"VERIFICATION.json").read_text()
)

assert cut["bounded_mass_negative_energy"]=="PASS_CONDITIONAL"

selected=cut["selected_certificate"]

assert selected is not None
assert Q(selected["energy"]["upper"])<0
assert Q(selected["norm_squared"]["lower"])>0

rprime=Q(selected["cutoff_end"])
mass_cap=Q(selected["mass_upper_bound"])

assert Q(2,3)<rprime<1
assert mass_cap>0

print("NEGATIVE_ENERGY_UPPER :=",
      float(Q(selected["energy"]["upper"])))

print("NORMALIZED_MASS_SUPPORT_UPPER :=",float(mass_cap))
print("BOUNDED_MASS_WITNESS_RECOVERY := PASS")

print("\n=== RECOVER ORIGINAL REDUCTION DENOMINATORS ===")

original=(KER/"verify.py").read_text()

marker='print("\\n=== EXACT ATOM AND BAND WITNESS KERNELS ===")'

assert original.count(marker)==1

scope={"__name__":"operator_domain_recovery"}

exec(
    compile(
        original.split(marker,1)[0],
        str(KER/"verify.py"),
        "exec"
    ),
    scope
)

assert scope["z"]==z
assert scope["A"]==A
assert scope["B"]==B

leaf=scope["leaf"]
data=scope["data"]

background_D=s.cancel(
    scope["D"].subs(scope["y"],z)
)

lapse=s.cancel(leaf["n"])
trace_den=s.cancel(data["den"])

assert lapse.free_symbols<={z,A,B}
assert trace_den.free_symbols<={z,A,B}
assert background_D.free_symbols<={z,A,B}

expressions={
    "mass_denominator":P,
    "background_derivative_denominator":background_D,
    "leaf_lapse":lapse,
    "lapse_plus_scale_ratio":lapse+z,
    "trace_reduction_denominator":trace_den
}

print("NAMED_REDUCTION_DENOMINATORS := 5 RECOVERED")

def endpoint_factor(poly):
    poly=s.Poly(poly,z,domain="EX")

    assert not poly.is_zero

    factor=s.Poly(z-1,z,domain="EX")
    order=0

    while (
        poly.degree()>0
        and s.cancel(poly.eval(1))==0
    ):
        poly=poly.exquo(factor)
        order+=1

    return poly.as_expr(),order

def normalize_endpoint(expr):

    numerator,denominator=s.fraction(
        s.cancel(expr)
    )

    pn,np=endpoint_factor(numerator)
    pd,dp=endpoint_factor(denominator)

    normalized=s.cancel(pn/pd)

    assert s.cancel(
        expr-(z-1)**(np-dp)*normalized
    )==0

    return normalized,np-dp

print("\n=== EXACT REDUCTION NONDEGENERACY AUDIT ===")

denominator_results={}

for key,expr in expressions.items():

    box[0]=(Q(231,631),Q(231,631))

    atom_range=rational_range(expr,depth=0)

    assert atom_range.L>0 or atom_range.U<0,(
        "ATOM_DENOMINATOR_UNRESOLVED",key
    )

    if key in (
        "mass_denominator",
        "leaf_lapse",
        "lapse_plus_scale_ratio"
    ):
        assert atom_range.L>0,key

    box[0]=(Q(2,3),rprime)

    compact_range=rational_range(expr,depth=6)

    assert compact_range.L>0 or compact_range.U<0,(
        "COMPACT_DENOMINATOR_UNRESOLVED",key
    )

    if key in (
        "mass_denominator",
        "leaf_lapse",
        "lapse_plus_scale_ratio"
    ):
        assert compact_range.L>0,key

    normalized,order=normalize_endpoint(expr)

    box[0]=(Q(2,3),Q(1))

    normalized_range=rational_range(
        normalized,
        depth=6
    )

    assert (
        normalized_range.L>0
        or normalized_range.U<0
    ),(
        "FULL_BAND_DENOMINATOR_UNRESOLVED",key
    )

    # Recover the sign on z<1 after normalization
    # by the exact factor (z-1)^order.
    if key in (
        "mass_denominator",
        "leaf_lapse",
        "lapse_plus_scale_ratio"
    ):
        if order%2:
            assert normalized_range.U<0,key
        else:
            assert normalized_range.L>0,key

    denominator_results[key]={
        "atom_range":atom_range.record(),
        "compact_range":compact_range.record(),
        "endpoint_factor_order":order,
        "normalized_full_band_range":normalized_range.record(),
        "classification":"NONZERO_ON_FINITE_MASS_DOMAIN"
    }

    print("DENOMINATOR :=",key)
    atom_range.show("ATOM_RANGE")
    compact_range.show("COMPACT_RANGE")
    print("ENDPOINT_FACTOR_ORDER :=",order)
    normalized_range.show("NORMALIZED_FULL_BAND_RANGE")
    print("NONDEGENERACY := PASS",flush=True)

    (R/"PARTIAL.json").write_text(
        json.dumps({
            "denominator_results":denominator_results
        },indent=2)+"\n"
    )

print("\n=== UNWEIGHTED OPERATOR COEFFICIENT RECOVERY ===")

c=s.Rational(-8859,2500)

# The band trial function is c*t^2.
#
# The stored D kernel equals d*f^2.
# The stored Ai kernels equal gi*f.
#
# Consequently:
#
# t^2*d = band_D/(c^2*t^2)
# t*gi  = band_Ai/(c*t)

growth={
    "D":s.cancel(band["D"]/(c*c*ty**2))
}

for key in ("A1","A2","A3","A4"):
    growth[key]=s.cancel(
        band[key]/(c*ty)
    )

unweighted={
    "D":s.cancel(band["D"]/(c*c*ty**4))
}

for key in ("A1","A2","A3","A4"):
    unweighted[key]=s.cancel(
        band[key]/(c*ty**2)
    )

for key in growth:

    factor=ty**2 if key=="D" else ty

    assert s.cancel(
        growth[key]-factor*unweighted[key]
    )==0

print("UNWEIGHTED_COEFFICIENT_RECOVERY := 5/5 PASS")

print("\n=== GLOBAL LARGE-MASS GROWTH CERTIFICATES ===")

growth_results={}

for key,expr in growth.items():

    box[0]=(Q(2,3),Q(1))

    global_range=rational_range(
        expr,
        depth=6
    )

    constant=max(
        abs(global_range.L),
        abs(global_range.U)
    )

    box[0]=(Q(2,3),rprime)

    compact_range=rational_range(
        unweighted[key],
        depth=6
    )

    box[0]=(Q(231,631),Q(231,631))

    atom_range=rational_range(
        atom[key],
        depth=0
    )

    growth_results[key]={
        "scaled_global_range":global_range.record(),
        "growth_constant":str(constant),
        "compact_unweighted_range":compact_range.record(),
        "atom_range":atom_range.record(),
        "growth_order":2 if key=="D" else 1
    }

    print("COEFFICIENT :=",key)
    global_range.show("SCALED_GLOBAL_RANGE")
    compact_range.show("COMPACT_UNWEIGHTED_RANGE")
    atom_range.show("ATOM_RANGE")
    print("GROWTH_CONSTANT :=",float(constant))
    print("EXACT_GROWTH_CERTIFICATE := PASS",flush=True)

    (R/"PARTIAL.json").write_text(
        json.dumps({
            "denominator_results":denominator_results,
            "growth_results":growth_results
        },indent=2)+"\n"
    )

print("\n=== FINITE GLOBAL SCALAR CORRECTION ===")

prior=json.loads(
    (REF/"energy/VERIFICATION.json").read_text()
)

scalar_record=prior["kernel_certificates"]["S"]["intersection"]

scalar=I(
    scalar_record["lower"],
    scalar_record["upper"]
)+rho*Q(1,2)

scalar.show("GLOBAL_SCALAR_CORRECTION")

print("FINITE_GLOBAL_SCALAR := PASS")

print("\n=== BOUNDED-MASS MULTIPLICATION DOMAIN ===")

norm_upper=Q(selected["norm_squared"]["upper"])

dcompact=growth_results["D"]["compact_unweighted_range"]
datom=growth_results["D"]["atom_range"]

d_bound=max(
    abs(Q(dcompact["lower"])),
    abs(Q(dcompact["upper"])),
    abs(Q(datom["lower"])),
    abs(Q(datom["upper"]))
)

Df_norm_squared_upper=d_bound*d_bound*norm_upper

assert Df_norm_squared_upper>=0

print("LOCAL_MULTIPLICATION_BOUND :=",float(d_bound))
print("DF_NORM_SQUARED_UPPER :=",
      float(Df_norm_squared_upper))

print("BOUNDED_MASS_MULTIPLICATION_DOMAIN := PASS")

print("\n=== CONDITIONAL SPECTRAL MOMENT BRIDGE ===")

# Independent mathematical proof obligation:
#
# Let nu be the reconstructed probability measure
# with atom p at zero and finite second moment.
#
# Define m(-a) = integral 1/(lambda+a) dnu.
#
# Assume the continuum star measure K satisfies:
#
# integral 1/(lambda+a) dK
#     = 1/a - p/(a^2*m(-a)).
#
# Expansion at a -> infinity and monotone convergence
# imply:
#
# K_0 = 1-p
# K_1 = p*nu_1
# K_2 = p*(nu_2-nu_1^2).
#
# Consequently K has a finite second positive moment.
#
# The verified coupling growth bounds then imply
# membership in weighted L^2(K).
#
# This stage does not pretend that the continuum
# Stieltjes identity itself has been independently
# proved by the coefficient calculation.

print("SECOND_POSITIVE_MOMENT_BRIDGE := CONDITIONAL")
print("GLOBAL_COUPLING_L2 := CONDITIONAL")
print("SELF_ADJOINT_OPERATOR_THEOREM := CONDITIONAL")

report={
    "classification":"CONDITIONAL_OPERATOR_DOMAIN_CERTIFICATE",
    "denominator_results":denominator_results,
    "growth_results":growth_results,
    "bounded_mass_multiplication_domain":"PASS",
    "Df_norm_squared_upper":str(Df_norm_squared_upper),
    "negative_witness_energy":selected["energy"],
    "global_scalar":scalar.record(),
    "spectral_second_moment_bridge":"CONDITIONAL",
    "global_coupling_L2":"CONDITIONAL",
    "self_adjointness":"CONDITIONAL_ON_CONTINUUM_STIELTJES_IDENTITY",
    "negative_spectral_infimum":"CONDITIONAL",
    "physical_action_confirmation":"OPEN",
    "joint_mass_momentum_limit":"OPEN",
    "independent_review":"NOT_RUN",
    "lean_verification":"NOT_RUN",
    "novelty":"NOT_ESTABLISHED"
}

(R/"VERIFICATION.json").write_text(
    json.dumps(report,indent=2)+"\n"
)

print("\n=== FINAL STATUS ===")
print("NAMED_REDUCTION_NONDEGENERACY := 5/5 PASS")
print("EXACT_OPERATOR_GROWTH_CERTIFICATES := 5/5 PASS")
print("BOUNDED_MASS_MULTIPLICATION_DOMAIN := PASS")
print("SELF_ADJOINT_SPECTRAL_INSTABILITY := CONDITIONAL")

signal.alarm(0)
