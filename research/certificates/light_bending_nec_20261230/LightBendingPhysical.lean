import Mathlib
import LightBendingGlobal

set_option autoImplicit false
set_option maxHeartbeats 800000

open Set

namespace LightBending

/-- Physical mass-pressure invariant. -/
def massPressure
    (C : ℝ) (m P : ℝ → ℝ) (r : ℝ) : ℝ :=
  3 * m r + C * r^3 * P r

/-- Metric coefficient in areal radius. -/
noncomputable def metricF
    (m : ℝ → ℝ) (r : ℝ) : ℝ :=
  1 - 2 * m r / r

/-- Exact derivative of the physical invariant. -/
theorem mass_pressure_hasDerivAt
    (C : ℝ) (m P : ℝ → ℝ)
    (r mp pp : ℝ)
    (hm : HasDerivAt m mp r)
    (hp : HasDerivAt P pp r) :
    HasDerivAt
      (massPressure C m P)
      (3 * mp + 3 * C * r^2 * P r +
        C * r^3 * pp) r := by
  have hx : HasDerivAt (fun x : ℝ => x) 1 r :=
    hasDerivAt_id r
  have hc := (hx.pow 3).const_mul C
  have h := (hm.const_mul 3).add (hc.mul hp)
  convert h using 1 <;>
    simp [massPressure] <;> ring

/-- The denominator r - 2m is positive in the
    horizonless region at positive radius. -/
theorem horizon_denominator_positive
    (r m : ℝ)
    (hr : 0 < r)
    (hf : 0 < 1 - 2 * m / r) :
    0 < r - 2 * m := by
  have h :
      0 < (1 - 2 * m / r) * r :=
    mul_pos hf hr
  have heq :
      (1 - 2 * m / r) * r =
        r - 2 * m := by
    field_simp [hr.ne']
  rwa [heq] at h

/-- The physical mass-pressure ODE follows from the
    reduced Einstein and stress-conservation equations. -/
theorem physical_mass_pressure_ode
    (r m E P T C : ℝ)
    (hr : 0 < r)
    (hD : 0 < r - 2 * m) :
    let mp := C * r^2 * E
    let nup := (m + C * r^3 * P) /
      (r * (r - 2 * m))
    let pp := -(E + P) * nup +
      2 * (T - P) / r
    let psip := C * r^2 * (E + P) /
      (r - 2 * m)
    let Q := 3 * m + C * r^3 * P
    let Qp := 3 * mp + 3 * C * r^2 * P +
      C * r^3 * pp
    Qp + psip * Q =
      C * r^2 * (E + P) / (1 - 2 * m / r) +
        2 * C * r^2 * (E + T) := by
  have hf : 1 - 2 * m / r ≠ 0 := by
    intro hz
    have heq :
        (1 - 2 * m / r) * r =
          r - 2 * m := by
      field_simp [hr.ne']
    rw [hz, zero_mul] at heq
    exact hD.ne' heq.symm
  have hA :=
    mass_pressure_differential_identity
      r m E P T C
  dsimp only at hA ⊢
  have hmetric :
      1 - 2 * m / r = (r - 2 * m) / r := by
    field_simp [hr.ne']
  rw [hmetric]
  generalize hden : r - 2 * m = D at *
  have hD0 : D ≠ 0 := hD.ne'
  have hr0 : r ≠ 0 := hr.ne'
  have hrelation : r = D + 2 * m := by
    linarith [hden]
  field_simp [hr0, hD0] <;>
    rw [hrelation] <;> ring

/-- The physical redshift derivative is nonnegative
    under the radial NEC. -/
theorem physical_redshift_nonnegative
    (r m E P C : ℝ)
    (hD : 0 < r - 2 * m)
    (hC : 0 ≤ C)
    (hNEC : 0 ≤ E + P) :
    0 ≤ C * r^2 * (E + P) /
      (r - 2 * m) := by
  positivity

/-- Main physical positivity theorem on a compact
    radial interval with regular-center initialization.

    No positivity of m, E or P is assumed separately.
    The reduced Einstein-matter equations are explicit. -/
theorem physical_nec_mass_pressure_nonnegative
    (m E P T psi : ℝ → ℝ)
    (C R : ℝ)
    (hC : 0 ≤ C)
    (hR : 0 ≤ R)
    (hm0 : m 0 = 0)
    (hmCont : ContinuousOn m (Icc 0 R))
    (hPCont : ContinuousOn P (Icc 0 R))
    (hpsiCont : ContinuousOn psi (Icc 0 R))
    (hf : ∀ r ∈ interior (Icc 0 R),
      0 < metricF m r)
    (hRadial : ∀ r ∈ interior (Icc 0 R),
      0 ≤ E r + P r)
    (hTangential : ∀ r ∈ interior (Icc 0 R),
      0 ≤ E r + T r)
    (hm : ∀ r ∈ interior (Icc 0 R),
      HasDerivAt m (C * r^2 * E r) r)
    (hP : ∀ r ∈ interior (Icc 0 R),
      HasDerivAt P
        (-(E r + P r) *
          ((m r + C * r^3 * P r) /
            (r * (r - 2 * m r))) +
          2 * (T r - P r) / r) r)
    (hpsi : ∀ r ∈ interior (Icc 0 R),
      HasDerivAt psi
        (C * r^2 * (E r + P r) /
          (r - 2 * m r)) r) :
    ∀ r ∈ Icc 0 R,
      0 ≤ massPressure C m P r := by
  let Q := massPressure C m P
  let psip := fun r : ℝ =>
    C * r^2 * (E r + P r) /
      (r - 2 * m r)
  let Qp := fun r : ℝ =>
    3 * (C * r^2 * E r) +
    3 * C * r^2 * P r +
    C * r^3 *
      (-(E r + P r) *
        ((m r + C * r^3 * P r) /
          (r * (r - 2 * m r))) +
        2 * (T r - P r) / r)
  have hcenter : Q 0 = 0 := by
    simp [Q, massPressure, hm0]
  have hQCont : ContinuousOn Q (Icc 0 R) := by
    dsimp [Q, massPressure]
    exact
      (continuousOn_const.mul hmCont).add
        ((continuousOn_const.mul
          (continuousOn_id.pow 3)).mul hPCont)
  apply global_nec_mass_pressure_nonnegative
    psi Q (metricF m)
    (fun r => E r + P r)
    (fun r => E r + T r)
    psip Qp R C hR hC hcenter
    hpsiCont hQCont hf hRadial hTangential
  · intro r hr
    exact hpsi r hr
  · intro r hr
    exact mass_pressure_hasDerivAt
      C m P r _ _ (hm r hr) (hP r hr)
  · intro r hr
    have hrI : r ∈ Ioo (0 : ℝ) R := by
      simpa only [interior_Icc] using hr
    have hr0 : 0 < r := hrI.1
    have hD : 0 < r - 2 * m r :=
      horizon_denominator_positive
        r (m r) hr0 (hf r hr)
    exact physical_mass_pressure_ode
      r (m r) (E r) (P r) (T r)
      C hr0 hD

end LightBending

#print axioms LightBending.mass_pressure_hasDerivAt
#print axioms LightBending.horizon_denominator_positive
#print axioms LightBending.physical_mass_pressure_ode
#print axioms LightBending.physical_redshift_nonnegative
#print axioms LightBending.physical_nec_mass_pressure_nonnegative
