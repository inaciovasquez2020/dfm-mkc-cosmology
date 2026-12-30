import Mathlib
import LightBendingMajorant

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem reflected_majorant_primitive_derivative
    (c u0 u : ℝ)
    (hc : 0 < c) (hu : u < u0) :
    HasDerivAt
      (fun x : ℝ =>
        (-2 / Real.sqrt c) * Real.sqrt (u0 - x))
      (1 / Real.sqrt (c * (u0 - u))) u := by
  have hd :
      HasDerivAt (fun x : ℝ => u0 - x) (-1) u := by
    exact (hasDerivAt_id u).const_sub u0
  have hs := hd.sqrt (sub_ne_zero.mpr hu.ne')
  have hm := hs.const_mul (-2 / Real.sqrt c)
  convert hm using 1
  rw [Real.sqrt_mul hc.le]
  have hc0 := Real.sqrt_ne_zero'.mpr hc
  have hu0 := Real.sqrt_ne_zero'.mpr (sub_pos.mpr hu)
  field_simp
  <;> ring

theorem reflected_majorant_integrable
    (c v u0 : ℝ)
    (hc : 0 < c) (hv : v ≤ u0) :
    IntervalIntegrable
      (fun u : ℝ =>
        1 / Real.sqrt (c * (u0 - u)))
      volume v u0 := by
  apply intervalIntegral.intervalIntegrable_deriv_of_nonneg
    (g := fun x : ℝ =>
      (-2 / Real.sqrt c) * Real.sqrt (u0 - x))
  · have hcont :
        Continuous (fun x : ℝ =>
          (-2 / Real.sqrt c) * Real.sqrt (u0 - x)) := by
      fun_prop
    exact hcont.continuousOn
  · rw [min_eq_left hv, max_eq_right hv]
    intro u hu
    exact reflected_majorant_primitive_derivative
      c u0 u hc hu.2
  · intro u hu
    positivity

theorem turning_point_interval_domination
    (F : ℝ → ℝ) (u0 a : ℝ)
    (hu0 : 0 < u0) (ha : 0 < a)
    (hturn : F u0 = 0)
    (hd : HasDerivAt F (-a) u0) :
    ∃ v ∈ Ico 0 u0,
      ∀ u ∈ Ioo v u0,
        1 / Real.sqrt (F u) ≤
          1 / Real.sqrt (a / 2 * (u0 - u)) := by
  have he :=
    turning_point_eventual_integrand_domination
      F u0 a ha hturn hd
  obtain ⟨v, hv, hsub⟩ :=
    (mem_nhdsLT_iff_exists_mem_Ico_Ioo_subset
      hu0).mp he
  exact ⟨v, hv, hsub⟩

theorem scattering_integrand_continuousOn
    (F : ℝ → ℝ) (s : Set ℝ)
    (hcont : ContinuousOn F s)
    (hpos : ∀ u ∈ s, 0 < F u) :
    ContinuousOn (fun u => 1 / Real.sqrt (F u)) s := by
  have h :=
    (continuousOn_const :
      ContinuousOn (fun _ : ℝ => (1 : ℝ)) s).div
      hcont.sqrt
      (fun u hu =>
        Real.sqrt_ne_zero'.mpr (hpos u hu))
  exact h

theorem scattering_integrable_near_turning
    (F : ℝ → ℝ) (v u0 c : ℝ)
    (hv : v ≤ u0) (hc : 0 < c)
    (hcont : ContinuousOn F (Ioo v u0))
    (hpos : ∀ u ∈ Ioo v u0, 0 < F u)
    (hdom : ∀ u ∈ Ioo v u0,
      1 / Real.sqrt (F u) ≤
        1 / Real.sqrt (c * (u0 - u))) :
    IntervalIntegrable
      (fun u => 1 / Real.sqrt (F u))
      volume v u0 := by
  have hg := reflected_majorant_integrable c v u0 hc hv
  rw [intervalIntegrable_iff_integrableOn_Ioo_of_le hv]
    at hg ⊢
  have hm :
      AEStronglyMeasurable
        (fun u : ℝ => 1 / Real.sqrt (F u))
        (volume.restrict (Ioo v u0)) :=
    (scattering_integrand_continuousOn
      F (Ioo v u0) hcont hpos).aestronglyMeasurable
        measurableSet_Ioo
  refine Integrable.mono' hg hm ?_
  filter_upwards
    [ae_restrict_mem
      (measurableSet_Ioo :
        MeasurableSet (Ioo v u0))]
    with u hu
  rw [Real.norm_eq_abs, abs_of_nonneg (by positivity)]
  exact hdom u hu

theorem scattering_integrable_simple_turning
    (F : ℝ → ℝ) (u0 a : ℝ)
    (hu0 : 0 < u0) (ha : 0 < a)
    (hcont : ContinuousOn F (Icc 0 u0))
    (hzero : 0 < F 0)
    (hpos : ∀ u ∈ Ioo 0 u0, 0 < F u)
    (hturn : F u0 = 0)
    (hd : HasDerivAt F (-a) u0) :
    IntervalIntegrable
      (fun u => 1 / Real.sqrt (F u))
      volume 0 u0 := by
  obtain ⟨v, hv, hdom⟩ :=
    turning_point_interval_domination
      F u0 a hu0 ha hturn hd
  have hleftSub : Icc 0 v ⊆ Icc 0 u0 := by
    intro u hu
    exact ⟨hu.1, hu.2.trans hv.2.le⟩
  have hleftPos : ∀ u ∈ Icc 0 v, 0 < F u := by
    intro u hu
    rcases eq_or_lt_of_le hu.1 with heq | hlt
    · simpa only [← heq] using hzero
    · exact hpos u ⟨hlt, hu.2.trans_lt hv.2⟩
  have hleftCont :=
    scattering_integrand_continuousOn
      F (Icc 0 v) (hcont.mono hleftSub) hleftPos
  have hleft :
      IntervalIntegrable
        (fun u => 1 / Real.sqrt (F u))
        volume 0 v := by
    apply ContinuousOn.intervalIntegrable
    rw [uIcc_of_le hv.1]
    exact hleftCont
  have hrightSub : Ioo v u0 ⊆ Icc 0 u0 := by
    intro u hu
    exact ⟨hv.1.trans hu.1.le, hu.2.le⟩
  have hrightPos : ∀ u ∈ Ioo v u0, 0 < F u := by
    intro u hu
    exact hpos u ⟨hv.1.trans_lt hu.1, hu.2⟩
  have hright :=
    scattering_integrable_near_turning
      F v u0 (a / 2) hv.2.le
      (by positivity)
      (hcont.mono hrightSub)
      hrightPos hdom
  exact hleft.trans hright

end LightBending

#print axioms LightBending.reflected_majorant_primitive_derivative
#print axioms LightBending.reflected_majorant_integrable
#print axioms LightBending.turning_point_interval_domination
#print axioms LightBending.scattering_integrand_continuousOn
#print axioms LightBending.scattering_integrable_near_turning
#print axioms LightBending.scattering_integrable_simple_turning
