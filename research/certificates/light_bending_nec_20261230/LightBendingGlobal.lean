import Mathlib
import LightBendingAlgebra

set_option autoImplicit false
set_option maxHeartbeats 400000

open Set

namespace LightBending

/-- Exact integrating-factor differentiation. -/
theorem integrating_factor_derivative
    (psi Q : ℝ → ℝ)
    (r psip Qp S : ℝ)
    (hpsi : HasDerivAt psi psip r)
    (hQ : HasDerivAt Q Qp r)
    (hODE : Qp + psip * Q r = S) :
    HasDerivAt
      (fun x => Real.exp (psi x) * Q x)
      (Real.exp (psi r) * S) r := by
  have h :=
    hpsi.exp.mul hQ
  convert h using 1 <;>
    rw [← hODE] <;> ring

/-- Positivity of the derivative of the weighted
    mass-pressure invariant under the NEC. -/
theorem integrating_factor_derivative_nonnegative
    (psi Q : ℝ → ℝ)
    (r psip Qp f C eta tau : ℝ)
    (hf : 0 < f)
    (hC : 0 ≤ C)
    (heta : 0 ≤ eta)
    (htau : 0 ≤ tau)
    (hpsi : HasDerivAt psi psip r)
    (hQ : HasDerivAt Q Qp r)
    (hODE :
      Qp + psip * Q r =
        C * r^2 * eta / f + 2 * C * r^2 * tau) :
    0 ≤ deriv
      (fun x => Real.exp (psi x) * Q x) r := by
  rw [(integrating_factor_derivative
    psi Q r psip Qp
    (C * r^2 * eta / f + 2 * C * r^2 * tau)
    hpsi hQ hODE).deriv]
  exact mul_nonneg
    (Real.exp_pos _).le
    (integrating_factor_source_nonnegative
      r f C eta tau hf hC heta htau)

/-- Global weighted monotonicity on a radial interval.
    Differentiability is required only in its interior. -/
theorem weighted_mass_pressure_monotone
    (psi Q : ℝ → ℝ)
    (R : ℝ)
    (hpsi : ContinuousOn psi (Icc 0 R))
    (hQ : ContinuousOn Q (Icc 0 R))
    (hlocal :
      ∀ r ∈ interior (Icc 0 R),
        ∃ S : ℝ, 0 ≤ S ∧
          HasDerivAt
            (fun x => Real.exp (psi x) * Q x)
            S r) :
    MonotoneOn
      (fun x => Real.exp (psi x) * Q x)
      (Icc 0 R) := by
  apply monotoneOn_of_deriv_nonneg (convex_Icc 0 R)
  · exact (Real.continuous_exp.comp_continuousOn hpsi).mul hQ
  · intro r hr
    obtain ⟨S, _, hS⟩ := hlocal r hr
    exact hS.differentiableAt.differentiableWithinAt
  · intro r hr
    obtain ⟨S, hS0, hS⟩ := hlocal r hr
    rw [hS.deriv]
    exact hS0

/-- Regular-center initialization implies positivity
    throughout the interval. -/
theorem mass_pressure_nonnegative
    (psi Q : ℝ → ℝ)
    (R : ℝ)
    (hR : 0 ≤ R)
    (hcenter : Q 0 = 0)
    (hmono : MonotoneOn
      (fun x => Real.exp (psi x) * Q x)
      (Icc 0 R)) :
    ∀ r ∈ Icc 0 R, 0 ≤ Q r := by
  intro r hr
  have hz : (0 : ℝ) ∈ Icc 0 R :=
    ⟨le_rfl, hR⟩
  have h := hmono hz hr hr.1
  dsimp only at h
  rw [hcenter, mul_zero] at h
  exact nonneg_of_mul_nonneg_right h (Real.exp_pos _)

/-- Main global NEC mass-pressure theorem.
    The source is derived from the radial and
    tangential NEC, rather than assumed nonnegative. -/
theorem global_nec_mass_pressure_nonnegative
    (psi Q f eta tau psip Qp : ℝ → ℝ)
    (R C : ℝ)
    (hR : 0 ≤ R)
    (hC : 0 ≤ C)
    (hcenter : Q 0 = 0)
    (hpsiCont : ContinuousOn psi (Icc 0 R))
    (hQCont : ContinuousOn Q (Icc 0 R))
    (hf : ∀ r ∈ interior (Icc 0 R), 0 < f r)
    (heta : ∀ r ∈ interior (Icc 0 R), 0 ≤ eta r)
    (htau : ∀ r ∈ interior (Icc 0 R), 0 ≤ tau r)
    (hpsi : ∀ r ∈ interior (Icc 0 R),
      HasDerivAt psi (psip r) r)
    (hQ : ∀ r ∈ interior (Icc 0 R),
      HasDerivAt Q (Qp r) r)
    (hODE : ∀ r ∈ interior (Icc 0 R),
      Qp r + psip r * Q r =
        C * r^2 * eta r / f r +
          2 * C * r^2 * tau r) :
    ∀ r ∈ Icc 0 R, 0 ≤ Q r := by
  apply mass_pressure_nonnegative psi Q R hR hcenter
  apply weighted_mass_pressure_monotone
    psi Q R hpsiCont hQCont
  intro r hr
  refine ⟨Real.exp (psi r) *
    (C * r^2 * eta r / f r +
      2 * C * r^2 * tau r), ?_, ?_⟩
  · exact mul_nonneg (Real.exp_pos _).le
      (integrating_factor_source_nonnegative
        r (f r) C (eta r) (tau r)
        (hf r hr) hC (heta r hr) (htau r hr))
  · exact integrating_factor_derivative
      psi Q r (psip r) (Qp r) _
      (hpsi r hr) (hQ r hr) (hODE r hr)

/-- Vanishing at a radius forces the entire preceding
    weighted invariant to vanish. -/
theorem mass_pressure_backward_rigidity
    (psi Q : ℝ → ℝ)
    (R : ℝ)
    (hR : 0 ≤ R)
    (hcenter : Q 0 = 0)
    (hend : Q R = 0)
    (hmono : MonotoneOn
      (fun x => Real.exp (psi x) * Q x)
      (Icc 0 R)) :
    ∀ r ∈ Icc 0 R, Q r = 0 := by
  intro r hr
  have hz : (0 : ℝ) ∈ Icc 0 R :=
    ⟨le_rfl, hR⟩
  have hRmem : R ∈ Icc 0 R :=
    ⟨hR, le_rfl⟩
  have hlo := hmono hz hr hr.1
  have hhi := hmono hr hRmem hr.2
  dsimp only at hlo hhi
  rw [hcenter, mul_zero] at hlo
  rw [hend, mul_zero] at hhi
  have hzero :
      Real.exp (psi r) * Q r = 0 :=
    le_antisymm hhi hlo
  rcases mul_eq_zero.mp hzero with h | h
  · exact ((Real.exp_pos _).ne' h).elim
  · exact h

/-- A vanishing NEC source forces both NEC
    contributions to vanish at positive radius. -/
theorem nec_source_rigidity
    (r f C eta tau : ℝ)
    (hr : 0 < r)
    (hf : 0 < f)
    (hC : 0 < C)
    (heta : 0 ≤ eta)
    (htau : 0 ≤ tau)
    (hz :
      C * r^2 * eta / f +
        2 * C * r^2 * tau = 0) :
    eta = 0 ∧ tau = 0 := by
  have hA : 0 ≤ C * r^2 * eta / f := by
    positivity
  have hB : 0 ≤ 2 * C * r^2 * tau := by
    positivity
  have hAz : C * r^2 * eta / f = 0 := by
    linarith
  have hBz : 2 * C * r^2 * tau = 0 := by
    linarith
  have hcoefA : 0 < C * r^2 := by positivity
  have hcoefB : 0 < 2 * C * r^2 := by positivity
  constructor
  · rcases div_eq_zero_iff.mp hAz with h | h
    · rcases mul_eq_zero.mp h with h | h
      · exact (hcoefA.ne' h).elim
      · exact h
    · exact (hf.ne' h).elim
  · rcases mul_eq_zero.mp hBz with h | h
    · exact (hcoefB.ne' h).elim
    · exact h

end LightBending

#print axioms LightBending.integrating_factor_derivative
#print axioms LightBending.integrating_factor_derivative_nonnegative
#print axioms LightBending.weighted_mass_pressure_monotone
#print axioms LightBending.mass_pressure_nonnegative
#print axioms LightBending.global_nec_mass_pressure_nonnegative
#print axioms LightBending.mass_pressure_backward_rigidity
#print axioms LightBending.nec_source_rigidity
