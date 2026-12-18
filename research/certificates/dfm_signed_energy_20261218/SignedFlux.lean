import Mathlib

namespace DFMMKC

noncomputable section

def radialSignedEnergy
    (N M L : ℝ) (f p : ℝ → ℝ) (r : ℝ) : ℝ :=
  (p r)^2 / (2*r^2) +
  N*(f r)^2 / (2*r^2) +
  M*(f r)^2 / 2 +
  L*(f r)^4 / 4

theorem radial_signed_flux_derivative
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hf : HasDerivAt f (p r/r) r)
    (hp : HasDerivAt p
      (N*f r/r + M*r*f r + L*r*(f r)^3) r) :
    HasDerivAt
      (fun x => f x * p x)
      (2*r*radialSignedEnergy N M L f p r +
        L*r*(f r)^4/2) r := by
  have h := hf.mul hp
  convert h using 1
  unfold radialSignedEnergy
  field_simp [ne_of_gt hr]
  <;> ring

theorem radial_signed_energy_eq_positive
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hM : 0 ≤ M) :
    radialSignedEnergy N M L f p r =
      (p r)^2 / (2*r^2) +
      N*(f r)^2 / (2*r^2) +
      abs M *(f r)^2 / 2 +
      L*(f r)^4 / 4 := by
  simp [radialSignedEnergy, abs_of_nonneg hM]

end

end DFMMKC

#print axioms DFMMKC.radial_signed_flux_derivative
#print axioms DFMMKC.radial_signed_energy_eq_positive
