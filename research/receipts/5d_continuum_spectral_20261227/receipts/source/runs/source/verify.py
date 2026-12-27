import ast
import os
import json
import hashlib
from pathlib import Path

sources=[
    Path(os.environ["SRC"])/"original-principal.py",
    Path(os.environ["PRINC"])/"verify.py"
]

required=[
    "leaf_reduction",
    "full_reduction"
]

recovered={}
inventory={}

for source in sources:
    raw=source.read_text()
    tree=ast.parse(raw)

    inventory[str(source)]={
        "sha256":hashlib.sha256(
            source.read_bytes()
        ).hexdigest(),
        "declarations":[]
    }

    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
            inventory[str(source)]["declarations"].append(
                node.name
            )

            if node.name in required:
                body=ast.get_source_segment(raw,node)
                assert body

                if node.name in recovered:
                    assert (
                        ast.dump(ast.parse(body))
                        ==ast.dump(
                            ast.parse(recovered[node.name])
                        )
                    ),("SOURCE_DIVERGENCE",node.name)

                recovered[node.name]=body

for name in required:
    assert name in recovered,("MISSING_DECLARATION",name)

    Path(name+".py").write_text(
        recovered[name]+"\n"
    )

    print("EXACT_SOURCE_RECOVERY",name,":= PASS")

leaf=ast.parse(recovered["leaf_reduction"])
full=ast.parse(recovered["full_reduction"])

def calls(tree):
    return [
        ast.unparse(n)
        for n in ast.walk(tree)
        if isinstance(n,ast.Call)
    ]

leaf_calls=calls(leaf)
full_calls=calls(full)

assert any(
    c.startswith("schur_jet(")
    for c in leaf_calls
)

assert any(
    c.startswith("schur_jet(")
    for c in full_calls
)

print("LOCAL_SCHUR_SOURCE := PASS")
print("GLOBAL_SCHUR_SOURCE := PASS")

Path("SOURCE_INVENTORY.json").write_text(
    json.dumps(inventory,indent=2)+"\n"
)

Path("LEAF_CALLS.txt").write_text(
    "\n".join(leaf_calls)+"\n"
)

Path("FULL_CALLS.txt").write_text(
    "\n".join(full_calls)+"\n"
)

# Recover actual principal normalization and
# spatial operator construction without executing
# historical scripts or their top-level workloads.

candidates=[]

for source in sources:
    raw=source.read_text()
    tree=ast.parse(raw)

    for node in ast.walk(tree):
        if not isinstance(
            node,(ast.Assign,ast.AnnAssign,ast.Return)
        ):
            continue

        body=ast.get_source_segment(raw,node) or ""

        if any(
            term in body
            for term in [
                "Mdot","Md","principal",
                "diag(","limit(","k**2","k**(-2)"
            ]
        ):
            candidates.append({
                "source":str(source),
                "line":node.lineno,
                "statement":body
            })

Path("PRINCIPAL_STATEMENTS.json").write_text(
    json.dumps(candidates,indent=2)+"\n"
)

result={
    "exact_leaf_source_recovery":"PASS",
    "exact_full_source_recovery":"PASS",
    "source_schur_calls":"PASS",
    "principal_statement_inventory":"PASS",
    "exact_principal_limit_identity":"OPEN",
    "localized_spatial_convergence":"OPEN",
    "negative_energy_transfer":"CONDITIONAL",
    "independent_physical_completeness":"OPEN",
    "merge_gate":"CLOSED",
    "repository_modification":"NONE"
}

Path("VERIFICATION.json").write_text(
    json.dumps(result,indent=2)+"\n"
)

print("SOURCE_RECOVERY := PASS")
print("PRINCIPAL_STATEMENTS :=",len(candidates))
print("EXACT_PRINCIPAL_LIMIT_IDENTITY := OPEN")
print("MERGE_GATE := CLOSED")
