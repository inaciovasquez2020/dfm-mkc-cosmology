import EnergyContradictionAlgebra

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem integrable_tail_exists_small_value
    (g : ℝ → ℝ)
    (a B ε : ℝ)
    (hε : 0 < ε)
    (hg : IntegrableOn g (Ioi a) volume) :
    ∃ r : ℝ, B < r ∧ abs (g r) < ε := by

  by_contra hn

  push_neg at hn

  let S : ℝ := max a B + 1

  have haS : a < S := by
    dsimp [S]
    have h := le_max_left a B
    linarith

  have hBS : B < S := by
    dsimp [S]
    have h := le_max_right a B
    linarith

  have hsub : Ici S ⊆ Ioi a := by
    intro r hr
    exact haS.trans_le hr

  have htail :
      IntegrableOn g (Ici S) volume :=
    hg.mono_set hsub

  have hconst :
      IntegrableOn
        (fun _ : ℝ => ε) (Ici S) volume := by
    apply htail.abs.mono' aestronglyMeasurable_const
    filter_upwards
      [ae_restrict_mem measurableSet_Ici]
      with r hr
    rw [Real.norm_eq_abs, abs_of_pos hε]
    exact hn r (hBS.trans_le hr)

  rw [IntegrableOn, integrable_const_iff,
    isFiniteMeasure_restrict] at hconst

  simp [ne_of_gt hε, Real.volume_Ici] at hconst

theorem radial_persistent_energy_impossible
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a x c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r*radialSignedEnergy N M L f p r)
      (Ioi a) volume)
    (hflux : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε)
    (hamp : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          (f r)^2/r < ε)
    (hQ : ∀ r : ℝ, x ≤ r →
      c ≤ radialCorrectedEnergy N M L f p r) :
    False := by

  let k : ℝ := c^2/(4*(-M))

  have hμ : 0 < -M := by linarith

  have hk : 0 < k := by
    dsimp [k]
    positivity

  let δ : ℝ := min (c/4) (min 1 k)

  have hδ : 0 < δ := by
    dsimp [δ]
    exact lt_min (by positivity)
      (lt_min (by norm_num) hk)

  have hδc : δ ≤ c/4 :=
    min_le_left _ _

  have hδ1 : δ ≤ 1 :=
    (min_le_right _ _).trans
      (min_le_left _ _)

  have hδk : δ ≤ k :=
    (min_le_right _ _).trans
      (min_le_right _ _)

  obtain ⟨A, hA, hF⟩ := hflux δ hδ
  obtain ⟨D, hD, hAmp⟩ := hamp (c/2)
    (by positivity)

  let B : ℝ := max x (max A (max D 1))

  obtain ⟨r, hrB, hS⟩ :=
    integrable_tail_exists_small_value
      (fun t : ℝ =>
        t*radialSignedEnergy N M L f p t)
      a B (c/4) (by positivity) hE

  have hxr : x < r :=
    (le_max_left _ _ : x ≤ B).trans_lt hrB

  have hAr : A < r := by
    have hAB : A ≤ B :=
      (le_max_left A (max D 1)).trans
        (le_max_right x _)
    exact hAB.trans_lt hrB

  have hDr : D < r := by
    have hDB : D ≤ B :=
      (le_max_left D 1).trans
        ((le_max_right A _).trans
          (le_max_right x _))
    exact hDB.trans_lt hrB

  have h1r : 1 < r := by
    have h1B : (1 : ℝ) ≤ B :=
      (le_max_right D 1).trans
        ((le_max_right A _).trans
          (le_max_right x _))
    exact h1B.trans_lt hrB

  have hr : 0 < r := by linarith

  have hFsmall := hF r hAr
  have hAsmall := hAmp r hDr

  have hFc : f r*p r ≤ c/4 :=
    (le_abs_self _).trans
      (hFsmall.le.trans hδc)

  have hden : 0 < 2*r := by positivity

  have herror1 :
      f r*p r/(2*r) ≤ c/8 := by
    apply (div_le_iff₀ hden).2
    nlinarith only [
      hFc,
      mul_nonneg hc.le
        (sub_nonneg.mpr h1r.le)]

  have herror2 :
      (f r)^2/(4*r) ≤ c/8 := by
    have he :
        (f r)^2/(4*r) =
          ((f r)^2/r)/4 := by ring
    rw [he]
    linarith only [hAsmall]

  have herror :
      f r*p r/(2*r)+(f r)^2/(4*r)
        ≤ c/4 := by
    linarith only [herror1, herror2]

  have hforced :=
    radial_positive_energy_forces_flux_square
      N M L f p r c hr hc hN hM hL
      (hQ r hxr.le) hS.le herror

  have hforced' : k ≤ (f r*p r)^2 :=
    hforced

  have hAbs1 : abs (f r*p r) ≤ 1 :=
    hFsmall.le.trans hδ1

  have hAbsk : abs (f r*p r) < k :=
    hFsmall.trans_le hδk

  have hsq :
      (abs (f r*p r))^2 ≤
        abs (f r*p r) := by
    nlinarith only [
      mul_nonneg (abs_nonneg (f r*p r))
        (sub_nonneg.mpr hAbs1)]

  rw [sq_abs] at hsq

  exact (not_lt_of_ge hforced')
    (hsq.trans_lt hAbsk)

theorem radial_corrected_energy_tail_vanishing
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a R : ℝ)
    (ha : 0 < a)
    (hR : 0 < R)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r+M*r*f r+L*r*(f r)^3) r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r*radialSignedEnergy N M L f p r)
      (Ioi a) volume)
    (hcoer : ∀ r : ℝ, R < r →
      (p r+f r/2)^2/(2*r) +
        (-M)*r*(f r)^2/4 ≤
        radialCorrectedEnergy N M L f p r) :
    ∀ r : ℝ, R < r →
      radialCorrectedEnergy N M L f p r = 0 ∧
      f r = 0 ∧ p r = 0 := by

  have hflux :=
    radial_signed_flux_tends_zero
      N M L f p a ha hN hM hL hf hp hE

  have hamp :=
    radial_amplitude_sublinear_of_flux
      f p a ha hf hflux

  intro r hr

  have hr0 : 0 < r := hR.trans hr
  have hμ : 0 < -M := by linarith

  have hk :
      0 ≤ (p r+f r/2)^2/(2*r) := by
    positivity

  have hfpart :
      0 ≤ (-M)*r*(f r)^2/4 := by
    positivity

  have hnonneg :
      0 ≤ radialCorrectedEnergy N M L f p r :=
    (add_nonneg hk hfpart).trans (hcoer r hr)

  have hzero :
      radialCorrectedEnergy N M L f p r = 0 := by
    by_contra hn

    have hpos :
        0 < radialCorrectedEnergy N M L f p r :=
      lt_of_le_of_ne hnonneg (Ne.symm hn)

    obtain ⟨c, hc, hbound⟩ :=
      radial_corrected_energy_lower_bound
        N M L f p R hR hM hL hf hp hcoer
        r hr hpos

    exact radial_persistent_energy_impossible
      N M L f p a r c ha hc hN hM hL
      hE hflux hamp hbound

  have hsum := hcoer r hr
  rw [hzero] at hsum

  have hfzero : (-M)*r*(f r)^2/4 = 0 := by
    linarith only [hsum, hk, hfpart]

  have hf0 : f r = 0 := by
    by_contra hn
    have hpos : 0 < (-M)*r*(f r)^2/4 := by
      positivity
    linarith only [hpos, hfzero]

  have hpzero : (p r+f r/2)^2/(2*r) = 0 := by
    linarith only [hsum, hk, hfpart]

  rw [hf0] at hpzero
  simp only [zero_div, add_zero] at hpzero

  have hp0 : p r = 0 := by
    by_contra hn
    have hpos : 0 < (p r)^2/(2*r) := by
      positivity
    linarith only [hpos, hpzero]

  exact ⟨hzero, hf0, hp0⟩

end

end DFMMKC

#print axioms DFMMKC.integrable_tail_exists_small_value
#print axioms DFMMKC.radial_persistent_energy_impossible
#print axioms DFMMKC.radial_corrected_energy_tail_vanishing
