# DFM algebraic growth-jet certificate — 2026-12-13

Status: LEAN_VERIFIED_ISOLATED (author-reported Mac compile and axiom audit); independent Linux CI pending at submission.

Source model: [restricted cooperative growth injectivity](../dfm_global_injectivity_20261128/PROOF.md), baseline c8df43aed9676e62e0b25877cadd66f3ac20f415.

## Statement

For the specified normalized two-component growth model, write M=3(s+b)/2, c=s/(s+b), A=c theta, h=H'(0), z=k^4, v=D'(0). The explicit second, third and fourth jet polynomials are defined in GrowthJet.lean. Given a common initial velocity v, positive A and two distinct positive scales z1<z2, equality of the two second jets, one third jet and two fourth jets implies equality of A, M, h and theta provided v is nonzero or 8 A z1 z2 differs from 7 M(z1+z2). The cooperative condition A z2 <= M with M>0 excludes the rank defect. A separate theorem identifies the physical fractions from the recovered reduced parameters when theta>0. An explicit rational collision demonstrates failure of algebraic jet injectivity on the exceptional locus. The Lean statement concerns these explicit polynomial observations, not arbitrary ODE solution trajectories.

Load-bearing declarations:
- DFM.GrowthJet.two_scale_recovery
- DFM.GrowthJet.cooperative_two_scale_recovery
- DFM.GrowthJet.physical_fraction_recovery
- DFM.GrowthJet.exceptional_collision

## Verification provenance

Mac author-reported isolated compile: Lean 4.27.0, nine pinned dependency revisions, 10/10 audited declarations; only propext, Classical.choice, Quot.sound. Source blob 4236bc9182fc56735458846177b725089437be31. Host URF Core checkout b0e35f266b8051d1b0d0854094e37a4266caf6cb remained unchanged. The standalone Lake manifest is byte-identical to the verified host manifest (including its package name urf_core); this is not an external runtime dependency on URF Core or a change to DFM's floating root toolchain.

Exact replay from parent/verify.py, using the independent rational Taylor recurrence in parent/parent_jet.py: 1,296 recoveries, 432 cooperative cases and 324 zero-initial-velocity cases (subsets), 54 exceptional collisions and 54 negative controls. Expected output in parent/replay.log is the Python-only result; its LEAN := NOT_RUN refers to that script and not the separate Mac compile. The dedicated Linux workflow verifies all nine revisions, original file hashes, replay and all ten axioms.

## Boundaries

Formal derivation of the jet polynomials from differentiable ODE solutions and the eight-sample finite-time theorem remain OPEN in Lean. Practical conditioning, observations, physical mass inference, independent scholarly review and novelty are not established. This is not evidence of physical fifth-dimensional detection or rejection of Lambda-CDM. No production solver or root build changes.
