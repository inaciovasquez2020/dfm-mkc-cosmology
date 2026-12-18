import CorrectedEnergy

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_corrected_energy_coercive
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hM : M < 0)
    (hamp : L*(f r)^2 ≤ -M/2)
    (hang : N ≤ (-M)*r^2/4) :
    (p r+f r/2)^2/(2*r) +
      (-M)*r*(f r)^2/4 ≤
      radialCorrectedEnergy N M L f p r := by

  have hq :
      L*r*(f r)^4/4 ≤
        (-M)*r*(f r)^2/8 := by
    have h :=
      mul_le_mul_of_nonneg_right
        hamp
        (show 0 ≤ r*(f r)^2 by positivity)
    nlinarith only [h]

  have hn :
      N/(2*r) ≤ (-M)*r/8 := by
    apply (div_le_iff₀
      (show 0 < 2*r by positivity)).2
    nlinarith only [hang]

  have hangular :
      (1/4-N)/(2*r) ≥ M*r/8 := by
    have hpos : 0 ≤ (1/4 : ℝ)/(2*r) := by
      positivity
    have he :
        (1/4-N)/(2*r) =
          (1/4 : ℝ)/(2*r)-N/(2*r) := by
      ring
    rw [he]
    linarith

  have hangular' :=
    mul_le_mul_of_nonneg_right
      hangular (sq_nonneg (f r))

  unfold radialCorrectedEnergy
  nlinarith only [hq, hangular']

theorem radial_corrected_energy_eventually_coercive
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
    (hM : M < 0)
    (hdecay : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          L*(f r)^2 < ε) :
    ∃ R : ℝ, a < R ∧
      ∀ r : ℝ, R < r →
        (p r+f r/2)^2/(2*r) +
          (-M)*r*(f r)^2/4 ≤
          radialCorrectedEnergy N M L f p r := by

  have hμ : 0 < -M := by linarith
  have hε : 0 < -M/2 := by positivity

  obtain ⟨A, hA, hsmall⟩ :=
    hdecay (-M/2) hε

  let B : ℝ := max 1 (4*N/(-M))
  let R : ℝ := max A B

  have hAR : A ≤ R := le_max_left _ _
  have hBR : B ≤ R := le_max_right _ _

  refine ⟨R, hA.trans_le hAR, ?_⟩

  intro r hr

  have hAr : A < r := hAR.trans_lt hr
  have hBr : B < r := hBR.trans_lt hr

  have h1B : 1 ≤ B := le_max_left _ _
  have h1r : 1 ≤ r := h1B.trans hBr.le
  have hr0 : 0 < r := by linarith

  have hNB : 4*N/(-M) ≤ B :=
    le_max_right _ _

  have hNr : 4*N/(-M) ≤ r :=
    hNB.trans hBr.le

  have hmul :=
    (div_le_iff₀ hμ).1 hNr

  have hsq : r ≤ r^2 := by
    nlinarith only [
      mul_nonneg hr0.le
        (sub_nonneg.mpr h1r)]

  have hsq' :=
    mul_le_mul_of_nonneg_left
      hsq hμ.le

  have hang :
      N ≤ (-M)*r^2/4 := by
    nlinarith only [hmul, hsq']

  exact radial_corrected_energy_coercive
    N M L f p r hr0 hM
    (hsmall r hAr).le hang

end

end DFMMKC

#print axioms DFMMKC.radial_corrected_energy_coercive
#print axioms DFMMKC.radial_corrected_energy_eventually_coercive
