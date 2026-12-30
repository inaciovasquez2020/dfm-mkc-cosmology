#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

CERT="$PWD"

OUT="$(mktemp -d "${TMPDIR:-/tmp}/light-bending-ci.XXXXXXXX")"

export CERT OUT

echo "RECEIPTS := $OUT"

sha256sum -c SHA256SUMS

cmp lean-toolchain lean-toolchain.txt

test "$(git -C .lake/packages/mathlib rev-parse HEAD)" = \
    "69cbc416b3f58ba11e331db067644d0508e78341"

lake env lean --version | tee "$OUT/lean-version.txt"

BASE_PATH="$(lake env printenv LEAN_PATH)"

cp LightBending*.lean FinalAudit.lean "$OUT/"

COUNT=0

while IFS= read -r MODULE; do
    test -n "$MODULE" || continue

    echo "BUILD := $MODULE"

    if ! lake env env LEAN_PATH="$OUT:$BASE_PATH" \
        lean --root="$OUT" \
        -o "$OUT/$MODULE.olean" \
        "$OUT/$MODULE.lean" > "$OUT/$MODULE.log" 2>&1
    then
        cat "$OUT/$MODULE.log"
        exit 1
    fi

    cat "$OUT/$MODULE.log"

    if grep -Eq 'sorryAx|error:' "$OUT/$MODULE.log"; then
        exit 1
    fi

    test -s "$OUT/$MODULE.olean"

    COUNT=$((COUNT + 1))

done < build-order.txt

test "$COUNT" -eq 17

lake env env LEAN_PATH="$OUT:$BASE_PATH" \
    lean --root="$OUT" "$OUT/FinalAudit.lean" \
    > "$OUT/axiom-audit.log" 2>&1

cat "$OUT/axiom-audit.log"

python3 <<'PY'
import os
import re
import json
from pathlib import Path

p = Path(os.environ["CERT"])
out = Path(os.environ["OUT"])

expected = set(
    (p / "expected-declarations.txt").read_text().splitlines()
)

assert len(expected) == 101

log = (out / "axiom-audit.log").read_text()

assert "sorryAx" not in log
assert not re.search(r"\berror(?:\[[^\]]+\])?:", log)

allowed = {"propext", "Classical.choice", "Quot.sound"}
actual = {}

for name, raw in re.findall(
    r"'(LightBending\.[^']+)'\s+depends on axioms:"
    r"\s*\[([^\]]*)\]", log
):
    deps = {x.strip() for x in raw.split(",") if x.strip()}
    assert deps <= allowed, (name, deps)
    actual[name] = sorted(deps)

for name in re.findall(
    r"'(LightBending\.[^']+)'\s+does not depend on any axioms",
    log
):
    actual[name] = []

assert set(actual) == expected

original = json.loads(
    (p / "final-axiom-audit.json").read_text()
)

assert actual == {
    name: sorted(deps)
    for name, deps in original.items()
}

for f in p.glob("LightBending*.lean"):
    assert not re.search(
        r"\b(?:sorry|admit|axiom|opaque|native_decide)\b",
        f.read_text()
    ), f.name

print("FRESH_MODULE_BUILDS := PASS 17/17")
print("CUMULATIVE_AXIOM_AUDIT := PASS 101/101")
print("ORIGINAL_AXIOM_PROFILE := EXACT_MATCH")
print("FORBIDDEN_AXIOMS := 0")
print("LIGHT_BENDING_CI := PASS")
PY

sha256sum -c SHA256SUMS

git diff --exit-code
