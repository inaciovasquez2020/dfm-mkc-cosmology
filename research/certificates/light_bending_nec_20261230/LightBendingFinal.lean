import Mathlib
import LightBendingCompletion

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem nonflat_strictly_positive_deflection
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
      (-a) u0)
    (hnonflat : ∃ r : ℝ, 0 < r ∧
      (d.m r ≠ 0 ∨ d.psi r ≠ 0)) :
    0 < 2 * (∫ u in (0 : ℝ)..u0,
      1 / Real.sqrt (extendedOrbitK d B u - u^2))
      - Real.pi := by
  have hn :=
    physical_nec_total_deflection_nonnegative
      d ha B u0 a hB hu0 ha0
      hturn hadmissible hderiv
  by_contra h
  have hz :
      2 * (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2))
        - Real.pi = 0 := by
    exact le_antisymm (le_of_not_gt h) hn
  have hf :=
    (reduced_zero_deflection_iff_flat
      d ha B u0 a hB hu0 ha0
      hturn hadmissible hderiv).mp hz
  obtain ⟨r, hr, hm | hp⟩ := hnonflat
  · exact hm (hf r hr).1
  · exact hp (hf r hr).2

theorem zero_deflection_metric_all_radii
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
      (-a) u0)
    (hz :
      2 * (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2))
        - Real.pi = 0) :
    ∀ r : ℝ, 0 ≤ r →
      d.m r = 0 ∧ d.psi r = 0 ∧ metricF d.m r = 1 := by
  have hf :=
    (reduced_zero_deflection_iff_flat
      d ha B u0 a hB hu0 ha0
      hturn hadmissible hderiv).mp hz
  have hc :=
    center_zero_of_positive_axis_zero
      d.psi d.psi_cont (fun r hr => (hf r hr).2)
  intro r hr
  rcases eq_or_lt_of_le hr with heq | hpos
  · subst r
    exact ⟨d.center, hc, by simp [metricF, d.center]⟩
  · have h := hf r hpos
    exact ⟨h.1, h.2, by simp [metricF, h.1]⟩

end LightBending

#print axioms LightBending.nonflat_strictly_positive_deflection
#print axioms LightBending.zero_deflection_metric_all_radii
