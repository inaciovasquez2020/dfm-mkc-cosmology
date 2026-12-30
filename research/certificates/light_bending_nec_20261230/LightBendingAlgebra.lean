import Mathlib

set_option autoImplicit false
set_option maxHeartbeats 400000

namespace LightBending

/-- Denominator-cleared mass-pressure identity.
    C represents 4π and D represents r - 2m.
    The conservation and mass equations have been
    substituted explicitly. -/
theorem mass_pressure_differential_identity
    (r m E P T C : ℝ) :
    let D := r - 2 * m
    let eta := E + P
    let tau := E + T
    let Q := 3 * m + C * r^3 * P
    let mp := C * r^2 * E
    let nuNum := m + C * r^3 * P
    let psiNum := C * r^2 * eta
    let pPrimeNum := -eta * nuNum + 2 * D * (T - P)
    let qPrimeScaled :=
      3 * mp * r * D +
      3 * C * r^2 * P * r * D +
      C * r^3 * pPrimeNum
    qPrimeScaled + r * psiNum * Q =
      C * r^4 * eta + 2 * C * r^3 * D * tau := by
  dsimp
  ring

/-- Denominator-cleared redshift decomposition. -/
theorem redshift_decomposition
    (r m E P C : ℝ) :
    m + C * r^3 * P =
      m - r * (C * r^2 * E) +
      r * (C * r^2 * (E + P)) := by
  ring

/-- Algebraic optical-slope identity. -/
theorem optical_slope_identity
    (r m P C : ℝ) :
    (r - 2 * m) - (m + C * r^3 * P) =
      r - (3 * m + C * r^3 * P) := by
  ring

/-- Denominator-cleared exact orbit-slack identity.
    Z represents exp(-2ψ) and B represents b⁻². -/
theorem exact_orbit_slack_identity
    (r m E P C Z B : ℝ) :
    let D := r - 2 * m
    let Q := 3 * m + C * r^3 * P
    let mp := C * r^2 * E
    let psiNum := C * r^2 * (E + P)
    let Fscaled := r^3 * Z * B - D
    r^4 * psiNum * Z * B + D * (3 * m - r * mp) =
      D * Q + r * psiNum * Fscaled := by
  dsimp
  ring

/-- Radial NEC saturation reduction. -/
theorem saturated_nec_invariant
    (r m E C : ℝ) :
    3 * m + C * r^3 * (-E) =
      3 * m - r * (C * r^2 * E) := by
  ring

/-- Mass-pressure decomposition for arbitrary NEC slack. -/
theorem rigidity_mass_identity
    (r m E P C : ℝ) :
    3 * m + C * r^3 * P =
      3 * m - r * (C * r^2 * E) +
      C * r^3 * (E + P) := by
  ring

/-- Numerator of the metric derivative. -/
theorem metric_derivative_identity
    (r m E C : ℝ) :
    r * (1 - 2 * (C * r^2 * E)) -
      (r - 2 * m) =
      2 * (m - r * (C * r^2 * E)) := by
  ring

/-- The NEC source in the integrating-factor equation
    is nonnegative. -/
theorem integrating_factor_source_nonnegative
    (r f C eta tau : ℝ)
    (hf : 0 < f)
    (hC : 0 ≤ C)
    (heta : 0 ≤ eta)
    (htau : 0 ≤ tau) :
    0 ≤ C * r^2 * eta / f + 2 * C * r^2 * tau := by
  positivity

/-- Nonnegative mass-pressure invariant and radial NEC
    slack imply nonnegative orbit derivative. -/
theorem orbit_slack_nonnegative
    (r Q psip F : ℝ)
    (hQ : 0 ≤ Q)
    (hpsi : 0 ≤ psip)
    (hF : 0 ≤ F) :
    0 ≤ Q / r^2 + r^2 * psip * F := by
  positivity

/-- Equality in the orbit-slack expression forces both
    contributions to vanish on an interior orbit. -/
theorem orbit_slack_rigidity
    (r Q psip F : ℝ)
    (hr : 0 < r)
    (hQ : 0 ≤ Q)
    (hpsi : 0 ≤ psip)
    (hF : 0 < F)
    (heq : Q / r^2 + r^2 * psip * F = 0) :
    Q = 0 ∧ psip = 0 := by
  have hR : 0 < r^2 := by positivity
  have hA : 0 ≤ Q / r^2 := by positivity
  have hB : 0 ≤ r^2 * psip * F := by positivity
  have hAz : Q / r^2 = 0 := by linarith
  have hBz : r^2 * psip * F = 0 := by linarith
  constructor
  · rcases div_eq_zero_iff.mp hAz with h | h
    · exact h
    · exact (hR.ne' h).elim
  · rcases mul_eq_zero.mp hBz with h | h
    · rcases mul_eq_zero.mp h with h | h
      · exact (hR.ne' h).elim
      · exact h
    · exact (hF.ne' h).elim

end LightBending

#print axioms LightBending.mass_pressure_differential_identity
#print axioms LightBending.redshift_decomposition
#print axioms LightBending.optical_slope_identity
#print axioms LightBending.exact_orbit_slack_identity
#print axioms LightBending.saturated_nec_invariant
#print axioms LightBending.rigidity_mass_identity
#print axioms LightBending.metric_derivative_identity
#print axioms LightBending.integrating_factor_source_nonnegative
#print axioms LightBending.orbit_slack_nonnegative
#print axioms LightBending.orbit_slack_rigidity
