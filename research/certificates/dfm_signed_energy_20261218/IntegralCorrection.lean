import FluxConvergence

open Set Filter MeasureTheory

namespace DFMMKC

noncomputable section

theorem radial_corrected_flux_derivative
    (N M L : ℝ)
    (f p C : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hf : HasDerivAt f (p r/r) r)
    (hp : HasDerivAt p
      (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hC : HasDerivAt C
      (2*r*radialSignedEnergy N M L f p r) r) :
    HasDerivAt
      (fun x => f x*p x-C x)
      (L*r*(f r)^4/2) r := by
  have hF :=
    radial_signed_flux_derivative
      N M L f p r hr hf hp
  convert hF.sub hC using 1 <;> ring

theorem radial_corrected_flux_monotone
    (N M L : ℝ)
    (f p C : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hC : ∀ r : ℝ, a < r →
      HasDerivAt C
        (2*r*radialSignedEnergy N M L f p r) r) :
    MonotoneOn
      (fun r => f r*p r-C r) (Ioi a) := by
  have hd : ∀ r : ℝ, a < r →
      HasDerivAt
        (fun x => f x*p x-C x)
        (L*r*(f r)^4/2) r := by
    intro r hr
    have hr0 : 0 < r := ha.trans hr
    exact radial_corrected_flux_derivative
      N M L f p C r hr0
      (hf r hr0) (hp r hr0) (hC r hr)

  apply monotoneOn_of_deriv_nonneg (convex_Ioi a)
  · intro r hr
    exact (hd r hr).continuousAt.continuousWithinAt
  · intro r hr
    have hr' : r ∈ Ioi a := interior_subset hr
    exact (hd r hr').differentiableAt.differentiableWithinAt
  · intro r hr
    have hr' : r ∈ Ioi a := interior_subset hr
    have hr0 : 0 < r := ha.trans hr'
    rw [(hd r hr').deriv]
    positivity

theorem radial_signed_flux_convergence_of_primitive
    (N M L : ℝ)
    (f p C : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialSignedEnergy N M L f p r)
      (Ioi a) volume)
    (hC : ∀ r : ℝ, a < r →
      HasDerivAt C
        (2*r*radialSignedEnergy N M L f p r) r)
    (hcauchy : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ x y : ℝ, A < x → A < y →
          abs (C x-C y) < ε) :
    ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε := by
  exact radial_signed_flux_convergence_of_correction
    N M L f p C a ha hN hM hL hf hp hE
    (radial_corrected_flux_monotone
      N M L f p C a ha hL hf hp hC)
    hcauchy

end

end DFMMKC

#print axioms DFMMKC.radial_corrected_flux_derivative
#print axioms DFMMKC.radial_corrected_flux_monotone
#print axioms DFMMKC.radial_signed_flux_convergence_of_primitive
