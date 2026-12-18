import SignedFlux

open Set Filter

namespace DFMMKC

noncomputable section

theorem radial_amplitude_square_derivative
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hf : HasDerivAt f (p r/r) r) :
    HasDerivAt
      (fun x => (f x)^2)
      (2*f r*p r/r) r := by
  convert hf.pow 2 using 1 <;> ring

theorem radial_eventually_negative_flux_impossible
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hneg : ∀ r : ℝ, a < r →
      f r*p r ≤ -c) :
    False := by
  let G : ℝ → ℝ :=
    fun r => -(f r)^2 - 2*c*Real.log r

  have hd : ∀ r : ℝ, a < r →
      HasDerivAt G
        (-(2*f r*p r/r) - 2*c/r) r := by
    intro r hr
    have hr0 : 0 < r := ha.trans hr
    have h1 :=
      (radial_amplitude_square_derivative
        f p r (hf r hr0)).neg
    have h2 :=
      (Real.hasDerivAt_log (ne_of_gt hr0)).const_mul
        (2*c)
    dsimp [G]
    convert h1.sub h2 using 1 <;> ring

  have hm : MonotoneOn G (Ioi a) := by
    apply monotoneOn_of_deriv_nonneg (convex_Ioi a)
    · intro x hx
      exact (hd x hx).continuousAt.continuousWithinAt
    · intro x hx
      have hx' : x ∈ Ioi a := interior_subset hx
      exact (hd x hx').differentiableAt.differentiableWithinAt
    · intro x hx
      have hx' : x ∈ Ioi a := interior_subset hx
      have hx0 : 0 < x := ha.trans hx'
      rw [(hd x hx').deriv]
      have h := hneg x hx'
      have hh : 0 ≤ -(2*(f x*p x)) - 2*c := by
        linarith
      have hq := div_nonneg hh hx0.le
      convert hq using 1 <;> ring

  let x : ℝ := a + 1
  have hax : a < x := by dsimp [x]; linarith
  have hx : 0 < x := ha.trans hax

  let b : ℝ :=
    Real.exp (Real.log x + (f x)^2/c + 1)

  have hcb : 0 ≤ (f x)^2/c := by positivity

  have hxb : x < b := by
    dsimp [b]
    calc
      x = Real.exp (Real.log x) :=
        (Real.exp_log hx).symm
      _ < Real.exp (Real.log x + (f x)^2/c + 1) :=
        Real.exp_lt_exp.mpr (by linarith)

  have hab : a < b := hax.trans hxb
  have hg := hm hax hab hxb.le

  have hlog :
      Real.log b = Real.log x + (f x)^2/c + 1 := by
    dsimp [b]
    exact Real.log_exp _

  change -(f x)^2 - 2*c*Real.log x ≤
    -(f b)^2 - 2*c*Real.log b at hg

  rw [hlog] at hg

  have hcancel : c*((f x)^2/c) = (f x)^2 := by
    field_simp [ne_of_gt hc]

  nlinarith only [
    hg, hcancel, sq_nonneg (f x),
    sq_nonneg (f b), hc]

end

end DFMMKC

#print axioms DFMMKC.radial_amplitude_square_derivative
#print axioms DFMMKC.radial_eventually_negative_flux_impossible
