import Mathlib
import LightBendingMinkowski

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem center_zero_of_positive_axis_zero
    (f : ℝ → ℝ)
    (hc : ContinuousOn f (Ici 0))
    (hz : ∀ r : ℝ, 0 < r → f r = 0) :
    f 0 = 0 := by
  have h :
      ContinuousWithinAt f (Ici 0) 0 :=
    hc 0 (by simp)
  have hsub : Ioi (0 : ℝ) ⊆ Ici 0 :=
    by
      intro x hx
      change 0 < x at hx
      change 0 ≤ x
      exact hx.le
  have ht :
      Tendsto f (𝓝[Ioi 0] 0) (𝓝 (f 0)) :=
    (h.mono hsub).tendsto
  have heq :
      f =ᶠ[𝓝[Ioi 0] 0] (fun _ : ℝ => 0) := by
    filter_upwards [self_mem_nhdsWithin] with r hr
    exact hz r hr
  have ht0 :
      Tendsto (fun _ : ℝ => 0)
        (𝓝[Ioi 0] 0) (𝓝 (f 0)) :=
    ht.congr' heq
  exact tendsto_nhds_unique ht0 tendsto_const_nhds

theorem reduced_center_metric_extension
    (d : ReducedNECData)
    (hm : ∀ r : ℝ, 0 < r → d.m r = 0)
    (hp : ∀ r : ℝ, 0 < r → d.P r = 0)
    (hpsi : ∀ r : ℝ, 0 < r → d.psi r = 0) :
    d.m 0 = 0 ∧ d.P 0 = 0 ∧ d.psi 0 = 0 := by
  exact ⟨d.center,
    center_zero_of_positive_axis_zero d.P d.P_cont hp,
    center_zero_of_positive_axis_zero d.psi d.psi_cont hpsi⟩

noncomputable def minkowskiReduced : ReducedNECData where
  m := fun _ => 0
  E := fun _ => 0
  P := fun _ => 0
  T := fun _ => 0
  psi := fun _ => 0
  C := 4 * Real.pi
  coupling_pos := by positivity
  center := rfl
  m_cont := continuous_const.continuousOn
  P_cont := continuous_const.continuousOn
  psi_cont := continuous_const.continuousOn
  horizonless := by
    intro r hr
    simp [metricF]
  radial_nec := by
    intro r hr
    norm_num
  tangential_nec := by
    intro r hr
    norm_num
  mass_eq := by
    intro r hr
    simpa using (hasDerivAt_const r (0 : ℝ))
  pressure_eq := by
    intro r hr
    simpa using (hasDerivAt_const r (0 : ℝ))
  redshift_eq := by
    intro r hr
    simpa using (hasDerivAt_const r (0 : ℝ))

theorem minkowski_asymptotic :
    ReducedAsymptoticData minkowskiReduced := by
  constructor
  · simpa [minkowskiReduced] using
      (tendsto_const_nhds :
        Tendsto (fun _ : ℝ => (0 : ℝ)) atTop (𝓝 0))
  · simpa [minkowskiReduced] using
      (tendsto_const_nhds :
        Tendsto (fun _ : ℝ => (0 : ℝ)) atTop (𝓝 0))

theorem minkowski_extended_orbit (B u : ℝ) :
    extendedOrbitK minkowskiReduced B u = B := by
  by_cases hu : u = 0
  · simp [extendedOrbitK, hu]
  · simp [extendedOrbitK, hu, orbitK, minkowskiReduced]

theorem minkowski_scattering_witness
    (u0 : ℝ) (hu0 : 0 < u0) :
    0 < u0^2 ∧
    0 < 2*u0 ∧
    extendedOrbitK minkowskiReduced (u0^2) u0 = u0^2 ∧
    (∀ u ∈ Ioo 0 u0,
      0 < extendedOrbitK minkowskiReduced (u0^2) u - u^2) ∧
    HasDerivAt
      (fun u => extendedOrbitK minkowskiReduced (u0^2) u - u^2)
      (-(2*u0)) u0 := by
  refine ⟨by positivity, by positivity,
    minkowski_extended_orbit _ _, ?_, ?_⟩
  · intro u hu
    rw [minkowski_extended_orbit]
    have hu1 : 0 < u := hu.1
    have hu2 : u < u0 := hu.2
    have hp := mul_pos
      (sub_pos.mpr hu2)
      (add_pos hu0 hu1)
    nlinarith
  · have heq :
        (fun u => extendedOrbitK minkowskiReduced (u0^2) u - u^2) =
        (fun u : ℝ => u0^2 - u^2) := by
      funext u
      rw [minkowski_extended_orbit]
    rw [heq]
    convert
      (hasDerivAt_const u0 (u0^2)).sub
        ((hasDerivAt_id u0).pow 2) using 1 <;>
          simp only [id_eq] <;> ring

theorem minkowski_zero_deflection
    (u0 : ℝ) (hu0 : 0 < u0) :
    2 * (∫ u in (0 : ℝ)..u0,
      1 / Real.sqrt
        (extendedOrbitK minkowskiReduced (u0^2) u - u^2))
      - Real.pi = 0 := by
  simp_rw [minkowski_extended_orbit]
  rw [flat_reference_integral u0 hu0]
  ring

theorem reduced_flat_orbit
    (d : ReducedNECData)
    (hm : ∀ r : ℝ, 0 < r → d.m r = 0)
    (hp : ∀ r : ℝ, 0 < r → d.psi r = 0)
    (B u : ℝ) (hu : 0 ≤ u) :
    extendedOrbitK d B u = B := by
  rcases eq_or_lt_of_le hu with hz | hpos
  · simp [extendedOrbitK, ← hz]
  · simp [extendedOrbitK, hpos.ne', orbitK,
      hm _ (inv_pos.mpr hpos),
      hp _ (inv_pos.mpr hpos)]

theorem reduced_zero_deflection_iff_flat
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B u0 a : ℝ)
    (hB : 0 < B)
    (hu0 : 0 < u0)
    (ha0 : 0 < a)
    (hturn : extendedOrbitK d B u0 = u0^2)
    (hadmissible : ∀ u ∈ Ioo 0 u0,
      0 < extendedOrbitK d B u - u^2)
    (hderiv : HasDerivAt
      (fun u => extendedOrbitK d B u - u^2)
      (-a) u0) :
    (2 * (∫ u in (0 : ℝ)..u0,
      1 / Real.sqrt (extendedOrbitK d B u - u^2))
      - Real.pi = 0) ↔
    (∀ r : ℝ, 0 < r →
      d.m r = 0 ∧ d.psi r = 0) := by
  constructor
  · intro hz r hr
    have h :=
      zero_deflection_global_minkowski_reduced
        d ha B u0 a hB hu0 ha0
        hturn hadmissible hderiv hz r hr
    exact ⟨h.1, h.2.1⟩
  · intro hflat
    have hm := fun r hr => (hflat r hr).1
    have hp := fun r hr => (hflat r hr).2
    have hBval : B = u0^2 :=
      (reduced_flat_orbit d hm hp B u0 hu0.le).symm.trans hturn
    have hint :
        (∫ u in (0 : ℝ)..u0,
          1 / Real.sqrt (extendedOrbitK d B u - u^2)) =
        (∫ u in (0 : ℝ)..u0,
          1 / Real.sqrt (u0^2 - u^2)) := by
      apply intervalIntegral.integral_congr
      intro u hu
      rw [uIcc_of_le hu0.le] at hu
      change 1 / Real.sqrt (extendedOrbitK d B u - u^2) =
        1 / Real.sqrt (u0^2 - u^2)
      rw [reduced_flat_orbit d hm hp B u hu.1, hBval]
    rw [hint, flat_reference_integral u0 hu0]
    ring

end LightBending

#print axioms LightBending.center_zero_of_positive_axis_zero
#print axioms LightBending.reduced_center_metric_extension
#print axioms LightBending.minkowskiReduced
#print axioms LightBending.minkowski_asymptotic
#print axioms LightBending.minkowski_extended_orbit
#print axioms LightBending.minkowski_scattering_witness
#print axioms LightBending.minkowski_zero_deflection
#print axioms LightBending.reduced_flat_orbit
#print axioms LightBending.reduced_zero_deflection_iff_flat
