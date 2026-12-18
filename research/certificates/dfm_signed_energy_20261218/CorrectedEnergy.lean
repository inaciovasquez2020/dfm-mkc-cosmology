import WeightedAmplitudeDecay

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

def radialCorrectedEnergy
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ) : ℝ :=
  (p r + f r/2)^2/(2*r) +
    (-M*r/2 + (1/4-N)/(2*r))*(f r)^2 -
    L*r*(f r)^4/4

theorem radial_corrected_energy_derivative
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hf : HasDerivAt f (p r/r) r)
    (hp : HasDerivAt p
      (N*f r/r + M*r*f r + L*r*(f r)^3) r) :
    HasDerivAt
      (radialCorrectedEnergy N M L f p)
      ((N-1/4)*(f r)^2/r^2 +
        L*(f r)^4/4) r := by

  have hx :
      HasDerivAt (fun x : ℝ => x) 1 r :=
    hasDerivAt_id r

  have hden :
      HasDerivAt (fun x : ℝ => 2*x) (2*1) r :=
    hx.const_mul 2

  have hden0 : 2*r ≠ 0 := by
    positivity

  have hsum := hp.add (hf.div_const 2)

  have hfirst :=
    (hsum.pow 2).div hden hden0

  have hlinear :=
    (hx.const_mul (-M)).div_const 2

  have hangular :=
    (hasDerivAt_const r (1/4-N)).div
      hden hden0

  have hsecond :=
    (hlinear.add hangular).mul (hf.pow 2)

  have hthird :=
    ((hx.const_mul L).mul (hf.pow 4)).div_const 4

  have hall :=
    (hfirst.add hsecond).sub hthird

  unfold radialCorrectedEnergy

  convert hall using 1 <;>
    simp only [Pi.add_apply, Pi.sub_apply,
      Pi.mul_apply, Pi.div_apply, Pi.pow_apply] <;>
    field_simp [ne_of_gt hr] <;> ring

end

end DFMMKC

#print axioms DFMMKC.radial_corrected_energy_derivative
