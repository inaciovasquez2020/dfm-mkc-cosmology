import Mathlib
import LightBendingOrbit

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter
open scoped Topology

namespace LightBending

/-- Reduced Einstein-matter data on the positive
    areal-radius axis, with regular-center data. -/
structure ReducedNECData where
  m : ℝ → ℝ
  E : ℝ → ℝ
  P : ℝ → ℝ
  T : ℝ → ℝ
  psi : ℝ → ℝ
  C : ℝ
  coupling_pos : 0 < C
  center : m 0 = 0
  m_cont : ContinuousOn m (Ici 0)
  P_cont : ContinuousOn P (Ici 0)
  psi_cont : ContinuousOn psi (Ici 0)
  horizonless : ∀ r : ℝ, 0 < r →
    0 < metricF m r
  radial_nec : ∀ r : ℝ, 0 < r →
    0 ≤ E r + P r
  tangential_nec : ∀ r : ℝ, 0 < r →
    0 ≤ E r + T r
  mass_eq : ∀ r : ℝ, 0 < r →
    HasDerivAt m (C * r^2 * E r) r
  pressure_eq : ∀ r : ℝ, 0 < r →
    HasDerivAt P
      (-(E r + P r) *
        ((m r + C * r^3 * P r) /
          (r * (r - 2 * m r))) +
        2 * (T r - P r) / r) r
  redshift_eq : ∀ r : ℝ, 0 < r →
    HasDerivAt psi
      (C * r^2 * (E r + P r) /
        (r - 2 * m r)) r

noncomputable def physicalQ
    (d : ReducedNECData) (r : ℝ) : ℝ :=
  massPressure d.C d.m d.P r

noncomputable def physicalPsiPrime
    (d : ReducedNECData) (r : ℝ) : ℝ :=
  d.C * r^2 * (d.E r + d.P r) /
    (r - 2 * d.m r)

/-- Global positivity at every positive radius,
    obtained from the verified compact theorem. -/
theorem reduced_data_Q_nonnegative
    (d : ReducedNECData) (r : ℝ)
    (hr : 0 < r) :
    0 ≤ physicalQ d r := by
  have hsub : Icc (0 : ℝ) r ⊆ Ici 0 := by
    intro x hx
    exact hx.1
  have hpositive :
      ∀ x ∈ interior (Icc (0 : ℝ) r),
        0 < x := by
    intro x hx
    rw [interior_Icc] at hx
    exact hx.1
  have h :=
    physical_nec_mass_pressure_nonnegative
      d.m d.E d.P d.T d.psi d.C r
      d.coupling_pos.le hr.le d.center
      (d.m_cont.mono hsub)
      (d.P_cont.mono hsub)
      (d.psi_cont.mono hsub)
      (fun x hx =>
        d.horizonless x (hpositive x hx))
      (fun x hx =>
        d.radial_nec x (hpositive x hx))
      (fun x hx =>
        d.tangential_nec x (hpositive x hx))
      (fun x hx =>
        d.mass_eq x (hpositive x hx))
      (fun x hx =>
        d.pressure_eq x (hpositive x hx))
      (fun x hx =>
        d.redshift_eq x (hpositive x hx))
  exact h r ⟨hr.le, le_rfl⟩

/-- Radial NEC implies nonnegative redshift
    derivative without a separate sign hypothesis. -/
theorem reduced_data_psi_nonnegative
    (d : ReducedNECData) (r : ℝ)
    (hr : 0 < r) :
    0 ≤ physicalPsiPrime d r := by
  have hD :
      0 < r - 2 * d.m r :=
    horizon_denominator_positive
      r (d.m r) hr (d.horizonless r hr)
  exact physical_redshift_nonnegative
    r (d.m r) (d.E r) (d.P r) d.C
    hD d.coupling_pos.le (d.radial_nec r hr)

/-- Correctly extended orbit coefficient at
    the inverse-radius endpoint representing infinity. -/
noncomputable def extendedOrbitK
    (d : ReducedNECData) (B u : ℝ) : ℝ :=
  if u = 0 then B else orbitK d.m d.psi B u

theorem extended_orbit_zero
    (d : ReducedNECData) (B : ℝ) :
    extendedOrbitK d B 0 = B := by
  simp [extendedOrbitK]

theorem extended_orbit_positive_radius
    (d : ReducedNECData) (B u : ℝ)
    (hu : 0 < u) :
    extendedOrbitK d B u =
      orbitK d.m d.psi B u := by
  simp [extendedOrbitK, hu.ne']

/-- Exact physical orbit derivative with the
    mass and redshift equations discharged. -/
theorem reduced_data_orbit_derivative
    (d : ReducedNECData) (B u : ℝ)
    (hu : 0 < u) :
    HasDerivAt (orbitK d.m d.psi B)
      (2 * (physicalQ d u⁻¹ * u^2 +
        physicalPsiPrime d u⁻¹ *
          (orbitK d.m d.psi B u - u^2) /
            u^2)) u := by
  have hr : 0 < u⁻¹ := inv_pos.mpr hu
  have hD : 0 < u⁻¹ - 2 * d.m u⁻¹ :=
    horizon_denominator_positive
      u⁻¹ (d.m u⁻¹) hr
      (d.horizonless u⁻¹ hr)
  have hd :=
    orbit_hasDerivAt d.m d.psi B u
      (d.C * (u⁻¹)^2 * d.E u⁻¹)
      (physicalPsiPrime d u⁻¹)
      hu.ne'
      (d.mass_eq u⁻¹ hr)
      (d.redshift_eq u⁻¹ hr)
  have hs :=
    physical_orbit_slack_identity
      u (d.m u⁻¹) (d.E u⁻¹)
      (d.P u⁻¹) d.C B
      (Real.exp (-2 * d.psi u⁻¹))
      hu hD
  have heq :
      2 * B * Real.exp (-2 * d.psi u⁻¹) *
          physicalPsiPrime d u⁻¹ / u^2 +
        6 * d.m u⁻¹ * u^2 -
        2 * (d.C * (u⁻¹)^2 * d.E u⁻¹) * u =
      2 * (physicalQ d u⁻¹ * u^2 +
        physicalPsiPrime d u⁻¹ *
          (orbitK d.m d.psi B u - u^2) /
            u^2) := by
    dsimp [physicalQ, massPressure,
      physicalPsiPrime, orbitK] at hs ⊢
    linarith only [hs]
  rw [← heq]
  exact hd

/-- Extension at zero does not alter the derivative
    at any strictly positive inverse radius. -/
theorem extended_orbit_derivative
    (d : ReducedNECData) (B u : ℝ)
    (hu : 0 < u) :
    HasDerivAt (extendedOrbitK d B)
      (2 * (physicalQ d u⁻¹ * u^2 +
        physicalPsiPrime d u⁻¹ *
          (extendedOrbitK d B u - u^2) /
            u^2)) u := by
  rw [extended_orbit_positive_radius d B u hu]
  have hd :=
    reduced_data_orbit_derivative d B u hu
  have heq :
      extendedOrbitK d B =ᶠ[𝓝 u]
        orbitK d.m d.psi B := by
    filter_upwards [Ioi_mem_nhds hu] with x hx
    exact extended_orbit_positive_radius
      d B x hx
  first
  | exact hd.congr_of_eventuallyEq heq
  | exact hd.congr_of_eventuallyEq heq.symm

/-- End-to-end differential comparison from the
    reduced physical equations.

    No independent Q positivity or orbit ODE
    hypothesis is required. -/
theorem physical_nec_orbit_comparison
    (d : ReducedNECData) (B u0 : ℝ)
    (hu0 : 0 < u0)
    (hcont :
      ContinuousOn (extendedOrbitK d B)
        (Icc 0 u0))
    (hturn :
      extendedOrbitK d B u0 = u0^2)
    (hadmissible :
      ∀ u ∈ Ioo 0 u0,
        0 ≤ extendedOrbitK d B u - u^2) :
    ∀ u ∈ Icc 0 u0,
      extendedOrbitK d B u - u^2 ≤
        u0^2 - u^2 := by
  apply nec_scattering_comparison
    (extendedOrbitK d B)
    (fun u => physicalQ d u⁻¹)
    (fun u => physicalPsiPrime d u⁻¹)
    u0 hu0 hcont hturn
  · intro u hu
    rw [interior_Icc] at hu
    exact reduced_data_Q_nonnegative
      d u⁻¹ (inv_pos.mpr hu.1)
  · intro u hu
    rw [interior_Icc] at hu
    exact reduced_data_psi_nonnegative
      d u⁻¹ (inv_pos.mpr hu.1)
  · intro u hu
    rw [interior_Icc] at hu
    exact hadmissible u hu
  · intro u hu
    rw [interior_Icc] at hu
    exact extended_orbit_derivative
      d B u hu.1

/-- Physical pointwise scattering inequality
    from the reduced Einstein-matter equations. -/
theorem physical_nec_integrand_comparison
    (d : ReducedNECData) (B u0 : ℝ)
    (hu0 : 0 < u0)
    (hcont :
      ContinuousOn (extendedOrbitK d B)
        (Icc 0 u0))
    (hturn :
      extendedOrbitK d B u0 = u0^2)
    (hadmissible :
      ∀ u ∈ Ioo 0 u0,
        0 < extendedOrbitK d B u - u^2) :
    ∀ u ∈ Ioo 0 u0,
      1 / Real.sqrt (u0^2 - u^2) ≤
        1 / Real.sqrt
          (extendedOrbitK d B u - u^2) := by
  intro u hu
  have hcompare :=
    physical_nec_orbit_comparison
      d B u0 hu0 hcont hturn
      (fun x hx => (hadmissible x hx).le)
      u ⟨hu.1.le, hu.2.le⟩
  exact scattering_flat_integrand_lower
    (extendedOrbitK d B) u u0
    (hadmissible u hu) hcompare

end LightBending

#print axioms LightBending.reduced_data_Q_nonnegative
#print axioms LightBending.reduced_data_psi_nonnegative
#print axioms LightBending.extended_orbit_zero
#print axioms LightBending.extended_orbit_positive_radius
#print axioms LightBending.reduced_data_orbit_derivative
#print axioms LightBending.extended_orbit_derivative
#print axioms LightBending.physical_nec_orbit_comparison
#print axioms LightBending.physical_nec_integrand_comparison
