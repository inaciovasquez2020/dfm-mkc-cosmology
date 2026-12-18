import QuarticExclusion

open Set Filter MeasureTheory

namespace DFMMKC

noncomputable section

theorem radial_zero_quartic_momentum_square_derivative
    (N M : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hp : HasDerivAt p
      (N*f r/r + M*r*f r) r) :
    HasDerivAt
      (fun x => (p x)^2)
      (2*(N/r + M*r)*(f r*p r)) r := by
  convert hp.pow 2 using 1 <;> ring

theorem radial_eventually_positive_flux_zero_quartic_impossible
    (N M : ℝ)
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r) r)
    (hpos : ∀ r : ℝ, a < r →
      c ≤ f r*p r) :
    False := by
  let A : ℝ :=
    max (a+1) (1+(N+1)/(-M))

  have haA : a < A := by
    dsimp [A]
    linarith [le_max_left (a+1)
      (1+(N+1)/(-M))]

  have hnegM : 0 < -M := by linarith

  have hq : 0 ≤ (N+1)/(-M) := by
    positivity

  have hA1 : 1 ≤ A := by
    dsimp [A]
    linarith [le_max_right (a+1)
      (1+(N+1)/(-M))]

  have hcoef : ∀ r : ℝ, A < r →
      N/r + M*r ≤ M/2 := by
    intro r hr
    have hr1 : 1 ≤ r := hA1.trans hr.le
    have hr0 : 0 < r := by linarith
    have hn : N/r ≤ N := by
      apply (div_le_iff₀ hr0).2
      nlinarith only [
        mul_nonneg hN (show 0 ≤ r-1 by linarith)]
    have hbound : 1+(N+1)/(-M) ≤ r :=
      (le_max_right (a+1)
        (1+(N+1)/(-M))).trans hr.le
    have hdiv : (N+1)/(-M) ≤ r-1 := by
      linarith
    have hm := (div_le_iff₀ hnegM).mp hdiv
    nlinarith only [hn, hm, hM]

  let G : ℝ → ℝ :=
    fun r => (p r)^2 - M*c*r

  have hd : ∀ r : ℝ, A < r →
      HasDerivAt G
        (2*(N/r + M*r)*(f r*p r)-M*c) r := by
    intro r hr
    have hr0 : 0 < r :=
      ha.trans (haA.trans hr)
    have h1 :=
      radial_zero_quartic_momentum_square_derivative
        N M f p r (hp r hr0)
    have h2 :=
      (hasDerivAt_id r).const_mul (M*c)
    dsimp [G]
    convert h1.sub h2 using 1 <;> ring

  have hanti : AntitoneOn G (Ioi A) := by
    apply antitoneOn_of_deriv_nonpos (convex_Ioi A)
    · intro r hr
      exact (hd r hr).continuousAt.continuousWithinAt
    · intro r hr
      have hr' : r ∈ Ioi A := interior_subset hr
      exact (hd r hr').differentiableAt.differentiableWithinAt
    · intro r hr
      have hr' : r ∈ Ioi A := interior_subset hr
      rw [(hd r hr').deriv]
      have hk := hcoef r hr'
      have hk0 : N/r + M*r ≤ 0 := by
        linarith
      have hfp := hpos r (haA.trans hr')
      have h1 :=
        mul_le_mul_of_nonpos_left hfp hk0
      have h2 :=
        mul_le_mul_of_nonneg_right hk hc.le
      nlinarith only [h1, h2]

  let x : ℝ := A+1
  have hx : A < x := by
    dsimp [x]
    linarith

  have hmc : 0 < -(M*c) := by
    have h := mul_neg_of_neg_of_pos hM hc
    linarith

  let b : ℝ :=
    x+((p x)^2+1)/(-(M*c))

  have hbq : 0 < ((p x)^2+1)/(-(M*c)) := by
    positivity

  have hxb : x < b := by
    dsimp [b]
    linarith

  have hb : A < b := hx.trans hxb

  have hg := hanti hx hb hxb.le

  change (p b)^2-M*c*b ≤
    (p x)^2-M*c*x at hg

  have hcancel :
      (-(M*c))*(((p x)^2+1)/(-(M*c)))
        = (p x)^2+1 := by
    field_simp [ne_of_gt hmc, ne_of_lt hM, ne_of_gt hc]

  have hb_eq :
      b = x+((p x)^2+1)/(-(M*c)) := rfl

  rw [hb_eq] at hg

  nlinarith only [hg, hcancel, sq_nonneg (p b)]

theorem radial_eventually_positive_flux_impossible
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (a c : ℝ)
    (ha : 0 < a)
    (hc : 0 < c)
    (hN : 0 ≤ N)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hpos : ∀ r : ℝ, a < r →
      c ≤ f r*p r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialSignedEnergy N M L f p r)
      (Ioi a) volume) :
    False := by
  rcases eq_or_lt_of_le hL with hzero | hpositive
  · have hL0 : L = 0 := hzero.symm
    apply radial_eventually_positive_flux_zero_quartic_impossible
      N M f p a c ha hc hN hM _ hpos
    intro r hr
    simpa [hL0] using hp r hr
  · exact radial_eventually_positive_flux_quartic_impossible
      N M L f p a c ha hc hN hpositive hf hpos hE

end

end DFMMKC

#print axioms DFMMKC.radial_zero_quartic_momentum_square_derivative
#print axioms DFMMKC.radial_eventually_positive_flux_zero_quartic_impossible
#print axioms DFMMKC.radial_eventually_positive_flux_impossible
