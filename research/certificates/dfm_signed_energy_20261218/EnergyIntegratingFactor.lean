import EnergyDifferentialBound

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_energy_factor_derivative
    (C r : ℝ)
    (hr : 0 < r) :
    HasDerivAt
      (fun x : ℝ => Real.exp (-C/(2*x^2)))
      (Real.exp (-C/(2*r^2))*(C/r^3)) r := by

  have hx :
      HasDerivAt (fun x : ℝ => x) 1 r :=
    hasDerivAt_id r

  have hd :
      HasDerivAt
        (fun x : ℝ => 2*x^2)
        (2*(2*r)) r := by
    have h := (hx.pow 2).const_mul 2
    convert h using 1 <;> ring

  have hden : 2*r^2 ≠ 0 := by
    positivity

  have hq :=
    (hasDerivAt_const r (-C)).div hd hden

  have he := hq.exp

  convert he using 1 <;>
    simp only [Pi.div_apply] <;>
    field_simp [ne_of_gt hr] <;> ring

theorem radial_integrating_factor_monotone
    (C R : ℝ)
    (Q D : ℝ → ℝ)
    (hR : 0 < R)
    (hd : ∀ r : ℝ, R < r →
      HasDerivAt Q (D r) r)
    (hlower : ∀ r : ℝ, R < r →
      -C*Q r/r^3 ≤ D r) :
    MonotoneOn
      (fun r : ℝ =>
        Real.exp (-C/(2*r^2))*Q r)
      (Ioi R) := by

  let H : ℝ → ℝ :=
    fun r => Real.exp (-C/(2*r^2))*Q r

  have hHd : ∀ r : ℝ, R < r →
      HasDerivAt H
        (Real.exp (-C/(2*r^2))*
          (D r+C*Q r/r^3)) r := by

    intro r hr

    have hr0 : 0 < r := hR.trans hr

    have h :=
      (radial_energy_factor_derivative
        C r hr0).mul (hd r hr)

    dsimp [H]

    convert h using 1 <;> ring

  change MonotoneOn H (Ioi R)

  apply monotoneOn_of_deriv_nonneg
    (convex_Ioi R)

  · intro x hx
    exact
      (hHd x hx).continuousAt.continuousWithinAt

  · intro x hx
    have hx' : x ∈ Ioi R :=
      interior_subset hx
    exact
      (hHd x hx').differentiableAt.differentiableWithinAt

  · intro x hx
    have hx' : x ∈ Ioi R :=
      interior_subset hx

    rw [(hHd x hx').deriv]

    have hh := hlower x hx'

    have hnonneg :
        0 ≤ D x+C*Q x/x^3 := by
      have he :
          -C*Q x/x^3 =
            -(C*Q x/x^3) := by ring
      rw [he] at hh
      linarith

    exact mul_nonneg
      (Real.exp_pos _).le hnonneg

theorem radial_positive_energy_persistent
    (C R : ℝ)
    (Q : ℝ → ℝ)
    (hR : 0 < R)
    (hC : 0 ≤ C)
    (hmono : MonotoneOn
      (fun r : ℝ =>
        Real.exp (-C/(2*r^2))*Q r)
      (Ioi R))
    (hQ : ∀ r : ℝ, R < r → 0 ≤ Q r)
    (x : ℝ)
    (hx : R < x)
    (hpos : 0 < Q x) :
    ∃ c : ℝ, 0 < c ∧
      ∀ r : ℝ, x ≤ r → c ≤ Q r := by

  let c : ℝ :=
    Real.exp (-C/(2*x^2))*Q x

  have hc : 0 < c := by
    dsimp [c]
    exact mul_pos (Real.exp_pos _) hpos

  refine ⟨c, hc, ?_⟩

  intro r hr

  have hRr : R < r := hx.trans_le hr
  have hr0 : 0 < r := hR.trans hRr

  have hm := hmono hx hRr hr

  change c ≤
    Real.exp (-C/(2*r^2))*Q r at hm

  have hexp0 : -C/(2*r^2) ≤ 0 := by
    apply div_nonpos_of_nonpos_of_nonneg
    · linarith
    · positivity

  have hexp :
      Real.exp (-C/(2*r^2)) ≤ 1 := by
    calc
      Real.exp (-C/(2*r^2))
          ≤ Real.exp 0 :=
            Real.exp_le_exp.mpr hexp0
      _ = 1 := Real.exp_zero

  have hmul :=
    mul_le_mul_of_nonneg_right
      hexp (hQ r hRr)

  exact hm.trans
    (by simpa only [one_mul] using hmul)

theorem radial_corrected_energy_lower_bound
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (R : ℝ)
    (hR : 0 < R)
    (hM : M < 0)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hcoer : ∀ r : ℝ, R < r →
      (p r+f r/2)^2/(2*r) +
        (-M)*r*(f r)^2/4 ≤
        radialCorrectedEnergy N M L f p r)
    (x : ℝ)
    (hx : R < x)
    (hpos : 0 <
      radialCorrectedEnergy N M L f p x) :
    ∃ c : ℝ, 0 < c ∧
      ∀ r : ℝ, x ≤ r →
        c ≤ radialCorrectedEnergy N M L f p r := by

  let C := radialEnergyLossConstant N M
  let Q := radialCorrectedEnergy N M L f p
  let D : ℝ → ℝ :=
    fun r => (N-1/4)*(f r)^2/r^2 +
      L*(f r)^4/4

  have hC : 0 ≤ C :=
    radial_energy_loss_constant_nonneg N M hM

  have hd : ∀ r : ℝ, R < r →
      HasDerivAt Q (D r) r := by
    intro r hr
    have hr0 : 0 < r := hR.trans hr
    exact radial_corrected_energy_derivative
      N M L f p r hr0
      (hf r hr0) (hp r hr0)

  have hlower : ∀ r : ℝ, R < r →
      -C*Q r/r^3 ≤ D r := by
    intro r hr
    exact
      radial_corrected_energy_differential_lower_bound
        N M L f p r (hR.trans hr)
        hM hL (hcoer r hr)

  have hm :=
    radial_integrating_factor_monotone
      C R Q D hR hd hlower

  have hQ : ∀ r : ℝ, R < r → 0 ≤ Q r := by
    intro r hr
    have hr0 : 0 < r := hR.trans hr
    have hμ : 0 < -M := by linarith
    have hnonneg :
        0 ≤ (p r+f r/2)^2/(2*r) +
          (-M)*r*(f r)^2/4 := by
      positivity
    exact hnonneg.trans (hcoer r hr)

  exact radial_positive_energy_persistent
    C R Q hR hC hm hQ x hx hpos

end

end DFMMKC

#print axioms DFMMKC.radial_energy_factor_derivative
#print axioms DFMMKC.radial_integrating_factor_monotone
#print axioms DFMMKC.radial_positive_energy_persistent
#print axioms DFMMKC.radial_corrected_energy_lower_bound
