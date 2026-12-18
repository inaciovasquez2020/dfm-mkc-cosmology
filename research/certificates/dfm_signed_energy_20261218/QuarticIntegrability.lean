import IntegralPrimitive

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_quartic_tail_integrable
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
    IntegrableOn
      (fun r : ℝ => L*r*(f r)^4)
      (Ioi (a+1)) volume := by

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

  have hflux :
      Tendsto (fun r : ℝ => f r*p r)
        atTop (𝓝 0) := by
    apply Metric.tendsto_nhds.mpr
    intro ε hε
    obtain ⟨A, hA, hbound⟩ :=
      radial_signed_flux_tends_zero
        N M L f p a ha hN hM hL hf hp hE ε hε
    apply eventually_atTop.mpr
    refine ⟨A+1, ?_⟩
    intro r hr
    have hAr : A < r := by linarith
    simpa only [Real.dist_eq, sub_zero] using
      hbound r hAr

  have hCt :
      Tendsto C atTop
        (𝓝 (∫ t in Ioi a, g t)) :=
    intervalIntegral_tendsto_integral_Ioi
      a hg tendsto_id

  have hHt :
      Tendsto (fun r : ℝ => f r*p r-C r)
        atTop
        (𝓝 (0-(∫ t in Ioi a, g t))) :=
    hflux.sub hCt

  have hHd : ∀ r ∈ Ici (a+1),
      HasDerivAt
        (fun x : ℝ => f x*p x-C x)
        (L*r*(f r)^4/2) r := by
    intro r hr
    have hr1 : a+1 ≤ r := hr
    have har : a < r := by linarith
    have hr0 : 0 < r := ha.trans har
    exact radial_corrected_flux_derivative
      N M L f p C r hr0
      (hf r hr0) (hp r hr0) (hC r har)

  have hnonneg : ∀ r ∈ Ioi (a+1),
      0 ≤ L*r*(f r)^4/2 := by
    intro r hr
    have hr1 : a+1 < r := hr
    have hr0 : 0 < r := by linarith
    positivity

  have hhalf : IntegrableOn
      (fun r : ℝ => L*r*(f r)^4/2)
      (Ioi (a+1)) volume :=
    integrableOn_Ioi_deriv_of_nonneg'
      hHd hnonneg hHt

  change Integrable
    (fun r : ℝ => L*r*(f r)^4)
    (volume.restrict (Ioi (a+1)))

  have hscaled := hhalf.const_mul (2 : ℝ)

  have heq :
      (fun r : ℝ => 2*(L*r*(f r)^4/2)) =
      (fun r : ℝ => L*r*(f r)^4) := by
    funext r
    ring

  rw [heq] at hscaled
  exact hscaled

end

end DFMMKC

#print axioms DFMMKC.radial_quartic_tail_integrable
