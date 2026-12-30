import Mathlib
import LightBendingExteriorRigidity

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem nonnegative_integral_zero_on_interior
    (f : ℝ → ℝ) (b : ℝ)
    (hb : 0 < b)
    (hint : IntervalIntegrable f volume 0 b)
    (hcont : ContinuousOn f (Ioo 0 b))
    (hnonneg : ∀ x ∈ Ioo 0 b, 0 ≤ f x)
    (hzero : (∫ x in (0 : ℝ)..b, f x) = 0) :
    ∀ x ∈ Ioo 0 b, f x = 0 := by
  have hnn :
      0 ≤ᵐ[volume.restrict (Ioc 0 b)] f := by
    refine ae_restrict_of_ae_eq_of_ae_restrict
      Ioo_ae_eq_Ioc ?_
    rw [ae_restrict_iff' measurableSet_Ioo]
    filter_upwards with x hx
    exact hnonneg x hx
  have hae :
      f =ᵐ[volume.restrict (Ioc 0 b)] 0 :=
    (intervalIntegral.integral_eq_zero_iff_of_le_of_nonneg_ae
      hb.le hnn hint).mp hzero
  intro x hx
  let l : ℝ := x / 2
  let r : ℝ := (x + b) / 2
  have hl : 0 < l := by
    dsimp [l]
    linarith [hx.1]
  have hlx : l < x := by
    dsimp [l]
    linarith [hx.1]
  have hxr : x < r := by
    dsimp [r]
    linarith [hx.2]
  have hr : r < b := by
    dsimp [r]
    linarith [hx.2]
  have hlr : l < r := hlx.trans hxr
  have hsub : Icc l r ⊆ Ioo 0 b := by
    intro y hy
    exact ⟨hl.trans_le hy.1, hy.2.trans_lt hr⟩
  have hsub' : Icc l r ⊆ Ioc 0 b := by
    intro y hy
    have h := hsub hy
    exact ⟨h.1, h.2.le⟩
  have hae' :
      f =ᵐ[volume.restrict (Icc l r)] 0 :=
    ae_restrict_of_ae_restrict_of_subset hsub' hae
  have hfc : ContinuousOn f (Icc l r) :=
    hcont.mono hsub
  have hzc :
      ContinuousOn (0 : ℝ → ℝ) (Icc l r) := by
    fun_prop
  have heq :=
    Measure.eqOn_Icc_of_ae_eq
      volume hlr.ne hae' hfc hzc
  exact heq ⟨hlx.le, hxr.le⟩

theorem scattering_integral_equality_pointwise
    (F : ℝ → ℝ) (u0 : ℝ)
    (hu0 : 0 < u0)
    (hcont : ContinuousOn F (Ioo 0 u0))
    (hpos : ∀ u ∈ Ioo 0 u0, 0 < F u)
    (hcompare : ∀ u ∈ Ioo 0 u0,
      F u ≤ u0^2 - u^2)
    (hint : IntervalIntegrable
      (fun u => 1 / Real.sqrt (F u))
      volume 0 u0)
    (heq :
      (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (F u)) = Real.pi / 2) :
    ∀ u ∈ Ioo 0 u0,
      1 / Real.sqrt (F u) =
        1 / Real.sqrt (u0^2 - u^2) := by
  let f : ℝ → ℝ :=
    fun u => 1 / Real.sqrt (F u)
  let g : ℝ → ℝ :=
    fun u => 1 / Real.sqrt (u0^2 - u^2)
  have hfi : IntervalIntegrable f volume 0 u0 :=
    hint
  have hgi : IntervalIntegrable g volume 0 u0 :=
    flat_reference_integrable u0 hu0
  have hfc : ContinuousOn f (Ioo 0 u0) :=
    scattering_integrand_continuousOn
      F (Ioo 0 u0) hcont hpos
  have hbase :
      Continuous (fun u : ℝ => u0^2 - u^2) := by
    fun_prop
  have hgc : ContinuousOn g (Ioo 0 u0) :=
    scattering_integrand_continuousOn
      (fun u => u0^2 - u^2)
      (Ioo 0 u0)
      hbase.continuousOn
      (fun u hu =>
        flat_reference_positive u u0 hu.1.le hu.2)
  have hnn : ∀ u ∈ Ioo 0 u0, 0 ≤ f u - g u := by
    intro u hu
    apply sub_nonneg.mpr
    exact scattering_integrand_comparison
      (F u) (u0^2 - u^2)
      (hpos u hu) (hcompare u hu)
  have hfiEq :
      (∫ u in (0 : ℝ)..u0, f u) = Real.pi / 2 :=
    heq
  have hgiEq :
      (∫ u in (0 : ℝ)..u0, g u) = Real.pi / 2 :=
    flat_reference_integral u0 hu0
  have hz :
      (∫ u in (0 : ℝ)..u0, f u - g u) = 0 := by
    rw [intervalIntegral.integral_sub hfi hgi,
      hfiEq, hgiEq, sub_self]
  have h :=
    nonnegative_integral_zero_on_interior
      (fun u => f u - g u)
      u0 hu0
      (hfi.sub hgi)
      (hfc.sub hgc)
      hnn hz
  intro u hu
  exact sub_eq_zero.mp (h u hu)

theorem zero_deflection_exterior_rigidity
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
    (hzero :
      2 * (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2))
        - Real.pi = 0) :
    ∀ u ∈ Ioo 0 u0,
      physicalQ d u⁻¹ = 0 ∧
      physicalPsiPrime d u⁻¹ = 0 := by
  have hcont :
      ContinuousOn
        (fun u => extendedOrbitK d B u - u^2)
        (Ioo 0 u0) := by
    have hc :=
      (extended_orbit_continuousOn d ha B u0).sub
        ((continuous_id.pow 2).continuousOn)
    exact hc.mono (fun u hu => ⟨hu.1.le, hu.2.le⟩)
  have hcompare : ∀ u ∈ Ioo 0 u0,
      extendedOrbitK d B u - u^2 ≤
        u0^2 - u^2 := by
    intro u hu
    exact asymptotically_flat_nec_orbit_comparison
      d ha B u0 hu0 hturn
      (fun x hx => (hadmissible x hx).le)
      u ⟨hu.1.le, hu.2.le⟩
  have hint :=
    physical_scattering_integrable
      d ha B u0 a hB hu0 ha0
      hturn hadmissible hderiv
  have heq :
      (∫ u in (0 : ℝ)..u0,
        1 / Real.sqrt (extendedOrbitK d B u - u^2)) =
          Real.pi / 2 := by
    linarith
  have hp :=
    scattering_integral_equality_pointwise
      (fun u => extendedOrbitK d B u - u^2)
      u0 hu0 hcont hadmissible hcompare hint heq
  have hk : ∀ u ∈ Ioo 0 u0,
      extendedOrbitK d B u = u0^2 := by
    intro u hu
    exact scattering_integrand_equality_to_orbit
      (extendedOrbitK d B) u0 u hu
      (hadmissible u hu) (hp u hu)
  exact physical_constant_orbit_exterior_rigidity
    d B u0 hk hadmissible

end LightBending

#print axioms LightBending.nonnegative_integral_zero_on_interior
#print axioms LightBending.scattering_integral_equality_pointwise
#print axioms LightBending.zero_deflection_exterior_rigidity
