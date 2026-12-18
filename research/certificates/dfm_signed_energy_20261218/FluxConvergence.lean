import ZeroQuarticExclusion

open Set Filter MeasureTheory

namespace DFMMKC

noncomputable section

theorem corrected_monotone_flux_convergence
    (F C : ℝ → ℝ)
    (a : ℝ)
    (hmono : MonotoneOn
      (fun r => F r - C r) (Ioi a))
    (hcauchy : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ x y : ℝ, A < x → A < y →
          abs (C x - C y) < ε)
    (hnegative : ∀ A c : ℝ,
      a < A → 0 < c →
      ¬ (∀ r : ℝ, A < r → F r ≤ -c))
    (hpositive : ∀ A c : ℝ,
      a < A → 0 < c →
      ¬ (∀ r : ℝ, A < r → c ≤ F r)) :
    ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r → abs (F r) < ε := by
  intro ε hε

  have hhalf : 0 < ε/2 := by positivity

  obtain ⟨A, hA, hC⟩ :=
    hcauchy (ε/2) hhalf

  have hupper : ∀ x : ℝ, A < x → F x < ε := by
    intro x hx
    by_contra hn
    have hFx : ε ≤ F x := le_of_not_gt hn

    apply hpositive x (ε/2) (hA.trans hx) hhalf

    intro y hy

    have hAy : A < y := hx.trans hy

    have hm :=
      hmono (hA.trans hx) (hA.trans hAy) hy.le

    change F x - C x ≤ F y - C y at hm

    have hc :=
      abs_lt.mp (hC x y hx hAy)

    linarith only [hm, hc.2, hFx]

  have hlower :
      ∃ B : ℝ, A < B ∧
        ∀ r : ℝ, B < r → -ε < F r := by
    have hex :
        ∃ x : ℝ, A < x ∧ -(ε/2) < F x := by
      by_contra hn

      apply hnegative A (ε/2) hA hhalf

      intro r hr

      by_contra hnr

      exact hn ⟨r, hr, lt_of_not_ge hnr⟩

    obtain ⟨x, hx, hFx⟩ := hex

    refine ⟨x, hx, ?_⟩

    intro y hy

    have hAy : A < y := hx.trans hy

    have hm :=
      hmono (hA.trans hx) (hA.trans hAy) hy.le

    change F x - C x ≤ F y - C y at hm

    have hc :=
      abs_lt.mp (hC x y hx hAy)

    linarith only [hm, hc.2, hFx]

  obtain ⟨B, hB, hlow⟩ := hlower

  refine ⟨B, hA.trans hB, ?_⟩

  intro r hr

  exact abs_lt.mpr
    ⟨hlow r hr, hupper r (hB.trans hr)⟩

theorem radial_signed_flux_convergence_of_correction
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
    (hmono : MonotoneOn
      (fun r => f r*p r - C r) (Ioi a))
    (hcauchy : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ x y : ℝ, A < x → A < y →
          abs (C x - C y) < ε) :
    ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε := by
  apply corrected_monotone_flux_convergence
    (fun r => f r*p r) C a hmono hcauchy

  · intro A c hA hc hn

    exact radial_eventually_negative_flux_impossible
      f p A c (ha.trans hA) hc hf hn

  · intro A c hA hc hpos

    have hsub : Ioi A ⊆ Ioi a := by
      intro r hr
      exact hA.trans hr

    exact radial_eventually_positive_flux_impossible
      N M L f p A c (ha.trans hA) hc
      hN hM hL hf hp hpos
      (hE.mono_set hsub)

end

end DFMMKC

#print axioms DFMMKC.corrected_monotone_flux_convergence
#print axioms DFMMKC.radial_signed_flux_convergence_of_correction
