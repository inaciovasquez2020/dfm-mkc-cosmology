import ast
import os
import json
import signal
import itertools
from pathlib import Path
import sympy as s

signal.alarm(120)

R = Path(os.environ["R"])
S = Path(os.environ["S"])
C = Path(os.environ["C"])

source = (S/"verify.py").read_text()
tree = ast.parse(source)

boundaries = [
    i for i,node in enumerate(tree.body)
    if isinstance(node,ast.Assign)
    and any(
        isinstance(t,ast.Name) and t.id=="results"
        for t in node.targets
    )
]

assert len(boundaries)==1

ns = {"__name__":"verified_rank_reduction"}

exec(
    compile(
        ast.Module(
            body=tree.body[:boundaries[0]],
            type_ignores=[]
        ),
        str(S/"verify.py"),
        "exec"
    ),
    ns
)

reconstruct = ns["reconstructed_spatial"]
backgrounds = ns["backgrounds"]
spectral = ns["spectral"]

previous = {
    c["metrics"]:c
    for c in json.loads(
        (S/"VERIFICATION.json").read_text()
    )
}

def rank_two_inertia(A):
    assert A==A.T
    assert A.rank()==2

    for i,j in itertools.combinations(
        range(A.rows),2
    ):
        block = A.extract([i,j],[i,j])
        det = s.cancel(block.det())

        if det==0:
            continue

        if det<0:
            return [1,1,A.rows-2]

        trace = s.cancel(s.trace(block))
        assert trace!=0

        if trace>0:
            return [2,0,A.rows-2]

        return [0,2,A.rows-2]

    raise AssertionError(
        "NONSINGULAR_PRINCIPAL_BLOCK_NOT_FOUND"
    )

results = []

print("\n=== NEGATIVE SPECTRAL MODE LOCALIZATION ===")

for N in (4,6,9):
    bg = backgrounds[N]
    computed,diagonal,dens,correction = reconstruct(bg)

    assert [
        str(z) for z in diagonal
    ] == previous[N]["local_diagonal"]

    assert [
        str(z) for z in dens
    ] == previous[N]["trace_denominators"]

    bad = [
        i for i,z in enumerate(diagonal)
        if z<0
    ]

    assert len(bad)==1

    i = bad[0]
    leaf = bg["leaves"][i]

    case = next(
        c for c in spectral["cases"]
        if c["metrics"]==N
    )

    inertia = rank_two_inertia(correction)

    print("\nMETRICS :=",N)
    print("NEGATIVE_LEAF_INDEX_ZERO_BASED :=",i)
    print("EXACT_SCALE_RATIO :=",leaf["y"])
    print("EXACT_NORMALIZED_MASS :=",leaf["u"])
    print("EXACT_KINETIC_WEIGHT :=",leaf["K"])
    print("EXACT_INTERACTION_WEIGHT :=",leaf["W"])
    print("NEGATIVE_LOCAL_COEFFICIENT :=",diagonal[i])
    print("CORRECTION_INERTIA_POS_NEG_ZERO :=",inertia)

    for key in (
        "complementary_nodes",
        "lowest_star_mass_approx",
        "rational_scale_ratios",
        "rational_kinetic_weights"
    ):
        if key in case:
            print(key.upper(),":=",case[key])

    print("BACKGROUND_HD :=",bg["Hd"])
    print("BACKGROUND_HDD :=",bg["Hdd"])

    results.append({
        "metrics":N,
        "negative_index":i,
        "negative_scale_ratio":str(leaf["y"]),
        "negative_mass":str(leaf["u"]),
        "negative_weight":str(leaf["K"]),
        "negative_coefficient":str(diagonal[i]),
        "correction_inertia":inertia
    })

(R/"VERIFICATION.json").write_text(
    json.dumps(results,indent=2)+"\n"
)

print("\n=== SPECTRAL SUPPORT FOUNDATION ===")

proof = C/"analytical-proof.txt"

if proof.is_file():
    print(proof.read_text())

print("\n=== SPECTRAL SOURCE INVENTORY ===")

for lineno,line in enumerate(
    (C/"verify.py").read_text().splitlines(),1
):
    if any(
        term in line.lower()
        for term in (
            "atom",
            "support",
            "continuum",
            "quadrature",
            "spectral",
            "complementary",
            "environ"
        )
    ):
        print(f"{lineno}: {line}")

print("\nNEGATIVE_MODE_LOCALIZATION := 3/3")
print("EXACT_CORRECTION_INERTIA := 3/3")
print("CONTINUUM_SUPPORT_CLASSIFICATION := OPEN")

signal.alarm(0)
