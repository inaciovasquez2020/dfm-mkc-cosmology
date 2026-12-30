import Mathlib
import LightBendingScatteringIntegral

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem flat_reference_primitive_derivative
    (u0 u : ℝ)
    (hu0 : 0 < u0)
    (hu : u ∈ Ioo 0 u0) :
    HasDerivAt
      (fun x : ℝ => Real.arcsin (x / u0))
      (1 / Real.sqrt (u0^2 - u^2)) u := by
  have hratio0 : 0 < u / u0 :=
    div_pos hu.1 hu0
  have hratio1 : u / u0 < 1 :=
    (div_lt_iff₀ hu0).2 (by simpa using hu.2)
  have hneg : u / u0 ≠ -1 := by
    linarith
  have hpos : u / u0 ≠ 1 :=
    hratio1.ne
  have hd :
      HasDerivAt (fun x : ℝ => x / u0)
        (1 / u0) u := by
    simpa using (hasDerivAt_id u).div_const u0
  have ha :=
    (Real.hasDerivAt_arcsin hneg hpos).comp u hd
  have hsquare :
      1 - (u / u0)^2 =
        (u0^2 - u^2) / u0^2 := by
    field_simp
    <;> ring
  have hsqrt :
      Real.sqrt (1 - (u / u0)^2) =
        Real.sqrt (u0^2 - u^2) / u0 := by
    rw [hsquare, Real.sqrt_div
      (flat_reference_positive u u0 hu.1.le hu.2).le]
    rw [Real.sqrt_sq_eq_abs, abs_of_pos hu0]
  have hs0 :
      Real.sqrt (u0^2 - u^2) ≠ 0 :=
    Real.sqrt_ne_zero'.mpr
      (flat_reference_positive u u0 hu.1.le hu.2)
  convert ha using 1
  rw [hsqrt]
  field_simp
  <;> ring

theorem flat_reference_integrable
    (u0 : ℝ) (hu0 : 0 < u0) :
    IntervalIntegrable
      (fun u : ℝ =>
        1 / Real.sqrt (u0^2 - u^2))
      volume 0 u0 := by
  apply intervalIntegral.intervalIntegrable_deriv_of_nonneg
    (g := fun x : ℝ => Real.arcsin (x / u0))
  · have hc :
        Continuous
          (fun x : ℝ => Real.arcsin (x / u0)) := by
      fun_prop
    exact hc.continuousOn
  · rw [min_eq_left hu0.le, max_eq_right hu0.le]
    intro u hu
    exact flat_reference_primitive_derivative u0 u hu0 hu
  · intro u hu
    positivity

theorem flat_reference_integral
    (u0 : ℝ) (hu0 : 0 < u0) :
    (∫ u in (0 : ℝ)..u0,
      1 / Real.sqrt (u0^2 - u^2)) =
        Real.pi / 2 := by
  have hc :
      Continuous
        (fun x : ℝ => Real.arcsin (x / u0)) := by
    fun_prop
  have h :=
    intervalIntegral.integral_eq_sub_of_hasDerivAt_of_le
      hu0.le hc.continuousOn
      (fun u hu =>
        flat_reference_primitive_derivative u0 u hu0 hu)
      (flat_reference_integrable u0 hu0)
  rw [h]
  simp [hu0.ne', Real.arcsin_one, Real.arcsin_zero]

theorem scattering_half_angle_lower
    (F : ℝ → ℝ) (u0 : ℝ)
    (hu0 : 0 < u0)
    (hint : IntervalIntegrable
      (fun u => 1 / Real.sqrt (F u))
      volume 0 u0)
    (hpos : ∀ u ∈ Ioo 0 u0, 0 < F u)
    (hcompare : ∀ u ∈ Ioo 0 u0,
      F u ≤ u0^2 - u^2) :
    Real.pi / 2 ≤
      ∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (F u) := by
  rw [← flat_reference_integral u0 hu0]
  apply intervalIntegral.integral_mono_on_of_le_Ioo
    hu0.le (flat_reference_integrable u0 hu0) hint
  intro u hu
  exact scattering_integrand_comparison
    (F u) (u0^2 - u^2)
    (hpos u hu) (hcompare u hu)

theorem physical_scattering_integrable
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
    IntervalIntegrable
      (fun u =>
        1 / Real.sqrt (extendedOrbitK d B u - u^2))
      volume 0 u0 := by
  apply scattering_integrable_simple_turning
    (fun u => extendedOrbitK d B u - u^2)
    u0 a hu0 ha0
  · exact (extended_orbit_continuousOn d ha B u0).sub
      ((continuous_id.pow 2).continuousOn)
  · simpa [extended_orbit_zero] using hB
  · exact hadmissible
  · exact sub_eq_zero.mpr hturn
  · exact hderiv

theorem physical_nec_half_angle_lower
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
    Real.pi / 2 ≤
      ∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2) := by
  apply scattering_half_angle_lower
    (fun u => extendedOrbitK d B u - u^2) u0 hu0
  · exact physical_scattering_integrable
      d ha B u0 a hB hu0 ha0 hturn hadmissible hderiv
  · exact hadmissible
  · intro u hu
    exact asymptotically_flat_nec_orbit_comparison
      d ha B u0 hu0 hturn
      (fun x hx => (hadmissible x hx).le)
      u ⟨hu.1.le, hu.2.le⟩

theorem physical_nec_total_deflection_nonnegative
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
    0 ≤
      2 * (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2))
        - Real.pi := by
  have h :=
    physical_nec_half_angle_lower
      d ha B u0 a hB hu0 ha0 hturn hadmissible hderiv
  linarith

end LightBending

#print axioms LightBending.flat_reference_primitive_derivative
#print axioms LightBending.flat_reference_integrable
#print axioms LightBending.flat_reference_integral
#print axioms LightBending.scattering_half_angle_lower
#print axioms LightBending.physical_scattering_integrable
#print axioms LightBending.physical_nec_half_angle_lower
#print axioms LightBending.physical_nec_total_deflection_nonnegative
