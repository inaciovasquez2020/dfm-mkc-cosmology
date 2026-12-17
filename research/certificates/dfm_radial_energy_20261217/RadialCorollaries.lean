import FinalAudit

namespace DFMMKC
open MeasureTheory Set
noncomputable section

/-- The radial ODE gives continuity on the positive axis, which suffices
after composition with exp. No regularity at zero is required. -/
theorem radial_positive_energy_ode_nonexistence
    (N M L : ℝ) (f p : ℝ → ℝ)
    (hN : 0 < N) (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r / r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialPositiveEnergy N M L f p r)
      (Ioi (0 : ℝ)) volume) :
    ∀ r : ℝ, 0 < r → f r = 0 := by
  have cf : Continuous (fun t : ℝ => f (Real.exp t)) := by
    apply continuous_iff_continuousAt.mpr
    intro t
    exact (hf _ (Real.exp_pos t)).continuousAt.comp
      (Real.continuous_exp.continuousAt)
  have cp : Continuous (fun t : ℝ => p (Real.exp t)) := by
    apply continuous_iff_continuousAt.mpr
    intro t
    exact (hp _ (Real.exp_pos t)).continuousAt.comp
      (Real.continuous_exp.continuousAt)
  have cw : Continuous (radialLogEnergy N M L f p) := by
    unfold radialLogEnergy
    have c (a : ℝ) : Continuous (fun _ : ℝ => a) := continuous_const
    exact ((((c 4).mul (cp.pow 2)).add
      ((c (2+2*N)).mul (cf.pow 2))).add
      (((c (2 * |M|)).mul (Real.continuous_exp.pow 2)).mul (cf.pow 2))).add
      (((c L).mul (Real.continuous_exp.pow 2)).mul (cf.pow 4))
  exact radial_physical_finite_energy_nonexistence N M L f p hN hL hf hp
    cw.aestronglyMeasurable hE

def radialSignedEnergy (N M L : ℝ) (f p : ℝ → ℝ) (r : ℝ) : ℝ :=
  (p r)^2 / (2*r^2) + N*(f r)^2 / (2*r^2) +
  M*(f r)^2 / 2 + L*(f r)^4 / 4

theorem radial_signed_energy_nonexistence_of_nonneg
    (N M L : ℝ) (f p : ℝ → ℝ)
    (hN : 0 < N) (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r / r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hM : 0 ≤ M)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialSignedEnergy N M L f p r)
      (Ioi (0 : ℝ)) volume) :
    ∀ r : ℝ, 0 < r → f r = 0 := by
  refine radial_positive_energy_ode_nonexistence N M L f p hN hL hf hp ?_
  simpa only [radialPositiveEnergy, radialSignedEnergy, abs_of_nonneg hM] using hE

end
end DFMMKC

#print axioms DFMMKC.radial_positive_energy_ode_nonexistence
#print axioms DFMMKC.radial_signed_energy_nonexistence_of_nonneg
