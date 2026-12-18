import EnergyCoercivity

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

def radialEnergyLossConstant (N M : ℝ) : ℝ :=
  4 * max (1/4-N) 0 / (-M)

theorem radial_energy_loss_constant_nonneg
    (N M : ℝ)
    (hM : M < 0) :
    0 ≤ radialEnergyLossConstant N M := by
  have hμ : 0 < -M := by linarith
  have hd : 0 ≤ max (1/4-N) 0 :=
    le_max_right _ _
  unfold radialEnergyLossConstant
  positivity

theorem radial_corrected_energy_differential_lower_bound
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hcoer :
      (p r+f r/2)^2/(2*r) +
        (-M)*r*(f r)^2/4 ≤
        radialCorrectedEnergy N M L f p r) :
    -(radialEnergyLossConstant N M) *
        radialCorrectedEnergy N M L f p r/r^3 ≤
      (N-1/4)*(f r)^2/r^2 +
        L*(f r)^4/4 := by

  let d : ℝ := max (1/4-N) 0
  let Q : ℝ := radialCorrectedEnergy N M L f p r

  have hμ : 0 < -M := by linarith

  have hd : 0 ≤ d := by
    dsimp [d]
    exact le_max_right _ _

  have hNd : 1/4-N ≤ d := by
    dsimp [d]
    exact le_max_left _ _

  have hk :
      0 ≤ (p r+f r/2)^2/(2*r) := by
    positivity

  have hq :
      (-M)*r*(f r)^2/4 ≤ Q := by
    change
      (p r+f r/2)^2/(2*r) +
        (-M)*r*(f r)^2/4 ≤ Q at hcoer
    linarith

  have hQ :
      r*(f r)^2 ≤ 4*Q/(-M) := by
    apply (le_div_iff₀ hμ).2
    nlinarith only [hq]

  have hscale :
      d*(r*(f r)^2) ≤
        d*(4*Q/(-M)) :=
    mul_le_mul_of_nonneg_left hQ hd

  have hr3 : 0 < r^3 := by positivity

  have hdiv :=
    div_le_div_of_nonneg_right hscale hr3.le

  have hleft :
      d*(r*(f r)^2)/r^3 =
        d*(f r)^2/r^2 := by
    field_simp [ne_of_gt hr] <;> ring

  have hright :
      d*(4*Q/(-M))/r^3 =
        radialEnergyLossConstant N M*Q/r^3 := by
    unfold radialEnergyLossConstant
    dsimp [d]
    ring

  rw [hleft, hright] at hdiv

  have hcoef :
      -d ≤ N-1/4 := by linarith

  have hf2 :
      0 ≤ (f r)^2/r^2 := by positivity

  have hterm :=
    mul_le_mul_of_nonneg_right hcoef hf2

  have hquart :
      0 ≤ L*(f r)^4/4 := by positivity

  change
    -(radialEnergyLossConstant N M)*Q/r^3 ≤
      (N-1/4)*(f r)^2/r^2 +
        L*(f r)^4/4

  calc
    -(radialEnergyLossConstant N M)*Q/r^3
        = -(radialEnergyLossConstant N M*Q/r^3) := by
          ring
    _ ≤ -(d*(f r)^2/r^2) := neg_le_neg hdiv
    _ = (-d)*((f r)^2/r^2) := by ring
    _ ≤ (N-1/4)*((f r)^2/r^2) := hterm
    _ = (N-1/4)*(f r)^2/r^2 := by ring
    _ ≤ (N-1/4)*(f r)^2/r^2 +
          L*(f r)^4/4 := by linarith

end

end DFMMKC

#print axioms DFMMKC.radial_energy_loss_constant_nonneg
#print axioms DFMMKC.radial_corrected_energy_differential_lower_bound
