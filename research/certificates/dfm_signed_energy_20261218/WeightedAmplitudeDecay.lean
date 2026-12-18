import AmplitudeSublinear

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_weighted_amplitude_decay
    (L : ℝ)
    (f p : ℝ → ℝ)
    (a : ℝ)
    (ha : 0 < a)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hflux : ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε)
    (hQ : IntegrableOn
      (fun r : ℝ => L*r*(f r)^4)
      (Ioi (a+1)) volume) :
    ∀ ε : ℝ, 0 < ε →
      ∃ R : ℝ, a < R ∧
        ∀ r : ℝ, R < r →
          L*(f r)^2 < ε := by

  intro ε hε

  rcases eq_or_lt_of_le hL with hzero | hLp

  · refine ⟨a+1, by linarith, ?_⟩
    intro r hr
    simpa [← hzero] using hε

  let g : ℝ → ℝ :=
    fun r => L*r*(f r)^4

  let C : ℝ → ℝ :=
    fun r => ∫ t in (a+1)..r, g t

  have hg : IntegrableOn g
      (Ioi (a+1)) volume := hQ

  have hgc : ∀ r : ℝ, 0 < r →
      ContinuousAt g r := by
    intro r hr
    have hfc := (hf r hr).continuousAt
    have hx : ContinuousAt
        (fun x : ℝ => x) r :=
      continuousAt_id
    exact
      (continuousAt_const.mul hx).mul
        (hfc.pow 4)

  have hC : ∀ r : ℝ, a+1 < r →
      HasDerivAt C (g r) r := by
    intro r hr
    have hr0 : 0 < r := by linarith
    have hsub :
        Ioc (a+1) r ⊆ Ioi (a+1) := by
      intro t ht
      exact ht.1
    have hi : IntervalIntegrable
        g volume (a+1) r :=
      (intervalIntegrable_iff_integrableOn_Ioc_of_le
        hr.le).2 (hg.mono_set hsub)
    have hm : StronglyMeasurableAtFilter
        g (𝓝 r) := by
      exact ContinuousOn.stronglyMeasurableAtFilter
        (s := Ioi (0 : ℝ))
        isOpen_Ioi
        (fun x hx =>
          (hgc x hx).continuousWithinAt)
        r hr0
    exact intervalIntegral.integral_hasDerivAt_right
      hi hm (hgc r hr0)

  have hδ : 0 < ε/(4*L) := by
    positivity

  obtain ⟨A, hA, hsmall⟩ :=
    hflux (ε/(4*L)) hδ

  obtain ⟨B, hB, hcauchy⟩ :=
    integral_primitive_cauchy_atTop
      g (a+1) hg 1 (by norm_num)

  let S : ℝ := max A 1

  have hAS : A ≤ S := le_max_left _ _
  have h1S : 1 ≤ S := le_max_right _ _

  let U : ℝ → ℝ :=
    fun r => L*(f r)^2 + (ε/2)*r

  have hUd : ∀ r : ℝ, S < r →
      HasDerivAt U
        (L*(2*f r*p r/r) + ε/2) r := by
    intro r hr
    have hr0 : 0 < r := by linarith
    have h1 :=
      (radial_amplitude_square_derivative
        f p r (hf r hr0)).const_mul L
    have h2 :=
      (hasDerivAt_id r).const_mul (ε/2)
    dsimp [U]
    convert h1.add h2 using 1 <;> ring

  have hUm : MonotoneOn U (Ioi S) := by
    apply monotoneOn_of_deriv_nonneg
      (convex_Ioi S)
    · intro x hx
      exact (hUd x hx).continuousAt.continuousWithinAt
    · intro x hx
      have hx' : x ∈ Ioi S := interior_subset hx
      exact
        (hUd x hx').differentiableAt.differentiableWithinAt
    · intro x hx
      have hx' : x ∈ Ioi S := interior_subset hx
      have hSx : S < x := hx'
      have hx0 : 0 < x := by linarith
      have hAx : A < x := hAS.trans_lt hSx
      have hfp :=
        (abs_lt.mp (hsmall x hAx)).1
      have hden : 0 < 4*L := by positivity
      have hfp' :
          -(ε) < (f x*p x)*(4*L) := by
        have hh :
            -(ε/(4*L))*(4*L) <
              (f x*p x)*(4*L) :=
          mul_lt_mul_of_pos_right hfp hden
        have he :
            -(ε/(4*L))*(4*L) = -ε := by
          field_simp [ne_of_gt hLp]
        rw [he] at hh
        exact hh
      rw [(hUd x hSx).deriv]
      have hbound :
          -(ε/2) ≤
            L*(2*f x*p x/x) := by
        have hh :
            0 ≤ (ε/2)*(x-1) :=
          mul_nonneg
            (by positivity)
            (by linarith)
        have hnum :
            -(ε/2)*x ≤ L*(2*f x*p x) := by
          nlinarith only [hfp', hh]
        have hq :=
          (le_div_iff₀ hx0).2 hnum
        convert hq using 1 <;> ring
      linarith

  let R : ℝ :=
    max S (max B (max (a+1) (4*L/ε^2))) + 1

  have hSR : S < R := by
    dsimp [R]
    have h := le_max_left S
      (max B (max (a+1) (4*L/ε^2)))
    linarith

  have hBR : B < R := by
    dsimp [R]
    have h := le_max_left B
      (max (a+1) (4*L/ε^2))
    have h' := le_max_right S
      (max B (max (a+1) (4*L/ε^2)))
    linarith

  have haR : a+1 < R := by
    dsimp [R]
    have h := le_max_left (a+1) (4*L/ε^2)
    have h' := le_max_right B
      (max (a+1) (4*L/ε^2))
    have h'' := le_max_right S
      (max B (max (a+1) (4*L/ε^2)))
    linarith

  have hlarge : 4*L/ε^2 < R := by
    dsimp [R]
    have h := le_max_right (a+1) (4*L/ε^2)
    have h' := le_max_right B
      (max (a+1) (4*L/ε^2))
    have h'' := le_max_right S
      (max B (max (a+1) (4*L/ε^2)))
    linarith

  refine ⟨R, by linarith, ?_⟩

  intro r hr
  by_contra! hbad

  have hrS : S < r := hSR.trans hr
  have hrB : B < r := hBR.trans hr
  have hra : a+1 < r := haR.trans hr
  have hr0 : 0 < r := by linarith

  have he2 : 0 < ε^2 := by positivity

  have hrlarge :
      4*L < r*ε^2 :=
    (div_lt_iff₀ he2).1
      (hlarge.trans hr)

  have hglower : ∀ t ∈ Icc r (r+1),
      1 ≤ g t := by
    intro t ht
    have hrt : r ≤ t := ht.1
    have htr : t ≤ r+1 := ht.2
    have htS : S < t := hrS.trans_le hrt
    have ht0 : 0 < t := hr0.trans_le hrt
    have hu := hUm hrS htS hrt
    change
      L*(f r)^2 + (ε/2)*r ≤
        L*(f t)^2 + (ε/2)*t at hu
    have hh :
        0 ≤ (ε/2)*(r+1-t) :=
      mul_nonneg
        (by positivity)
        (by linarith)
    have hft : ε/2 ≤ L*(f t)^2 := by
      nlinarith only [hu, hbad, hh]
    have hft0 : 0 ≤ L*(f t)^2 := by
      positivity
    have hsquare :
        (ε/2)^2 ≤ (L*(f t)^2)^2 := by
      nlinarith only [
        mul_nonneg
          (sub_nonneg.mpr hft)
          (show 0 ≤ L*(f t)^2+ε/2 by
            positivity)]
    have hmul :=
      mul_le_mul_of_nonneg_left hsquare ht0.le
    have hrtmul :=
      mul_le_mul_of_nonneg_right hrt he2.le
    have hbig :
        L ≤ t*(L*(f t)^2)^2 := by
      nlinarith only [hmul, hrlarge, hrtmul]
    have hprod : L*1 ≤ L*g t := by
      dsimp [g]
      nlinarith only [hbig]
    exact le_of_mul_le_mul_left hprod hLp

  let W : ℝ → ℝ :=
    fun t => C t-t

  have hWd : ∀ t ∈ Icc r (r+1),
      HasDerivAt W (g t-1) t := by
    intro t ht
    have hat : a+1 < t :=
      hra.trans_le ht.1
    exact (hC t hat).sub (hasDerivAt_id t)

  have hWm : MonotoneOn W (Icc r (r+1)) := by
    apply monotoneOn_of_deriv_nonneg
      (convex_Icc r (r+1))
    · intro x hx
      exact
        (hWd x hx).continuousAt.continuousWithinAt
    · intro x hx
      have hx' : x ∈ Icc r (r+1) :=
        interior_subset hx
      exact
        (hWd x hx').differentiableAt.differentiableWithinAt
    · intro x hx
      have hx' : x ∈ Icc r (r+1) :=
        interior_subset hx
      rw [(hWd x hx').deriv]
      have hh := hglower x hx'
      linarith

  have hrmem : r ∈ Icc r (r+1) :=
    ⟨le_rfl, by linarith⟩

  have hr1mem : r+1 ∈ Icc r (r+1) :=
    ⟨by linarith, le_rfl⟩

  have hw := hWm hrmem hr1mem (by linarith)

  change C r-r ≤ C (r+1)-(r+1) at hw

  have hc : abs (C (r+1)-C r) < 1 := by
    exact hcauchy (r+1) r (by linarith) hrB

  have hc' := (abs_lt.mp hc).2

  linarith

end

end DFMMKC

#print axioms DFMMKC.radial_weighted_amplitude_decay
