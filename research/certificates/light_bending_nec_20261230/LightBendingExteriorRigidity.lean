import Mathlib
import LightBendingDeflection

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem inverse_sqrt_injective_positive
    (x y : ℝ)
    (hx : 0 < x)
    (hy : 0 < y)
    (heq : 1 / Real.sqrt x = 1 / Real.sqrt y) :
    x = y := by
  have hsx := Real.sqrt_pos.2 hx
  have hsy := Real.sqrt_pos.2 hy
  have h := heq
  field_simp [hsx.ne', hsy.ne'] at h
  calc
    x = (Real.sqrt x)^2 :=
      (Real.sq_sqrt hx.le).symm
    _ = (Real.sqrt y)^2 := by rw [h]
    _ = y := Real.sq_sqrt hy.le

theorem scattering_integrand_equality_to_orbit
    (K : ℝ → ℝ) (u0 u : ℝ)
    (hu : u ∈ Ioo 0 u0)
    (hF : 0 < K u - u^2)
    (heq :
      1 / Real.sqrt (K u - u^2) =
        1 / Real.sqrt (u0^2 - u^2)) :
    K u = u0^2 := by
  have h := inverse_sqrt_injective_positive
    (K u - u^2) (u0^2 - u^2)
    hF
    (flat_reference_positive u u0 hu.1.le hu.2)
    heq
  linarith

theorem constant_on_open_interval_derivative_zero
    (K : ℝ → ℝ) (a b u c p : ℝ)
    (hu : u ∈ Ioo a b)
    (hconstant : ∀ x ∈ Ioo a b, K x = c)
    (hd : HasDerivAt K p u) :
    p = 0 := by
  have heq :
      K =ᶠ[𝓝 u] (fun _ : ℝ => c) := by
    filter_upwards [Ioo_mem_nhds hu.1 hu.2]
      with x hx
    exact hconstant x hx
  have hc :
      HasDerivAt (fun _ : ℝ => c) 0 u :=
    hasDerivAt_const u c
  exact hd.unique
    (hc.congr_of_eventuallyEq heq)

theorem physical_constant_orbit_exterior_rigidity
    (d : ReducedNECData)
    (B u0 : ℝ)
    (hconstant : ∀ u ∈ Ioo 0 u0,
      extendedOrbitK d B u = u0^2)
    (hadmissible : ∀ u ∈ Ioo 0 u0,
      0 < extendedOrbitK d B u - u^2) :
    ∀ u ∈ Ioo 0 u0,
      physicalQ d u⁻¹ = 0 ∧
      physicalPsiPrime d u⁻¹ = 0 := by
  intro u hu
  have hd := extended_orbit_derivative d B u hu.1
  have hz :=
    constant_on_open_interval_derivative_zero
      (extendedOrbitK d B) 0 u0 u (u0^2) _
      hu hconstant hd
  have hslack :
      physicalQ d u⁻¹ * u^2 +
        physicalPsiPrime d u⁻¹ *
          (extendedOrbitK d B u - u^2) / u^2 = 0 := by
    linarith
  exact inverse_radius_slack_rigidity
    u (physicalQ d u⁻¹)
    (physicalPsiPrime d u⁻¹)
    (extendedOrbitK d B u - u^2)
    hu.1
    (reduced_data_Q_nonnegative d
      u⁻¹ (inv_pos.mpr hu.1))
    (reduced_data_psi_nonnegative d
      u⁻¹ (inv_pos.mpr hu.1))
    (hadmissible u hu)
    hslack

end LightBending

#print axioms LightBending.inverse_sqrt_injective_positive
#print axioms LightBending.scattering_integrand_equality_to_orbit
#print axioms LightBending.constant_on_open_interval_derivative_zero
#print axioms LightBending.physical_constant_orbit_exterior_rigidity
