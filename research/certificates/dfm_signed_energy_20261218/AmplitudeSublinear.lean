import QuarticIntegrability

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_amplitude_sublinear_of_flux
    (f p : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hflux : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε) :
    ∀ ε : ℝ, 0 < ε →
      ∃ R : ℝ, a < R ∧
        ∀ r : ℝ, R < r →
          (f r)^2/r < ε := by

  intro ε hε

  have he4 : 0 < ε/4 := by positivity

  obtain ⟨A, hA, hsmall⟩ :=
    hflux (ε/4) he4

  let B : ℝ := max A 1

  have hAB : A ≤ B := le_max_left _ _
  have h1B : 1 ≤ B := le_max_right _ _
  have haB : a < B := hA.trans_le hAB

  let G : ℝ → ℝ :=
    fun r => (ε/2)*r - (f r)^2

  have hd : ∀ r : ℝ, B < r →
      HasDerivAt G
        (ε/2 - 2*f r*p r/r) r := by
    intro r hr
    have hr0 : 0 < r :=
      ha.trans (haB.trans hr)
    have h1 :=
      (hasDerivAt_id r).const_mul (ε/2)
    have h2 :=
      radial_amplitude_square_derivative
        f p r (hf r hr0)
    dsimp [G]
    convert h1.sub h2 using 1 <;> ring

  have hm : MonotoneOn G (Ioi B) := by
    apply monotoneOn_of_deriv_nonneg
      (convex_Ioi B)
    · intro x hx
      exact (hd x hx).continuousAt.continuousWithinAt
    · intro x hx
      have hx' : x ∈ Ioi B := interior_subset hx
      exact (hd x hx').differentiableAt.differentiableWithinAt
    · intro x hx
      have hx' : x ∈ Ioi B := interior_subset hx
      have hBx : B < x := hx'
      have hx1 : 1 ≤ x :=
        h1B.trans hBx.le
      have hx0 : 0 < x := by linarith
      have hAx : A < x :=
        hAB.trans_lt hBx
      have hfp := (abs_lt.mp (hsmall x hAx)).2
      rw [(hd x hBx).deriv]
      have hq :
          2*f x*p x/x ≤ ε/2 := by
        apply (div_le_iff₀ hx0).2
        have hh :
            0 ≤ (ε/2)*(x-1) :=
          mul_nonneg
            (by positivity)
            (by linarith)
        nlinarith only [hfp, hh]
      linarith

  let x : ℝ := B+1

  have hBx : B < x := by
    dsimp [x]
    linarith

  have hx0 : 0 < x :=
    ha.trans (haB.trans hBx)

  let R : ℝ :=
    x + 2*(f x)^2/ε + 1

  have hterm : 0 ≤ 2*(f x)^2/ε := by
    positivity

  have hxR : x < R := by
    dsimp [R]
    linarith

  refine ⟨R, haB.trans
    (hBx.trans hxR), ?_⟩

  intro r hr

  have hxr : x < r := hxR.trans hr
  have hBr : B < r := hBx.trans hxr
  have hr0 : 0 < r := hx0.trans hxr

  have hg := hm hBx hBr hxr.le

  change
    (ε/2)*x - (f x)^2 ≤
      (ε/2)*r - (f r)^2 at hg

  have hlarge :
      2*(f x)^2/ε < r := by
    change x + 2*(f x)^2/ε + 1 < r at hr
    linarith

  have hmul :=
    (div_lt_iff₀ hε).1 hlarge

  have hex : 0 ≤ (ε/2)*x := by
    positivity

  apply (div_lt_iff₀ hr0).2
  nlinarith only [hg, hmul, hex]

end

end DFMMKC

#print axioms DFMMKC.radial_amplitude_sublinear_of_flux
