import PositiveFlux

open Set Filter MeasureTheory
open scoped ENNReal

namespace DFMMKC

noncomputable section

theorem radial_signed_quartic_domination
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hN : 0 ≤ N)
    (hL : 0 < L)
    (hf : (4 * abs M + 4)/L ≤ (f r)^2) :
    (f r)^2 ≤ radialSignedEnergy N M L f p r := by
  have hmul :=
    (div_le_iff₀ hL).mp hf
  have hM : 0 ≤ M + abs M := by
    linarith only [neg_le_abs M]
  have habs : 0 ≤ abs M := abs_nonneg M
  have hcoef :
      0 ≤ M/2 + L*(f r)^2/4 - 1 := by
    nlinarith only [hmul, hM, habs]
  have hpot :=
    mul_nonneg hcoef (sq_nonneg (f r))
  have hk : 0 ≤ (p r)^2/(2*r^2) := by
    positivity
  have hn : 0 ≤ N*(f r)^2/(2*r^2) := by
    positivity
  unfold radialSignedEnergy
  nlinarith only [hpot, hk, hn]

theorem radial_eventually_positive_flux_quartic_impossible
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hN : 0 ≤ N)
    (hL : 0 < L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hpos : ∀ r : ℝ, a < r →
      c ≤ f r*p r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialSignedEnergy N M L f p r)
      (Ioi a) volume) :
    False := by
  let B : ℝ := max 1 ((4 * abs M + 4)/L)

  obtain ⟨R, hR, hg⟩ :=
    radial_positive_flux_amplitude_unbounded
      f p a c ha hc hf hpos B

  let S : ℝ := max R 1

  have hRS : R ≤ S := le_max_left _ _
  have h1S : 1 ≤ S := le_max_right _ _

  have hsub : Ici S ⊆ Ioi a := by
    intro r hr
    exact lt_of_lt_of_le hR
      (hRS.trans (show S ≤ r from hr))

  have htail : IntegrableOn
      (fun r : ℝ =>
        r * radialSignedEnergy N M L f p r)
      (Ici S) volume :=
    hE.mono_set hsub

  have hlower : ∀ r ∈ Ici S,
      1 ≤ r * radialSignedEnergy N M L f p r := by
    intro r hr
    have hrS : S ≤ r := hr
    have hrR : R ≤ r := hRS.trans hrS
    have hr1 : 1 ≤ r := h1S.trans hrS
    have hr0 : 0 < r := by linarith
    have hlarge := hg r hrR
    have hf1 : 1 ≤ (f r)^2 :=
      (le_max_left 1 ((4 * abs M + 4)/L)).trans
        hlarge.le
    have hfB : (4 * abs M + 4)/L ≤ (f r)^2 :=
      (le_max_right 1 ((4 * abs M + 4)/L)).trans
        hlarge.le
    have he :=
      radial_signed_quartic_domination
        N M L f p r hr0 hN hL hfB
    have he1 : 1 ≤ radialSignedEnergy N M L f p r :=
      hf1.trans he
    calc
      1 = 1 * 1 := by ring
      _ ≤ r * radialSignedEnergy N M L f p r :=
        mul_le_mul hr1 he1 (by norm_num) hr0.le

  have hconst : IntegrableOn
      (fun _ : ℝ => (1 : ℝ))
      (Ici S) volume := by
    apply htail.mono' aestronglyMeasurable_const
    filter_upwards [ae_restrict_mem measurableSet_Ici]
      with r hr
    rw [Real.norm_eq_abs, abs_one]
    exact hlower r hr

  rw [IntegrableOn, integrable_const_iff,
    isFiniteMeasure_restrict] at hconst
  simp [Real.volume_Ici] at hconst

end

end DFMMKC

#print axioms DFMMKC.radial_signed_quartic_domination
#print axioms DFMMKC.radial_eventually_positive_flux_quartic_impossible
