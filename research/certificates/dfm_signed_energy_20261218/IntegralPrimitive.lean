import IntegralCorrection

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_signed_integrand_continuousAt
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hr : 0 < r)
    (hf : HasDerivAt f (p r/r) r)
    (hp : HasDerivAt p
      (N*f r/r + M*r*f r + L*r*(f r)^3) r) :
    ContinuousAt
      (fun x =>
        2*x*radialSignedEnergy N M L f p x) r := by
  have hfc := hf.continuousAt
  have hpc := hp.continuousAt
  have hx : ContinuousAt (fun x : ℝ => x) r :=
    continuousAt_id
  have hd :
      ContinuousAt (fun x : ℝ => 2*x^2) r :=
    continuousAt_const.mul (hx.pow 2)
  have hdn : 2*r^2 ≠ 0 := by positivity
  unfold radialSignedEnergy
  exact
    (continuousAt_const.mul hx).mul
      (((hpc.pow 2).div hd hdn).add
        ((continuousAt_const.mul (hfc.pow 2)).div
          hd hdn) |>.add
        ((continuousAt_const.mul (hfc.pow 2)).div_const 2)
        |>.add
        ((continuousAt_const.mul (hfc.pow 4)).div_const 4))

theorem integral_primitive_cauchy_atTop
    (g : ℝ → ℝ)
    (a : ℝ)
    (hg : IntegrableOn g (Ioi a) volume) :
    ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ x y : ℝ, A < x → A < y →
          abs ((∫ t in a..x, g t) -
               (∫ t in a..y, g t)) < ε := by
  have ht :
      Tendsto (fun r : ℝ => ∫ t in a..r, g t)
        atTop (𝓝 (∫ t in Ioi a, g t)) :=
    intervalIntegral_tendsto_integral_Ioi
      a hg tendsto_id

  intro ε hε

  have hh : 0 < ε/2 := by positivity

  have hev :=
    (Metric.tendsto_nhds.mp ht) (ε/2) hh

  obtain ⟨B, hB⟩ := eventually_atTop.1 hev

  let A := max (a+1) B

  have haA : a < A := by
    dsimp [A]
    have h := le_max_left (a+1) B
    linarith

  refine ⟨A, haA, ?_⟩

  intro x y hx hy

  have hBA : B ≤ A := le_max_right _ _

  have hxx := hB x (hBA.trans hx.le)
  have hyy := hB y (hBA.trans hy.le)

  rw [Real.dist_eq] at hxx hyy

  have h1 := abs_lt.mp hxx
  have h2 := abs_lt.mp hyy

  apply abs_lt.mpr
  constructor <;> linarith

theorem radial_signed_flux_tends_zero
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
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r*radialSignedEnergy N M L f p r)
      (Ioi a) volume) :
    ∀ ε : ℝ, 0 < ε →
      ∃ A : ℝ, a < A ∧
        ∀ r : ℝ, A < r →
          abs (f r*p r) < ε := by
  let g : ℝ → ℝ :=
    fun r => 2*r*radialSignedEnergy N M L f p r

  let C : ℝ → ℝ :=
    fun r => ∫ t in a..r, g t

  have hg : IntegrableOn g (Ioi a) volume := by
    change Integrable g (volume.restrict (Ioi a))
    simpa only [g, mul_assoc] using
      (hE.const_mul (2 : ℝ))

  have hgc : ∀ r : ℝ, 0 < r →
      ContinuousAt g r := by
    intro r hr
    exact radial_signed_integrand_continuousAt
      N M L f p r hr (hf r hr) (hp r hr)

  have hC : ∀ r : ℝ, a < r →
      HasDerivAt C
        (2*r*radialSignedEnergy N M L f p r) r := by
    intro r hr

    have hr0 : 0 < r := ha.trans hr

    have hsub : Ioc a r ⊆ Ioi a := by
      intro t ht
      exact ht.1

    have hi : IntervalIntegrable g volume a r :=
      (intervalIntegrable_iff_integrableOn_Ioc_of_le
        hr.le).2 (hg.mono_set hsub)

    have hm : StronglyMeasurableAtFilter g (𝓝 r) := by
      exact ContinuousOn.stronglyMeasurableAtFilter
        (s := Ioi (0 : ℝ))
        isOpen_Ioi
        (fun x hx => (hgc x hx).continuousWithinAt)
        r hr0

    exact intervalIntegral.integral_hasDerivAt_right
      hi hm (hgc r hr0)

  exact radial_signed_flux_convergence_of_primitive
    N M L f p C a ha hN hM hL hf hp hE hC
    (integral_primitive_cauchy_atTop g a hg)

end

end DFMMKC

#print axioms DFMMKC.radial_signed_integrand_continuousAt
#print axioms DFMMKC.integral_primitive_cauchy_atTop
#print axioms DFMMKC.radial_signed_flux_tends_zero
