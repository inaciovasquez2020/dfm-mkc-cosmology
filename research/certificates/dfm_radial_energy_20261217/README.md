# Radial finite-energy obstruction

For positive radius, assume f′ = p/r and p′ = Nf/r + Mrf + Lrf³ with N > 0 and L ≥ 0.
The final theorem in FinalAudit.lean assumes almost-everywhere strong measurability
of the logarithmic density and integrability of r times radialPositiveEnergy on (0, ∞).
It proves that f vanishes at every positive radius. The Pohozaev boundary estimate
follows from the weighted energy bound.

The quadratic term uses |M|. For M < 0 the signed energy hypothesis alone remains
unresolved here. This certificate makes no claim about general nonradial stability
or observational agreement.

## Replay

From this directory run `lake exe cache get`, then `python3 verify.py`.
Lean 4.30.0-rc1 and Mathlib 05c4d64fa23b17a64c9ad4c53778102319544ac6 are pinned locally.
The eleven audited theorems include the exact dust and high-mode results.
The cumulative research checkpoint count includes declarations outside this file.

## Corollaries

RadialCorollaries.lean imports the unchanged certificate. The derivative
hypotheses imply continuity after composition with exp, so the positive-energy
result needs no separate measurability hypothesis. For M ≥ 0, |M| = M also
gives nonexistence for the signed density. The replay checks both corollaries
separately after the original eleven declarations.
