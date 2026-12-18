import BackwardPropagation
import FinalAudit

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_signed_energy_negative_mass_nonexistence
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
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
      (Ioi a) volume) :
    ∀ r : ℝ, 0 < r →
      f r = 0 ∧ p r = 0 := by

  have hflux :=
    radial_signed_flux_tends_zero
      N M L f p a ha hN hM hL hf hp hE

  have hquart :=
    radial_quartic_tail_integrable
      N M L f p a ha hN hM hL hf hp hE

  have hdecay :=
    radial_weighted_amplitude_decay
      L f p a ha hL hf hflux hquart

  obtain ⟨R, hR, hcoer⟩ :=
    radial_corrected_energy_eventually_coercive
      N M L f p a ha hM hdecay

  have hR0 : 0 < R := ha.trans hR

  have htail :=
    radial_corrected_energy_tail_vanishing
      N M L f p a R ha hR0 hN hM hL
      hf hp hE hcoer

  let b : ℝ := R+1

  have hRb : R < b := by
    dsimp [b]
    linarith

  have hb : 0 < b := hR0.trans hRb

  obtain ⟨_, hfb, hpb⟩ := htail b hRb

  intro r hr

  by_cases hrb : r ≤ b

  · exact radial_zero_propagates_backward
      N M L f p b hb hL hf hp hfb hpb
      r hr hrb

  · have hbr : b < r := lt_of_not_ge hrb
    exact (htail r (hRb.trans hbr)).2

theorem radial_signed_energy_nonexistence
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (hN : 0 < N)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r+M*r*f r+L*r*(f r)^3) r)
    (hW : AEStronglyMeasurable
      (radialLogEnergy N M L f p) volume)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r*radialSignedEnergy N M L f p r)
      (Ioi (0 : ℝ)) volume) :
    ∀ r : ℝ, 0 < r →
      f r = 0 := by

  by_cases hM : M < 0

  · have hsub :
        Ioi (1 : ℝ) ⊆ Ioi (0 : ℝ) := by
      intro r hr
      exact lt_trans (by norm_num : (0 : ℝ) < 1) hr

    have htail :
        IntegrableOn
          (fun r : ℝ =>
            r*radialSignedEnergy N M L f p r)
          (Ioi (1 : ℝ)) volume :=
      hE.mono_set hsub

    have hz :=
      radial_signed_energy_negative_mass_nonexistence
        N M L f p 1 (by norm_num)
        hN.le hM hL hf hp htail

    intro r hr
    exact (hz r hr).1

  · have hM0 : 0 ≤ M := le_of_not_gt hM

    have heq :
        (fun r : ℝ =>
          r*radialSignedEnergy N M L f p r) =
        (fun r : ℝ =>
          r*radialPositiveEnergy N M L f p r) := by

      funext r
      unfold radialSignedEnergy radialPositiveEnergy
      simp only [abs_of_nonneg hM0]

    have hpositive :
        IntegrableOn
          (fun r : ℝ =>
            r*radialPositiveEnergy N M L f p r)
          (Ioi (0 : ℝ)) volume := by
      rw [← heq]
      exact hE

    exact radial_physical_finite_energy_nonexistence
      N M L f p hN hL hf hp hW hpositive

end

end DFMMKC

#print DFMMKC.radial_signed_energy_negative_mass_nonexistence
#print DFMMKC.radial_signed_energy_nonexistence

#print axioms DFMMKC.radial_signed_energy_negative_mass_nonexistence
#print axioms DFMMKC.radial_signed_energy_nonexistence
