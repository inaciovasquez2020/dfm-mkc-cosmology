# DES Y6 frozen cosmologies, phases A–F

16 December 2026 · Research checkpoint · **Paired nuisance stationarity criteria unmet**

At fixed cosmological parameters, the scalar model met the two-scale numerical thresholds. ΛCDM missed both thresholds. Neither point is certified optimal. Both allowed a further small decrease in a cold evaluation. No model selection or refit of cosmological parameters follows from this comparison.

## Evidence and scope

The summaries below come from the researcher's Mac Docker run. The scripts here check the reported arithmetic and enable a new Phase F replay. The original execution logs, private paths, raw survey data, precision matrices and complete Phase F gradient files are excluded. Phase F summary values were transcribed from terminal output. The independent offline check does not regenerate observations or certify the input files.

- **A.** Historical cold objectives agreed with the archived values within 1e-5 for both models. See results.json for the reference and replay pairs.
- **B.** The December 16 warm replay exported 602 entries per model (183 ξ+, 99 ξ−, 264 γt and 56 wθ) and model-dependent precision matrices. Scaled condition numbers near 2.7e11 warrant caution. The conditional Gaussian draws at those fixed points do not establish discrimination after refitting.
- **C.** At normalized step 2.5e-5, the reported precision plus log-determinant contribution for lens_photoz_u/u_5_1 was +3.058537 for ΛCDM and +2.953706 for the scalar model. Total slopes were +0.017471 and −0.005680. A prediction-only approximation can miss this cancellation.
- **D.** Two centered differences for each of 40 nuisance parameters yielded 160 derivative records across the models. The stability test failed for 1 ΛCDM and 4 scalar coordinates. All five were lens redshift parameters.
- **E.** Two sequential coordinate sweeps tested both signs at normalized sizes 6.25e-6 through 2e-4 in powers of two, halved for sweep two. ΛCDM searched five coordinates and the scalar model eight. These unequal search budgets limit comparisons. The 9 and 13 accepted moves are recorded in order. The endpoint checks used cold likelihood calls.
- **F.** Each model had 167 additional calls after warm controls. Two cold endpoint evaluations agreed exactly in the reported run. The largest derivative decomposition errors were 5.77e-8 and 4.74e-8. The original numerical thresholds require both infinity norms ≤ 0.5 and maximum coordinate disagreement ≤ 0.1.

| Phase E point tested in F | ΛCDM | Scalar fixed mass |
|---|---:|---:|
| Objective | -14926.560878899205 | -14928.22422896499 |
| Norm at 5e-5 | 1.237484 | 0.463169 |
| Norm at 2.5e-5 | 1.211480 | 0.463196 |
| Maximum disagreement | 0.712199 | 0.041278 |
| Stable coordinates | 39/40 | 40/40 |
| Further cold change at −5e-5 | −0.000029188 (b6) | −0.000011684 (a2) |

The scalar minus ΛCDM objective difference of −1.663350066 includes −0.551694045 from the likelihood and −1.111656021 from relative prior penalties. The trial points have no complete gradient audit. For ΛCDM, b6, u_0_0, u_4_0 and u_4_1 exceeded the norm threshold at one or both scales. Only u_4_0 failed stability. Its slope changed sign from −0.624397 to +0.087802. The origin of that behavior remains open.

## Rechecking

Run `python3 verify.py` here with the standard library. This checks the reported historical differences, Phase D arithmetic, Phase E step chains and Phase F summary classifications. A successful exit means consistency with the mixed outcome.

For a new physical check, use the prepared offline Linux AMD64 environment from parent b2bebd8f164b95023ba31253a330e30810ebf971 and its DES backtracking workflow. Use the audited patched CAMB 1.6.5 with DFMQuadratic, CosmoSIS 3.27.1, NumPy 2.4.0 and SciPy 1.17.0. Validate the data, source pins and interface patches with the parent workflow before running. From this directory in the prepared container run

```bash
set -euo pipefail
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH=/workspace/des-runtime/upstream-camb
out=$(mktemp -d)
echo "$out"
for model in lcdm scalar_fixed_mass; do
  timeout 3600 python -BP replay_f.py "$model" --library /workspace/des-runtime/official-des --output "$out/$model"
done
```

The new driver checks the profile blob, retains its warm controls, reconstructs the candidate from logged moves and calls the native objective. It checks threshold classification and repeats the recorded trial. It does not reselect the best step or reconstruct the complete covariance decomposition. Inspect replay_f.json for actual values. A timeout leaves the check incomplete. The driver was tested with synthetic objectives only at publication of this checkpoint.
