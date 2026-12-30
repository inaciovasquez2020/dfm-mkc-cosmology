import Mathlib
import LightBendingIntegrated

set_option autoImplicit false
set_option maxHeartbeats 1000000

open Set Filter
open scoped Topology

namespace LightBending

/-- The two asymptotic limits needed for the
    normalized scattering orbit. -/
structure ReducedAsymptoticData
    (d : ReducedNECData) : Prop where
  mass_ratio :
    Tendsto (fun r : ℝ => d.m r / r)
      atTop (𝓝 0)
  redshift :
    Tendsto d.psi atTop (𝓝 0)

/-- Algebraic rewriting of the mass term,
    avoiding any assertion that m is bounded. -/
theorem asymptotic_mass_rewrite
    (m : ℝ → ℝ) (u : ℝ)
    (hu : u ≠ 0) :
    2 * m u⁻¹ * u^3 =
      2 * (m u⁻¹ / u⁻¹) * u^2 := by
  rw [div_inv_eq_mul]
  ring

/-- Inverse radius tends to spatial infinity
    along the strictly positive axis. -/
theorem inverse_radius_at_infinity :
    Tendsto (fun u : ℝ => u⁻¹)
      (𝓝[>] (0 : ℝ)) atTop := by
  exact tendsto_inv_nhdsGT_zero

/-- The mass contribution vanishes at the
    asymptotic endpoint. -/
theorem asymptotic_orbit_mass_zero
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d) :
    Tendsto
      (fun u : ℝ => 2 * d.m u⁻¹ * u^3)
      (𝓝[>] (0 : ℝ)) (𝓝 0) := by
  have hm :
      Tendsto
        (fun u : ℝ => d.m u⁻¹ / u⁻¹)
        (𝓝[>] (0 : ℝ)) (𝓝 0) :=
    ha.mass_ratio.comp inverse_radius_at_infinity
  have hu :
      Tendsto (fun u : ℝ => u)
        (𝓝[>] (0 : ℝ)) (𝓝 0) :=
    nhdsWithin_le_nhds
  have h :
      Tendsto
        (fun u : ℝ =>
          2 * (d.m u⁻¹ / u⁻¹) * u^2)
        (𝓝[>] (0 : ℝ)) (𝓝 0) := by
    simpa using
      (tendsto_const_nhds.mul hm).mul (hu.pow 2)
  have heq :
      (fun u : ℝ =>
        2 * (d.m u⁻¹ / u⁻¹) * u^2)
        =ᶠ[𝓝[>] (0 : ℝ)]
      (fun u : ℝ => 2 * d.m u⁻¹ * u^3) := by
    apply Filter.Eventually.of_forall
    intro u
    dsimp only
    rw [div_inv_eq_mul]
    ring
  exact h.congr' heq

/-- Normalization of the redshift contribution
    at infinity. -/
theorem asymptotic_orbit_redshift
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B : ℝ) :
    Tendsto
      (fun u : ℝ =>
        B * Real.exp (-2 * d.psi u⁻¹))
      (𝓝[>] (0 : ℝ)) (𝓝 B) := by
  have hp :
      Tendsto (fun u : ℝ => d.psi u⁻¹)
        (𝓝[>] (0 : ℝ)) (𝓝 0) :=
    ha.redshift.comp inverse_radius_at_infinity
  have hn :
      Tendsto (fun u : ℝ => -2 * d.psi u⁻¹)
        (𝓝[>] (0 : ℝ)) (𝓝 0) := by
    simpa using
      (tendsto_const_nhds :
        Tendsto (fun _ : ℝ => (-2 : ℝ))
          (𝓝[>] (0 : ℝ)) (𝓝 (-2))).mul hp
  have he :
      Tendsto
        (fun u : ℝ =>
          Real.exp (-2 * d.psi u⁻¹))
        (𝓝[>] (0 : ℝ)) (𝓝 1) := by
    simpa using
      (Real.continuous_exp.continuousAt
        (x := (0 : ℝ))).tendsto.comp hn
  simpa using
    (tendsto_const_nhds :
      Tendsto (fun _ : ℝ => B)
        (𝓝[>] (0 : ℝ)) (𝓝 B)).mul he

/-- Exact asymptotic orbit normalization. -/
theorem asymptotic_orbit_limit
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B : ℝ) :
    Tendsto (orbitK d.m d.psi B)
      (𝓝[>] (0 : ℝ)) (𝓝 B) := by
  change Tendsto
    (fun u : ℝ =>
      B * Real.exp (-2 * d.psi u⁻¹) +
        2 * d.m u⁻¹ * u^3)
    (𝓝[>] (0 : ℝ)) (𝓝 B)
  simpa only [add_zero] using
    (asymptotic_orbit_redshift d ha B).add
      (asymptotic_orbit_mass_zero d ha)

/-- The extended orbit has the same positive-side
    limit as the original orbit. -/
theorem extended_orbit_right_limit
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B : ℝ) :
    Tendsto (extendedOrbitK d B)
      (𝓝[>] (0 : ℝ)) (𝓝 B) := by
  have heq :
      orbitK d.m d.psi B
        =ᶠ[𝓝[>] (0 : ℝ)]
      extendedOrbitK d B := by
    have hpos :
        Ioi (0 : ℝ) ∈ 𝓝[>] (0 : ℝ) :=
      self_mem_nhdsWithin
    filter_upwards [hpos] with u hu
    exact
      (extended_orbit_positive_radius
        d B u hu).symm
  exact (asymptotic_orbit_limit d ha B).congr' heq

/-- Continuity at zero on the closed positive
    half-axis. The isolated endpoint value is
    explicitly included. -/
theorem extended_orbit_continuousAt_zero
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B : ℝ) :
    ContinuousWithinAt (extendedOrbitK d B)
      (Ici 0) 0 := by
  rw [ContinuousWithinAt, extended_orbit_zero]
  have hright :=
    extended_orbit_right_limit d ha B
  have hpoint :
      Tendsto (extendedOrbitK d B)
        (𝓝[{(0 : ℝ)}] 0) (𝓝 B) := by
    rw [nhdsWithin_singleton]
    simpa only [extended_orbit_zero] using
      (tendsto_pure_nhds (extendedOrbitK d B) (0 : ℝ))
  have hset :
      Ici (0 : ℝ) = Ioi 0 ∪ {0} := by
    ext x
    simp only [mem_Ici, mem_union,
      mem_Ioi, mem_singleton_iff]
    constructor
    · intro hx
      rcases lt_or_eq_of_le hx with h | h
      · exact Or.inl h
      · exact Or.inr h.symm
    · intro hx
      rcases hx with h | h
      · exact h.le
      · exact h.ge
  rw [hset, nhdsWithin_union]
  exact tendsto_sup.2 ⟨hright, hpoint⟩

/-- Continuity on the complete scattering interval
    is now a consequence of the physical and
    asymptotic hypotheses. -/
theorem extended_orbit_continuousOn
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B u0 : ℝ) :
    ContinuousOn (extendedOrbitK d B)
      (Icc 0 u0) := by
  intro u hu
  by_cases hz : u = 0
  · subst u
    apply
      (extended_orbit_continuousAt_zero
        d ha B).mono
    intro x hx
    exact hx.1
  · have hpos : 0 < u :=
      lt_of_le_of_ne hu.1 (Ne.symm hz)
    exact
      (extended_orbit_derivative
        d B u hpos).continuousAt.continuousWithinAt

/-- Physical orbit comparison with endpoint
    continuity discharged by asymptotic flatness. -/
theorem asymptotically_flat_nec_orbit_comparison
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B u0 : ℝ)
    (hu0 : 0 < u0)
    (hturn :
      extendedOrbitK d B u0 = u0^2)
    (hadmissible :
      ∀ u ∈ Ioo 0 u0,
        0 ≤ extendedOrbitK d B u - u^2) :
    ∀ u ∈ Icc 0 u0,
      extendedOrbitK d B u - u^2 ≤
        u0^2 - u^2 := by
  exact physical_nec_orbit_comparison
    d B u0 hu0
    (extended_orbit_continuousOn d ha B u0)
    hturn hadmissible

/-- Physical scattering integrand comparison
    without an independent continuity assumption. -/
theorem asymptotically_flat_nec_integrand_comparison
    (d : ReducedNECData)
    (ha : ReducedAsymptoticData d)
    (B u0 : ℝ)
    (hu0 : 0 < u0)
    (hturn :
      extendedOrbitK d B u0 = u0^2)
    (hadmissible :
      ∀ u ∈ Ioo 0 u0,
        0 < extendedOrbitK d B u - u^2) :
    ∀ u ∈ Ioo 0 u0,
      1 / Real.sqrt (u0^2 - u^2) ≤
        1 / Real.sqrt
          (extendedOrbitK d B u - u^2) := by
  exact physical_nec_integrand_comparison
    d B u0 hu0
    (extended_orbit_continuousOn d ha B u0)
    hturn hadmissible

end LightBending

#print axioms LightBending.asymptotic_mass_rewrite
#print axioms LightBending.inverse_radius_at_infinity
#print axioms LightBending.asymptotic_orbit_mass_zero
#print axioms LightBending.asymptotic_orbit_redshift
#print axioms LightBending.asymptotic_orbit_limit
#print axioms LightBending.extended_orbit_right_limit
#print axioms LightBending.extended_orbit_continuousAt_zero
#print axioms LightBending.extended_orbit_continuousOn
#print axioms LightBending.asymptotically_flat_nec_orbit_comparison
#print axioms LightBending.asymptotically_flat_nec_integrand_comparison
