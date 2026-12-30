import Mathlib
import LightBendingGlobalRigidity

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter MeasureTheory
open scoped Topology

namespace LightBending

theorem positive_axis_constant_of_zero_derivative
    (f : ℝ → ℝ)
    (hd : ∀ r : ℝ, 0 < r → HasDerivAt f 0 r) :
    ∀ r : ℝ, 0 < r → f r = f 1 := by
  have hc : ContinuousOn f (Ioi 0) := by
    intro r hr
    exact (hd r hr).continuousAt.continuousWithinAt
  have hm : MonotoneOn f (Ioi 0) := by
    apply monotoneOn_of_deriv_nonneg
      (convex_Ioi (0 : ℝ)) hc
    · intro r hr
      rw [interior_Ioi] at hr
      exact (hd r hr).differentiableAt.differentiableWithinAt
    · intro r hr
      rw [interior_Ioi] at hr
      rw [(hd r hr).deriv]
  have hn : MonotoneOn (fun r => -f r) (Ioi 0) := by
    apply monotoneOn_of_deriv_nonneg
      (convex_Ioi (0 : ℝ)) hc.neg
    · intro r hr
      rw [interior_Ioi] at hr
      exact (hd r hr).neg.differentiableAt.differentiableWithinAt
    · intro r hr
      rw [interior_Ioi] at hr
      have hneg :
          HasDerivAt (fun x : ℝ => -f x) 0 r := by
        simpa using (hd r hr).neg
      rw [hneg.deriv]
  intro r hr
  have h1 : (1 : ℝ) ∈ Ioi 0 := by norm_num
  have hr' : r ∈ Ioi (0 : ℝ) := hr
  rcases le_total r 1 with h | h
  · have hle := hm hr' h1 h
    have hge := hn hr' h1 h
    dsimp only at hge
    linarith
  · have hge := hm h1 hr' h
    have hle := hn h1 hr' h
    dsimp only at hle
    linarith

theorem saturated_pressure_constant
    (d : ReducedNECData)
    (hsat : ∀ r : ℝ, 0 < r →
      d.E r + d.P r = 0 ∧
      d.E r + d.T r = 0) :
    ∀ r : ℝ, 0 < r → d.P r = d.P 1 := by
  apply positive_axis_constant_of_zero_derivative
  intro r hr
  have h := hsat r hr
  have ht : d.T r - d.P r = 0 := by
    linarith [h.1, h.2]
  have hd := d.pressure_eq r hr
  rw [h.1, ht] at hd
  simpa using hd

theorem saturated_redshift_constant
    (d : ReducedNECData)
    (hsat : ∀ r : ℝ, 0 < r →
      d.E r + d.P r = 0 ∧
      d.E r + d.T r = 0) :
    ∀ r : ℝ, 0 < r → d.psi r = d.psi 1 := by
  apply positive_axis_constant_of_zero_derivative
  intro r hr
  have hd := d.redshift_eq r hr
  rw [(hsat r hr).1] at hd
  simpa using hd

theorem asymptotic_constant_zero
    (f : ℝ → ℝ) (c : ℝ)
    (hconst : ∀ r : ℝ, 0 < r → f r = c)
    (hlim : Tendsto f atTop (𝓝 0)) :
    c = 0 := by
  have heq :
      f =ᶠ[atTop] (fun _ : ℝ => c) := by
    filter_upwards [eventually_gt_atTop (0 : ℝ)]
      with r hr
    exact hconst r hr
  have hlim' :
      Tendsto (fun _ : ℝ => c) atTop (𝓝 0) :=
    hlim.congr' heq
  exact tendsto_nhds_unique tendsto_const_nhds hlim'

theorem global_Q_zero_asymptotic_pressure_zero
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (hQ : ∀ r : ℝ, 0 ≤ r → physicalQ d r = 0)
    (hP : ∀ r : ℝ, 0 < r → d.P r = d.P 1) :
    d.P 1 = 0 := by
  have hi :
      Tendsto (fun r : ℝ => r⁻¹) atTop (𝓝 0) :=
    tendsto_inv_atTop_zero
  have hlim :
      Tendsto
        (fun r : ℝ => (d.m r / r) * (r⁻¹)^2)
        atTop (𝓝 0) := by
    simpa using ha.mass_ratio.mul (hi.pow 2)
  have hconst : ∀ r : ℝ, 0 < r →
      (d.m r / r) * (r⁻¹)^2 =
        -(d.C * d.P 1) / 3 := by
    intro r hr
    have h := hQ r hr.le
    change 3 * d.m r + d.C * r^3 * d.P r = 0 at h
    rw [hP r hr] at h
    field_simp [hr.ne']
    <;> nlinarith [h]
  have hz :=
    asymptotic_constant_zero
      (fun r : ℝ => (d.m r / r) * (r⁻¹)^2)
      (-(d.C * d.P 1) / 3)
      hconst hlim
  have hm : d.C * d.P 1 = 0 := by
    linarith
  exact (mul_eq_zero.mp hm).resolve_left d.coupling_pos.ne'

theorem zero_deflection_global_minkowski_reduced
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
    ∀ r : ℝ, 0 < r →
      d.m r = 0 ∧
      d.psi r = 0 ∧
      d.E r = 0 ∧
      d.P r = 0 ∧
      d.T r = 0 ∧
      metricF d.m r = 1 := by
  have hext :=
    zero_deflection_exterior_rigidity
      d ha B u0 a hB hu0 ha0
      hturn hadmissible hderiv hzero
  have hQ :=
    exterior_Q_zero_implies_global_Q_zero
      d u0 hu0 (fun u hu => (hext u hu).1)
  have hsat :=
    global_Q_zero_implies_NEC_saturation d hQ
  have hP := saturated_pressure_constant d hsat
  have hpsi := saturated_redshift_constant d hsat
  have hP0 :=
    global_Q_zero_asymptotic_pressure_zero
      d ha hQ hP
  have hpsi0 :=
    asymptotic_constant_zero
      d.psi (d.psi 1) hpsi ha.redshift
  intro r hr
  have hp : d.P r = 0 :=
    (hP r hr).trans hP0
  have hps : d.psi r = 0 :=
    (hpsi r hr).trans hpsi0
  have he : d.E r = 0 := by
    linarith [(hsat r hr).1]
  have ht : d.T r = 0 := by
    linarith [(hsat r hr).2]
  have hm : d.m r = 0 := by
    have h := hQ r hr.le
    change 3 * d.m r + d.C * r^3 * d.P r = 0 at h
    rw [hp, mul_zero, add_zero] at h
    linarith
  have hf : metricF d.m r = 1 := by
    simp [metricF, hm]
  exact ⟨hm, hps, he, hp, ht, hf⟩

end LightBending

#print axioms LightBending.positive_axis_constant_of_zero_derivative
#print axioms LightBending.saturated_pressure_constant
#print axioms LightBending.saturated_redshift_constant
#print axioms LightBending.asymptotic_constant_zero
#print axioms LightBending.global_Q_zero_asymptotic_pressure_zero
#print axioms LightBending.zero_deflection_global_minkowski_reduced
