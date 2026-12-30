import Mathlib
import LightBendingAsymptotic

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

/-- A quantitative negative secant slope at the
    turning point gives a positive linear lower bound. -/
theorem turning_point_linear_lower
    (F : ℝ → ℝ) (u u0 a : ℝ)
    (hu : u < u0)
    (hturn : F u0 = 0)
    (hslope :
      (F u - F u0) / (u - u0) ≤ -a / 2) :
    a / 2 * (u0 - u) ≤ F u := by
  have hd : u - u0 < 0 := sub_neg.mpr hu
  have h :=
    (div_le_iff_of_neg hd).mp hslope
  rw [hturn, sub_zero] at h
  nlinarith

/-- The linear comparison is strictly positive
    before the turning point. -/
theorem turning_point_linear_positive
    (u u0 a : ℝ)
    (hu : u < u0)
    (ha : 0 < a) :
    0 < a / 2 * (u0 - u) := by
  exact mul_pos
    (div_pos ha (by norm_num))
    (sub_pos.mpr hu)

/-- Reciprocal square-root domination follows
    from the quantitative turning-point bound. -/
theorem turning_point_integrand_domination
    (F : ℝ → ℝ) (u u0 a : ℝ)
    (hu : u < u0)
    (ha : 0 < a)
    (hlower :
      a / 2 * (u0 - u) ≤ F u) :
    1 / Real.sqrt (F u) ≤
      1 / Real.sqrt (a / 2 * (u0 - u)) := by
  exact scattering_integrand_comparison
    (a / 2 * (u0 - u)) (F u)
    (turning_point_linear_positive u u0 a hu ha)
    hlower

/-- The flat reference denominator is positive
    throughout the open scattering interval. -/
theorem flat_reference_positive
    (u u0 : ℝ)
    (hu : 0 ≤ u)
    (hupper : u < u0) :
    0 < u0^2 - u^2 := by
  have h1 : 0 < u0 - u := sub_pos.mpr hupper
  have h2 : 0 < u0 + u := by linarith
  have h3 := mul_pos h1 h2
  nlinarith

end LightBending

#print axioms LightBending.turning_point_linear_lower
#print axioms LightBending.turning_point_linear_positive
#print axioms LightBending.turning_point_integrand_domination
#print axioms LightBending.flat_reference_positive
