import Mathlib
import LightBendingIntegralRigidity

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem reduced_weighted_Q_monotone
    (d : ReducedNECData) (R : ℝ) :
    MonotoneOn
      (fun r => Real.exp (d.psi r) * physicalQ d r)
      (Icc 0 R) := by
  have hsub : Icc 0 R ⊆ Ici (0 : ℝ) :=
    fun _ hx => hx.1
  have hQcont :
      ContinuousOn (physicalQ d) (Icc 0 R) := by
    unfold physicalQ massPressure
    have hm := d.m_cont.mono hsub
    have hp := d.P_cont.mono hsub
    fun_prop
  apply weighted_mass_pressure_monotone
    d.psi (physicalQ d) R
    (d.psi_cont.mono hsub) hQcont
  intro r hr
  rw [interior_Icc] at hr
  have hr0 : 0 < r := hr.1
  have hf := d.horizonless r hr0
  have hD : 0 < r - 2 * d.m r :=
    horizon_denominator_positive r (d.m r) hr0 hf
  let mp := d.C * r^2 * d.E r
  let pp :=
    -(d.E r + d.P r) *
      ((d.m r + d.C * r^3 * d.P r) /
        (r * (r - 2 * d.m r))) +
      2 * (d.T r - d.P r) / r
  let Qp :=
    3 * mp + 3 * d.C * r^2 * d.P r +
      d.C * r^3 * pp
  let S :=
    d.C * r^2 * (d.E r + d.P r) /
      metricF d.m r +
      2 * d.C * r^2 * (d.E r + d.T r)
  have hQ :
      HasDerivAt (physicalQ d) Qp r := by
    exact mass_pressure_hasDerivAt
      d.C d.m d.P r mp pp
      (d.mass_eq r hr0)
      (d.pressure_eq r hr0)
  have hODE :
      Qp + physicalPsiPrime d r *
        physicalQ d r = S := by
    exact physical_mass_pressure_ode
      r (d.m r) (d.E r) (d.P r) (d.T r)
      d.C hr0 hD
  have hS : 0 ≤ S := by
    exact integrating_factor_source_nonnegative
      r (metricF d.m r) d.C
      (d.E r + d.P r)
      (d.E r + d.T r)
      hf d.coupling_pos.le
      (d.radial_nec r hr0)
      (d.tangential_nec r hr0)
  refine ⟨Real.exp (d.psi r) * S, ?_, ?_⟩
  · exact mul_nonneg (Real.exp_pos _).le hS
  · exact integrating_factor_derivative
      d.psi (physicalQ d) r
      (physicalPsiPrime d r) Qp S
      (d.redshift_eq r hr0) hQ hODE

theorem exterior_Q_zero_implies_global_Q_zero
    (d : ReducedNECData) (u0 : ℝ)
    (hu0 : 0 < u0)
    (hext : ∀ u ∈ Ioo 0 u0,
      physicalQ d u⁻¹ = 0) :
    ∀ r : ℝ, 0 ≤ r → physicalQ d r = 0 := by
  intro r hr
  let R : ℝ := r + 2 * u0⁻¹
  have hi : 0 < u0⁻¹ := inv_pos.mpr hu0
  have hR : 0 < R := by
    dsimp [R]
    linarith
  have hrR : r ≤ R := by
    dsimp [R]
    linarith
  have hcenter : physicalQ d 0 = 0 := by
    simp [physicalQ, massPressure, d.center]
  have hstrict : u0⁻¹ < R := by
    dsimp [R]
    linarith
  have hu : R⁻¹ ∈ Ioo 0 u0 := by
    refine ⟨inv_pos.mpr hR, ?_⟩
    have hh := (inv_lt_inv₀ hR hi).2 hstrict
    simpa using hh
  have hRzero : physicalQ d R = 0 := by
    simpa using hext R⁻¹ hu
  exact mass_pressure_backward_rigidity
    d.psi (physicalQ d) R hR.le hcenter hRzero
    (reduced_weighted_Q_monotone d R)
    r ⟨hr, hrR⟩

theorem global_Q_zero_implies_NEC_saturation
    (d : ReducedNECData)
    (hzero : ∀ r : ℝ, 0 ≤ r →
      physicalQ d r = 0) :
    ∀ r : ℝ, 0 < r →
      d.E r + d.P r = 0 ∧
      d.E r + d.T r = 0 := by
  intro r hr
  have hf := d.horizonless r hr
  have hD : 0 < r - 2 * d.m r :=
    horizon_denominator_positive r (d.m r) hr hf
  let mp := d.C * r^2 * d.E r
  let pp :=
    -(d.E r + d.P r) *
      ((d.m r + d.C * r^3 * d.P r) /
        (r * (r - 2 * d.m r))) +
      2 * (d.T r - d.P r) / r
  let Qp :=
    3 * mp + 3 * d.C * r^2 * d.P r +
      d.C * r^3 * pp
  have hQ :
      HasDerivAt (physicalQ d) Qp r := by
    exact mass_pressure_hasDerivAt
      d.C d.m d.P r mp pp
      (d.mass_eq r hr)
      (d.pressure_eq r hr)
  have hQp : Qp = 0 :=
    constant_on_open_interval_derivative_zero
      (physicalQ d) 0 (r + 1) r 0 Qp
      ⟨hr, by linarith⟩
      (fun x hx => hzero x hx.1.le)
      hQ
  have hODE :
      Qp + physicalPsiPrime d r *
        physicalQ d r =
      d.C * r^2 * (d.E r + d.P r) /
        metricF d.m r +
        2 * d.C * r^2 * (d.E r + d.T r) := by
    exact physical_mass_pressure_ode
      r (d.m r) (d.E r) (d.P r) (d.T r)
      d.C hr hD
  rw [hQp, hzero r hr.le, mul_zero, add_zero] at hODE
  exact nec_source_rigidity
    r (metricF d.m r) d.C
    (d.E r + d.P r) (d.E r + d.T r)
    hr hf d.coupling_pos
    (d.radial_nec r hr)
    (d.tangential_nec r hr)
    hODE.symm

end LightBending

#print axioms LightBending.reduced_weighted_Q_monotone
#print axioms LightBending.exterior_Q_zero_implies_global_Q_zero
#print axioms LightBending.global_Q_zero_implies_NEC_saturation
