import Mathlib
import LightBendingLocalTurning

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

/-- The inverse square root is a real power
    with exponent negative one half. -/
theorem inverse_sqrt_eq_negative_half
    (x : ℝ) (hx : 0 ≤ x) :
    1 / Real.sqrt x = x ^ (-(1 / 2 : ℝ)) := by
  rw [Real.sqrt_eq_rpow, Real.rpow_neg hx]
  exact one_div _

/-- The singular power is interval integrable.
    Its exponent is strictly greater than negative one. -/
theorem negative_half_power_integrable
    (a b : ℝ) :
    IntervalIntegrable
      (fun x : ℝ => x ^ (-(1 / 2 : ℝ)))
      volume a b := by
  exact intervalIntegral.intervalIntegrable_rpow'
    (by norm_num)

/-- Factorization of the scaled inverse square root. -/
theorem scaled_inverse_sqrt_factorization
    (c x : ℝ)
    (hc : 0 ≤ c) (hx : 0 ≤ x) :
    1 / Real.sqrt (c * x) =
      (1 / Real.sqrt c) *
        x ^ (-(1 / 2 : ℝ)) := by
  rw [Real.sqrt_mul hc,
      ← inverse_sqrt_eq_negative_half x hx]
  simp only [one_div, mul_inv_rev, mul_comm]

/-- Integrability of the inverse square-root
    majorant in the nonnegative distance coordinate. -/
theorem scaled_inverse_sqrt_integrable
    (c L : ℝ)
    (hc : 0 < c) (hL : 0 ≤ L) :
    IntervalIntegrable
      (fun x : ℝ => 1 / Real.sqrt (c * x))
      volume 0 L := by
  have hp :=
    (negative_half_power_integrable 0 L).const_mul
      (1 / Real.sqrt c)
  rw [intervalIntegrable_iff_integrableOn_Ioo_of_le hL]
    at hp ⊢
  refine hp.congr ?_
  filter_upwards
    [ae_restrict_mem
      (measurableSet_Ioo :
        MeasurableSet (Ioo (0 : ℝ) L))]
    with x hx
  exact
    (scaled_inverse_sqrt_factorization
      c x hc.le hx.1.le).symm

end LightBending

#print axioms LightBending.inverse_sqrt_eq_negative_half
#print axioms LightBending.negative_half_power_integrable
#print axioms LightBending.scaled_inverse_sqrt_factorization
#print axioms LightBending.scaled_inverse_sqrt_integrable
