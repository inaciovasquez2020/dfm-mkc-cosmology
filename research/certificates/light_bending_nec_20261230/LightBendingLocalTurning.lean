import Mathlib
import LightBendingTurningPoint

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

/-- The left secant slope converges to the
    negative derivative at a simple turning point. -/
theorem turning_point_secant_limit
    (F : ℝ → ℝ) (u0 a : ℝ)
    (hd : HasDerivAt F (-a) u0) :
    Tendsto
      (fun u : ℝ =>
        (F u - F u0) / (u - u0))
      (𝓝[<] u0) (𝓝 (-a)) := by
  have h :=
    (hasDerivAt_iff_tendsto_slope_left_right.mp hd).1
  have heq :
      slope F u0 =
        (fun u : ℝ =>
          (F u - F u0) / (u - u0)) := by
    funext u
    exact slope_def_field F u0 u
  rw [heq] at h
  exact h

/-- Strict negativity of the derivative gives
    an eventual quantitative secant bound. -/
theorem turning_point_eventual_secant_bound
    (F : ℝ → ℝ) (u0 a : ℝ)
    (ha : 0 < a)
    (hd : HasDerivAt F (-a) u0) :
    ∀ᶠ u in 𝓝[<] u0,
      (F u - F u0) / (u - u0) ≤ -a / 2 := by
  have ht := turning_point_secant_limit F u0 a hd
  have hc :
      Tendsto (fun _ : ℝ => -a / 2)
        (𝓝[<] u0) (𝓝 (-a / 2)) :=
    tendsto_const_nhds
  have hlt : -a < -a / 2 := by linarith
  have he := ht.eventually_lt hc hlt
  filter_upwards [he] with u hu
  exact le_of_lt hu

/-- Differentiability and a simple root imply
    the local positive linear lower bound. -/
theorem turning_point_eventual_linear_lower
    (F : ℝ → ℝ) (u0 a : ℝ)
    (ha : 0 < a)
    (hturn : F u0 = 0)
    (hd : HasDerivAt F (-a) u0) :
    ∀ᶠ u in 𝓝[<] u0,
      a / 2 * (u0 - u) ≤ F u := by
  have hs :=
    turning_point_eventual_secant_bound F u0 a ha hd
  have hm : Iio u0 ∈ 𝓝[<] u0 :=
    self_mem_nhdsWithin
  filter_upwards [hs, hm] with u hu hleft
  exact turning_point_linear_lower
    F u u0 a hleft hturn hu

/-- The physical integrand is eventually dominated
    by an inverse square-root singularity. -/
theorem turning_point_eventual_integrand_domination
    (F : ℝ → ℝ) (u0 a : ℝ)
    (ha : 0 < a)
    (hturn : F u0 = 0)
    (hd : HasDerivAt F (-a) u0) :
    ∀ᶠ u in 𝓝[<] u0,
      1 / Real.sqrt (F u) ≤
        1 / Real.sqrt (a / 2 * (u0 - u)) := by
  have hl :=
    turning_point_eventual_linear_lower
      F u0 a ha hturn hd
  have hm : Iio u0 ∈ 𝓝[<] u0 :=
    self_mem_nhdsWithin
  filter_upwards [hl, hm] with u hu hleft
  exact turning_point_integrand_domination
    F u u0 a hleft ha hu

end LightBending

#print axioms LightBending.turning_point_secant_limit
#print axioms LightBending.turning_point_eventual_secant_bound
#print axioms LightBending.turning_point_eventual_linear_lower
#print axioms LightBending.turning_point_eventual_integrand_domination
