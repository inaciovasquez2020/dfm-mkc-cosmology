import EnergyIntegratingFactor

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_corrected_energy_add_signed
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r) :
    radialCorrectedEnergy N M L f p r +
      r*radialSignedEnergy N M L f p r =
        (p r)^2/r +
        f r*p r/(2*r) +
        (f r)^2/(4*r) := by
  unfold radialCorrectedEnergy radialSignedEnergy
  field_simp [ne_of_gt hr] <;> ring

theorem radial_corrected_energy_sub_signed
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r) :
    radialCorrectedEnergy N M L f p r -
      r*radialSignedEnergy N M L f p r =
        (-M-N/r^2-L*(f r)^2/2)*
          (r*(f r)^2) +
        f r*p r/(2*r) +
        (f r)^2/(4*r) := by
  unfold radialCorrectedEnergy radialSignedEnergy
  field_simp [ne_of_gt hr] <;> ring

theorem radial_positive_energy_forces_flux_square
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r c : ℝ)
    (hr : 0 < r)
    (hc : 0 < c)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hQ : c ≤
      radialCorrectedEnergy N M L f p r)
    (hS : abs
      (r*radialSignedEnergy N M L f p r) ≤ c/4)
    (herror :
      f r*p r/(2*r)+(f r)^2/(4*r) ≤ c/4) :
    c^2/(4*(-M)) ≤ (f r*p r)^2 := by

  have hμ : 0 < -M := by linarith

  have hSbounds := abs_le.mp hS

  have hadd :=
    radial_corrected_energy_add_signed
      N M L f p r hr

  have hsub :=
    radial_corrected_energy_sub_signed
      N M L f p r hr

  have hpbound :
      c/2 ≤ (p r)^2/r := by
    linarith only [
      hQ, hSbounds.1, hadd, herror]

  have hangular : 0 ≤ N/r^2 := by
    positivity

  have hquart : 0 ≤ L*(f r)^2/2 := by
    positivity

  have hcoef :
      -M-N/r^2-L*(f r)^2/2 ≤ -M := by
    linarith

  have hfnonneg : 0 ≤ r*(f r)^2 := by
    positivity

  have hmul :=
    mul_le_mul_of_nonneg_right
      hcoef hfnonneg

  have hfbound :
      c/2 ≤ (-M)*(r*(f r)^2) := by
    linarith only [
      hQ, hSbounds.2, hsub, herror, hmul]

  have hfbound' :
      c/(2*(-M)) ≤ r*(f r)^2 := by
    apply (div_le_iff₀
      (show 0 < 2*(-M) by positivity)).2
    nlinarith only [hfbound]

  have hleft : 0 ≤ c/2 := by positivity

  have hprod :=
    mul_le_mul hpbound hfbound'
      (show 0 ≤ c/(2*(-M)) by positivity)
      (show 0 ≤ (p r)^2/r by positivity)

  have heleft :
      c/2*(c/(2*(-M))) =
        c^2/(4*(-M)) := by
    field_simp [ne_of_lt hM] <;> ring

  have heright :
      (p r)^2/r*(r*(f r)^2) =
        (f r*p r)^2 := by
    field_simp [ne_of_gt hr] <;> ring

  rw [heleft, heright] at hprod

  exact hprod

end

end DFMMKC

#print axioms DFMMKC.radial_corrected_energy_add_signed
#print axioms DFMMKC.radial_corrected_energy_sub_signed
#print axioms DFMMKC.radial_positive_energy_forces_flux_square
