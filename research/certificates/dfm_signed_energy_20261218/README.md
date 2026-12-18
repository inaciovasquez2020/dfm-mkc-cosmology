# Signed-energy radial nonexistence

## Verification

Lean 4.30.0-rc1.
Mathlib revision 05c4d64fa23b17a64c9ad4c53778102319544ac6.

Mac production replay:

- 21/21 modules compiled from source.
- 54 distinct declarations passed axiom audits.
- Both final theorem axiom audits passed.
- All ten mathematical obligations completed.
- Cumulative research checkpoint: 87 verified theorems.

The cumulative checkpoint count is distinct from the
54 audited declarations in this publication package.

## Main theorems

- `DFMMKC.radial_signed_energy_negative_mass_nonexistence`
- `DFMMKC.radial_signed_energy_nonexistence`

The negative-mass theorem excludes nontrivial radial
solutions under nonnegative angular and quartic parameters,
negative mass, the stated differential equations and
absolute signed-energy integrability on a positive-radius tail.

The unified theorem covers every real mass parameter under
strict angular positivity, nonnegative quartic coupling,
the stated differential equations, the original measurability
hypothesis and full-domain absolute energy integrability.

## Scope

These theorems do not establish observational validity,
independent mathematical novelty, nonradial nonexistence,
or nonexistence under merely conditional energy convergence.

## Replay

    python3 verify.py

Permitted axioms:
propext, Classical.choice, Quot.sound.
