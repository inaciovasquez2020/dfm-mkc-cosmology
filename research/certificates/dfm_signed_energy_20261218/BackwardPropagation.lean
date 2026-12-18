import EnergyTailContradiction

open Set Filter MeasureTheory
open scoped Topology

namespace DFMMKC

noncomputable section

theorem radial_state_energy_derivative
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ)
    (hf : HasDerivAt f (p r/r) r)
    (hp : HasDerivAt p
      (N*f r/r+M*r*f r+L*r*(f r)^3) r) :
    HasDerivAt
      (fun x => (f x)^2+(p x)^2)
      (2*(f r*p r)*
        ((1+N)/r+M*r+L*r*(f r)^2)) r := by

  have h := (hf.pow 2).add (hp.pow 2)

  convert h using 1 <;>
    (try simp only [Pi.add_apply, Pi.pow_apply]) <;>
    ring

theorem radial_state_energy_backward_bound
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (α b B r : ℝ)
    (hα : 0 < α)
    (hαr : α ≤ r)
    (hrb : r ≤ b)
    (hB : 0 ≤ B)
    (hL : 0 ≤ L)
    (hfB : abs (f r) ≤ B) :
    -((1+abs N)/α+abs M*b+L*b*B^2)*
      ((f r)^2+(p r)^2) ≤
      2*(f r*p r)*
        ((1+N)/r+M*r+L*r*(f r)^2) := by

  have hr : 0 < r := hα.trans_le hαr
  have hb : 0 < b := hr.trans_le hrb

  let K : ℝ :=
    (1+abs N)/α+abs M*b+L*b*B^2

  let A : ℝ :=
    (1+N)/r+M*r+L*r*(f r)^2

  have hK : 0 ≤ K := by
    dsimp [K]
    positivity

  have hF2 : (f r)^2 ≤ B^2 := by
    have h :=
      mul_nonneg
        (sub_nonneg.mpr hfB)
        (add_nonneg hB (abs_nonneg (f r)))
    have hs :
        (abs (f r))^2 ≤ B^2 := by
      nlinarith only [h]
    simpa only [sq_abs] using hs

  have hangular :
      abs ((1+N)/r) ≤
        (1+abs N)/α := by

    rw [abs_div, abs_of_pos hr]

    have hnum :
        abs (1+N) ≤ 1+abs N := by
      calc
        abs (1+N) ≤ abs (1 : ℝ)+abs N :=
          abs_add_le _ _
        _ = 1+abs N := by norm_num

    calc
      abs (1+N)/r ≤ (1+abs N)/r :=
        div_le_div_of_nonneg_right hnum hr.le
      _ ≤ (1+abs N)/α := by
        apply (div_le_div_iff₀ hr hα).2
        exact mul_le_mul_of_nonneg_left
          hαr (by positivity)

  have hmass :
      abs (M*r) ≤ abs M*b := by
    rw [abs_mul, abs_of_pos hr]
    exact mul_le_mul_of_nonneg_left
      hrb (abs_nonneg M)

  have hquart0 :
      0 ≤ L*r*(f r)^2 := by positivity

  have hquart :
      abs (L*r*(f r)^2) ≤ L*b*B^2 := by

    rw [abs_of_nonneg hquart0]

    have h1 : L*r ≤ L*b :=
      mul_le_mul_of_nonneg_left hrb hL

    exact mul_le_mul h1 hF2
      (sq_nonneg (f r))
      (by positivity)

  have hA : abs A ≤ K := by
    dsimp [A, K]

    calc
      abs ((1+N)/r+M*r+L*r*(f r)^2)
          ≤ abs ((1+N)/r+M*r)+
              abs (L*r*(f r)^2) :=
                abs_add_le _ _
      _ ≤ abs ((1+N)/r)+abs (M*r)+
              abs (L*r*(f r)^2) := by
        linarith only [
          abs_add_le ((1+N)/r) (M*r)]
      _ ≤ (1+abs N)/α+abs M*b+L*b*B^2 := by
        linarith only [hangular, hmass, hquart]

  have hfp :
      abs (2*(f r*p r)) ≤
        (f r)^2+(p r)^2 := by

    apply abs_le.mpr
    constructor
    · nlinarith only [sq_nonneg (f r+p r)]
    · nlinarith only [sq_nonneg (f r-p r)]

  have hprod :
      abs (2*(f r*p r)*A) ≤
        ((f r)^2+(p r)^2)*K := by

    rw [abs_mul]

    exact mul_le_mul hfp hA
      (abs_nonneg A)
      (by positivity)

  have hneg :
      -(((f r)^2+(p r)^2)*K) ≤
        2*(f r*p r)*A :=
    (abs_le.mp hprod).1

  change -K*((f r)^2+(p r)^2) ≤
    2*(f r*p r)*A

  calc
    -K*((f r)^2+(p r)^2) =
        -(((f r)^2+(p r)^2)*K) := by ring
    _ ≤ 2*(f r*p r)*A := hneg

theorem nonnegative_energy_backward_zero
    (K α b : ℝ)
    (E D : ℝ → ℝ)
    (hαb : α ≤ b)
    (hE : ∀ r ∈ Icc α b, 0 ≤ E r)
    (hd : ∀ r ∈ Icc α b,
      HasDerivAt E (D r) r)
    (hlower : ∀ r ∈ Icc α b,
      -K*E r ≤ D r)
    (hb : E b = 0) :
    ∀ r ∈ Icc α b, E r = 0 := by

  let H : ℝ → ℝ :=
    fun r => Real.exp (K*r)*E r

  have hHd : ∀ r ∈ Icc α b,
      HasDerivAt H
        (Real.exp (K*r)*(K*E r+D r)) r := by

    intro r hr

    have hx :
        HasDerivAt (fun x : ℝ => x) 1 r :=
      hasDerivAt_id r

    have he :=
      (hx.const_mul K).exp

    have h := he.mul (hd r hr)

    dsimp [H]

    convert h using 1 <;> ring

  have hm : MonotoneOn H (Icc α b) := by

    apply monotoneOn_of_deriv_nonneg
      (convex_Icc α b)

    · intro r hr
      exact
        (hHd r hr).continuousAt.continuousWithinAt

    · intro r hr
      have hr' : r ∈ Icc α b :=
        interior_subset hr
      exact
        (hHd r hr').differentiableAt.differentiableWithinAt

    · intro r hr
      have hr' : r ∈ Icc α b :=
        interior_subset hr

      rw [(hHd r hr').deriv]

      have hh := hlower r hr'

      have hnonneg : 0 ≤ K*E r+D r := by
        linarith

      exact mul_nonneg
        (Real.exp_pos _).le hnonneg

  intro r hr

  have hbmem : b ∈ Icc α b :=
    ⟨hαb, le_rfl⟩

  have hbound := hm hr hbmem hr.2

  change Real.exp (K*r)*E r ≤
    Real.exp (K*b)*E b at hbound

  rw [hb, mul_zero] at hbound

  by_contra hn

  have hpos : 0 < E r :=
    lt_of_le_of_ne (hE r hr) (Ne.symm hn)

  have hprod :
      0 < Real.exp (K*r)*E r :=
    mul_pos (Real.exp_pos _) hpos

  exact (not_lt_of_ge hbound) hprod

theorem radial_zero_propagates_backward
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (b : ℝ)
    (hb : 0 < b)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r+M*r*f r+L*r*(f r)^3) r)
    (hfb : f b = 0)
    (hpb : p b = 0) :
    ∀ α : ℝ, 0 < α → α ≤ b →
      f α = 0 ∧ p α = 0 := by

  intro α hα hαb

  have hcont : ContinuousOn f (Icc α b) := by
    intro r hr
    exact
      (hf r (hα.trans_le hr.1)).continuousAt.continuousWithinAt

  have hcontabs :
      ContinuousOn (fun r => abs (f r))
        (Icc α b) :=
    hcont.abs

  have hnonempty : (Icc α b).Nonempty :=
    ⟨α, le_rfl, hαb⟩

  obtain ⟨z, hz, hmax⟩ :=
    isCompact_Icc.exists_isMaxOn
      hnonempty hcontabs

  let B : ℝ := abs (f z)

  have hB : 0 ≤ B :=
    abs_nonneg _

  have hBbound :
      ∀ r ∈ Icc α b, abs (f r) ≤ B := by
    intro r hr
    exact hmax hr

  let K : ℝ :=
    (1+abs N)/α+abs M*b+L*b*B^2

  let E : ℝ → ℝ :=
    fun r => (f r)^2+(p r)^2

  let D : ℝ → ℝ :=
    fun r => 2*(f r*p r)*
      ((1+N)/r+M*r+L*r*(f r)^2)

  have hE : ∀ r ∈ Icc α b, 0 ≤ E r := by
    intro r hr
    dsimp [E]
    positivity

  have hd : ∀ r ∈ Icc α b,
      HasDerivAt E (D r) r := by
    intro r hr
    have hr0 : 0 < r := hα.trans_le hr.1
    exact radial_state_energy_derivative
      N M L f p r (hf r hr0) (hp r hr0)

  have hlower : ∀ r ∈ Icc α b,
      -K*E r ≤ D r := by
    intro r hr
    exact radial_state_energy_backward_bound
      N M L f p α b B r hα hr.1 hr.2
      hB hL (hBbound r hr)

  have hEb : E b = 0 := by
    simp [E, hfb, hpb]

  have hzero :=
    nonnegative_energy_backward_zero
      K α b E D hαb hE hd hlower hEb
      α ⟨le_rfl, hαb⟩

  change (f α)^2+(p α)^2 = 0 at hzero

  constructor
  · by_contra hn
    have hpos : 0 < (f α)^2 := by positivity
    nlinarith only [hzero, hpos, sq_nonneg (p α)]
  · by_contra hn
    have hpos : 0 < (p α)^2 := by positivity
    nlinarith only [hzero, hpos, sq_nonneg (f α)]

end

end DFMMKC

#print axioms DFMMKC.radial_state_energy_derivative
#print axioms DFMMKC.radial_state_energy_backward_bound
#print axioms DFMMKC.nonnegative_energy_backward_zero
#print axioms DFMMKC.radial_zero_propagates_backward
