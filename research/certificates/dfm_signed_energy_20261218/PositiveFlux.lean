import NegativeFlux

open Set Filter

namespace DFMMKC

noncomputable section

theorem radial_positive_flux_log_growth
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hpos : ∀ r : ℝ, a < r →
      c ≤ f r*p r)
    (x y : ℝ)
    (hx : a < x)
    (hxy : x ≤ y) :
    (f x)^2 + 2*c*(Real.log y - Real.log x)
      ≤ (f y)^2 := by
  let G : ℝ → ℝ :=
    fun r => (f r)^2 - 2*c*Real.log r

  have hd : ∀ r : ℝ, a < r →
      HasDerivAt G
        (2*f r*p r/r - 2*c/r) r := by
    intro r hr
    have hr0 : 0 < r := ha.trans hr
    have h1 :=
      radial_amplitude_square_derivative
        f p r (hf r hr0)
    have h2 :=
      (Real.hasDerivAt_log
        (ne_of_gt hr0)).const_mul (2*c)
    dsimp [G]
    convert h1.sub h2 using 1 <;> ring

  have hm : MonotoneOn G (Ioi a) := by
    apply monotoneOn_of_deriv_nonneg (convex_Ioi a)
    · intro r hr
      exact (hd r hr).continuousAt.continuousWithinAt
    · intro r hr
      have hr' : r ∈ Ioi a := interior_subset hr
      exact (hd r hr').differentiableAt.differentiableWithinAt
    · intro r hr
      have hr' : r ∈ Ioi a := interior_subset hr
      have hr0 : 0 < r := ha.trans hr'
      rw [(hd r hr').deriv]
      have h := hpos r hr'
      have hn : 0 ≤ 2*(f r*p r)-2*c := by
        linarith
      have hq := div_nonneg hn hr0.le
      convert hq using 1 <;> ring

  have hy : a < y := lt_of_lt_of_le hx hxy
  have hg := hm hx hy hxy
  change (f x)^2 - 2*c*Real.log x ≤
    (f y)^2 - 2*c*Real.log y at hg
  linarith

theorem radial_positive_flux_amplitude_unbounded
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hpos : ∀ r : ℝ, a < r →
      c ≤ f r*p r) :
    ∀ B : ℝ, ∃ R : ℝ, a < R ∧
      ∀ r : ℝ, R ≤ r → B < (f r)^2 := by
  intro B

  let x : ℝ := a+1
  have hax : a < x := by dsimp [x]; linarith
  have hx : 0 < x := ha.trans hax

  let R : ℝ :=
    Real.exp (Real.log x + (|B|+1)/c)

  have hq : 0 < (|B|+1)/c := by
    positivity

  have hxR : x < R := by
    dsimp [R]
    calc
      x = Real.exp (Real.log x) :=
        (Real.exp_log hx).symm
      _ < Real.exp (Real.log x + (|B|+1)/c) :=
        Real.exp_lt_exp.mpr (by linarith)

  refine ⟨R, hax.trans hxR, ?_⟩
  intro r hr

  have hxr : x ≤ r := hxR.le.trans hr
  have hr0 : 0 < r := lt_of_lt_of_le hx hxr
  have hR0 : 0 < R := hx.trans hxR

  have hg :=
    radial_positive_flux_log_growth
      f p a c ha hf hpos x r hax hxr

  have hlogR :
      Real.log R = Real.log x + (|B|+1)/c := by
    dsimp [R]
    exact Real.log_exp _

  have hlogle : Real.log R ≤ Real.log r :=
    Real.strictMonoOn_log.monotoneOn hR0 hr0 hr

  rw [hlogR] at hlogle

  have hd :
      (|B|+1)/c ≤ Real.log r - Real.log x := by
    linarith

  have hm :=
    mul_le_mul_of_nonneg_left hd hc.le

  have hcancel :
      c*((|B|+1)/c) = |B|+1 := by
    field_simp [ne_of_gt hc]

  rw [hcancel] at hm

  nlinarith only [
    hg, hm, le_abs_self B, abs_nonneg B,
    sq_nonneg (f x)]

end

end DFMMKC

#print axioms DFMMKC.radial_positive_flux_log_growth
#print axioms DFMMKC.radial_positive_flux_amplitude_unbounded
