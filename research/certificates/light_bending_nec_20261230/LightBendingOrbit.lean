import Mathlib
import LightBendingPhysical

set_option autoImplicit false
set_option maxHeartbeats 800000

open Set

namespace LightBending

/-- Exact orbit coefficient in inverse areal radius. -/
noncomputable def orbitK
    (m psi : ℝ → ℝ) (B u : ℝ) : ℝ :=
  B * Real.exp (-2 * psi u⁻¹) +
    2 * m u⁻¹ * u^3

/-- The radial orbit expression. -/
noncomputable def orbitF
    (m psi : ℝ → ℝ) (B u : ℝ) : ℝ :=
  orbitK m psi B u - u^2

/-- Exact derivative obtained by the inverse-radius
    chain rule. -/
theorem orbit_hasDerivAt
    (m psi : ℝ → ℝ)
    (B u mp psip : ℝ)
    (hu : u ≠ 0)
    (hm : HasDerivAt m mp u⁻¹)
    (hpsi : HasDerivAt psi psip u⁻¹) :
    HasDerivAt
      (orbitK m psi B)
      (2 * B * Real.exp (-2 * psi u⁻¹) *
        psip / u^2 +
        6 * m u⁻¹ * u^2 -
        2 * mp * u) u := by
  have hx :
      HasDerivAt (fun x : ℝ => x) 1 u :=
    hasDerivAt_id u
  have hi := hx.inv hu
  have hmc := hm.comp u hi
  have hpc := hpsi.comp u hi
  have he := (hpc.const_mul (-2)).exp
  have hmass :=
    (hmc.const_mul 2).mul (hx.pow 3)
  have h := (he.const_mul B).add hmass
  convert h using 1 <;>
    simp [orbitK, Function.comp_def] <;>
    field_simp [hu] <;> ring

/-- Exact physical slack identity, written in
    inverse-radius variables. -/
theorem physical_orbit_slack_identity
    (u m E P C B Z : ℝ)
    (hu : 0 < u)
    (hD : 0 < u⁻¹ - 2 * m) :
    let r := u⁻¹
    let mp := C * r^2 * E
    let psip := C * r^2 * (E + P) /
      (r - 2 * m)
    let Q := 3 * m + C * r^3 * P
    let F := B * Z + 2 * m * u^3 - u^2
    (2 * B * Z * psip / u^2 +
      6 * m * u^2 - 2 * mp * u) / 2 =
        Q * u^2 + psip * F / u^2 := by
  dsimp only
  generalize hden : u⁻¹ - 2 * m = D at *
  have hD0 : D ≠ 0 := hD.ne'
  have hu0 : u ≠ 0 := hu.ne'
  have hrel : D * u = 1 - 2 * m * u := by
    rw [← hden]
    field_simp [hu0]
  field_simp [hu0, hD0] <;>
    ring_nf at * <;>
    linear_combination (-2 * C * u^2 * (E + P)) * hrel

/-- Differential positivity from the exact orbit
    slack identity. -/
theorem orbit_derivative_nonnegative
    (u Q psip F Kp : ℝ)
    (hQ : 0 ≤ Q)
    (hpsi : 0 ≤ psip)
    (hF : 0 ≤ F)
    (hidentity :
      Kp / 2 =
        Q * u^2 + psip * F / u^2) :
    0 ≤ Kp := by
  have hA : 0 ≤ Q * u^2 := by positivity
  have hB : 0 ≤ psip * F / u^2 := by positivity
  linarith

/-- Global monotonicity on the scattering interval. -/
theorem scattering_orbit_monotone
    (K : ℝ → ℝ) (u0 : ℝ)
    (hK : ContinuousOn K (Icc 0 u0))
    (hlocal :
      ∀ u ∈ interior (Icc 0 u0),
        ∃ Kp : ℝ, 0 ≤ Kp ∧
          HasDerivAt K Kp u) :
    MonotoneOn K (Icc 0 u0) := by
  apply monotoneOn_of_deriv_nonneg
    (convex_Icc 0 u0) hK
  · intro u hu
    obtain ⟨Kp, _, hd⟩ := hlocal u hu
    exact hd.differentiableAt.differentiableWithinAt
  · intro u hu
    obtain ⟨Kp, hKp, hd⟩ := hlocal u hu
    rw [hd.deriv]
    exact hKp

/-- Turning-point comparison with the flat orbit. -/
theorem scattering_flat_comparison
    (K : ℝ → ℝ) (u0 : ℝ)
    (hu0 : 0 ≤ u0)
    (hturn : K u0 = u0^2)
    (hmono : MonotoneOn K (Icc 0 u0)) :
    ∀ u ∈ Icc 0 u0,
      K u - u^2 ≤ u0^2 - u^2 := by
  intro u hu
  have hend : u0 ∈ Icc 0 u0 :=
    ⟨hu0, le_rfl⟩
  have h := hmono hu hend hu.2
  rw [hturn] at h
  linarith

/-- Complete differential comparison from the
    exact slack identity and admissibility. -/
theorem nec_scattering_comparison
    (K Q psip : ℝ → ℝ)
    (u0 : ℝ)
    (hu0 : 0 < u0)
    (hK : ContinuousOn K (Icc 0 u0))
    (hturn : K u0 = u0^2)
    (hQ : ∀ u ∈ interior (Icc 0 u0),
      0 ≤ Q u)
    (hpsi : ∀ u ∈ interior (Icc 0 u0),
      0 ≤ psip u)
    (hF : ∀ u ∈ interior (Icc 0 u0),
      0 ≤ K u - u^2)
    (hODE : ∀ u ∈ interior (Icc 0 u0),
      HasDerivAt K
        (2 * (Q u * u^2 +
          psip u * (K u - u^2) / u^2)) u) :
    ∀ u ∈ Icc 0 u0,
      K u - u^2 ≤ u0^2 - u^2 := by
  apply scattering_flat_comparison
    K u0 hu0.le hturn
  apply scattering_orbit_monotone K u0 hK
  intro u hu
  refine ⟨2 * (Q u * u^2 +
    psip u * (K u - u^2) / u^2), ?_, hODE u hu⟩
  have hq := hQ u hu
  have hp := hpsi u hu
  have hf := hF u hu
  positivity

/-- Pointwise inverse-square-root comparison
    for the scattering integrand. -/
theorem scattering_integrand_comparison
    (F G : ℝ)
    (hF : 0 < F)
    (hFG : F ≤ G) :
    1 / Real.sqrt G ≤ 1 / Real.sqrt F := by
  have hG : 0 < G := lt_of_lt_of_le hF hFG
  have hsF : 0 < Real.sqrt F :=
    Real.sqrt_pos.2 hF
  have hsG : 0 < Real.sqrt G :=
    Real.sqrt_pos.2 hG
  exact one_div_le_one_div_of_le
    hsF (Real.sqrt_le_sqrt hFG)

/-- Pointwise scattering integrand dominates
    the corresponding flat-space integrand. -/
theorem scattering_flat_integrand_lower
    (K : ℝ → ℝ)
    (u u0 : ℝ)
    (hF : 0 < K u - u^2)
    (hcompare :
      K u - u^2 ≤ u0^2 - u^2) :
    1 / Real.sqrt (u0^2 - u^2) ≤
      1 / Real.sqrt (K u - u^2) := by
  exact scattering_integrand_comparison
    _ _ hF hcompare

/-- Vanishing differential slack forces both
    contributions to vanish on a strictly
    admissible orbit. -/
theorem inverse_radius_slack_rigidity
    (u Q psip F : ℝ)
    (hu : 0 < u)
    (hQ : 0 ≤ Q)
    (hpsi : 0 ≤ psip)
    (hF : 0 < F)
    (hz :
      Q * u^2 + psip * F / u^2 = 0) :
    Q = 0 ∧ psip = 0 := by
  have hu2 : 0 < u^2 := by positivity
  have hA : 0 ≤ Q * u^2 := by positivity
  have hB : 0 ≤ psip * F / u^2 := by positivity
  have hAz : Q * u^2 = 0 := by linarith
  have hBz : psip * F / u^2 = 0 := by linarith
  constructor
  · rcases mul_eq_zero.mp hAz with h | h
    · exact h
    · exact (hu2.ne' h).elim
  · rcases div_eq_zero_iff.mp hBz with h | h
    · rcases mul_eq_zero.mp h with h | h
      · exact h
      · exact (hF.ne' h).elim
    · exact (hu2.ne' h).elim

end LightBending

#print axioms LightBending.orbit_hasDerivAt
#print axioms LightBending.physical_orbit_slack_identity
#print axioms LightBending.orbit_derivative_nonnegative
#print axioms LightBending.scattering_orbit_monotone
#print axioms LightBending.scattering_flat_comparison
#print axioms LightBending.nec_scattering_comparison
#print axioms LightBending.scattering_integrand_comparison
#print axioms LightBending.scattering_flat_integrand_lower
#print axioms LightBending.inverse_radius_slack_rigidity
