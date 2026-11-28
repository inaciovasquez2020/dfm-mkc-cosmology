# Mac verification receipt — 2026-11-28

Verified revision: `709a5471c6f4e8466a82202088f5d577696a21b9`. User-supplied Mac terminal transcript; the remote assistant did not independently access the Mac. This receipt supersedes the pending Mac verification status in the original proof and receipt without altering their verified bytes.

## Source integrity

All five retrieved files matched their pinned Git blob hashes:
- PROOF.md: b5fc46de7c6bb5f4d8b75258c7eb14c20366b674
- verify.py: 417a3f1ac35f98c21dae8994f81cd18a446bf653
- DFMGlobalExact.lean: 1246ccfb3a2105c601578746be3ebf4fc4608d0e
- RECEIPT.md: b1d1e524a317d6c00719a3c5ba028d9d1d91806b
- lean-toolchain: 14791d727f9a9455fb1e828c6ce6c07fae007990

## Exact rational replay

```text
RESPONSE_INTERVALS := 100
EXACT_COVER_CELLS := 10000
MINIMUM_CERTIFIED_MARGIN_AT_LEAST := 3/20
MINIMUM_CELL_LOWER_BOUND_APPROX := 0.16355902787251617
MINIMUM_CELL_INDICES_C_Z := (83, 31)
MAX_FREE_RESPONSE_BOUND_APPROX := 0.2574658801791661
COMPUTATION := PASS_EXACT_RATIONAL
LEAN_CELL_INPUTS := VERIFIED
FULL_RATIONAL_COVER := PASS
```

## Lean arithmetic verification

```text
Lean (version 4.29.0, arm64-apple-darwin24.6.0, commit 98dc76e3c0a9b856c9b98726b713fb04fab16740, Release)
'DFMGlobalExact.response_caps' does not depend on any axioms
'DFMGlobalExact.denominator_margin' does not depend on any axioms
'DFMGlobalExact.grid_complete' does not depend on any axioms
'DFMGlobalExact.pressure_cap' depends on axioms: [propext, Quot.sound]
'DFMGlobalExact.cell_p' does not depend on any axioms
'DFMGlobalExact.cell_r' does not depend on any axioms
'DFMGlobalExact.cell_q' does not depend on any axioms
'DFMGlobalExact.cell_cross' does not depend on any axioms
'DFMGlobalExact.cell_margin' does not depend on any axioms
AXIOM_AUDIT := PASS_9_OF_9
PROOF.md: OK
verify.py: OK
DFMGlobalExact.lean: OK
RECEIPT.md: OK
lean-toolchain: OK
COMPUTATION.log: OK
LEAN.log: OK
LEAN_COMPILATION := PASS
REPOSITORY_MODIFICATIONS := NONE
```

Individual SHA-256 digest values were not supplied in the transcript; the seven checksum verification results above were supplied.

## Scope and stopping point

The Mac independently replayed the exact rational cover and compiled nine selected arithmetic declarations. The standalone Python script's LEAN := NOT_RUN output describes that script alone; the subsequent Lean execution passed. The full analytical ODE argument is not Lean-formalized. Known-background cooperative model only. Unknown-background identifiability, physical scalar action and mass inference, radiation perturbations, observational validation, independent novelty, and complete Lean formalization remain open. No empirical cosmological truth claim or fifth-dimensional detection. No production solver changes. Research checkpoint preserved.
