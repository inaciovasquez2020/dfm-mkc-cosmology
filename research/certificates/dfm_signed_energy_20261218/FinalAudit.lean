import Mathlib

open Set Filter
open scoped Topology

namespace DFMMKC

noncomputable section

-- STAGE 1

theorem exact_dust_density_amplitude_identity
    (rho pressure alpha v T M f : ℝ)
    (hrho :
      rho = (alpha*v^2 + T + M*f^2)/2)
    (hp :
      pressure = (alpha*v^2 + T - M*f^2)/2)
    (hdust : pressure = 0) :
    rho = M*f^2 := by
  linarith

-- STAGE 2

structure ExactDustBranch
    (I : Set ℝ)
    (alpha beta M Q C : ℝ)
    (a H f v T rho pressure : ℝ → ℝ) : Prop where
  domain : IsOpen I
  ha : ∀ t ∈ I, 0 < a t
  halpha : 0 < alpha
  hbeta : 0 < beta
  hmass : 0 < M
  hC : 0 < C
  hf : ∀ t ∈ I, 0 < f t
  amplitude_derivative :
    ∀ t ∈ I, HasDerivAt f (v t) t
  density :
    ∀ t ∈ I,
      rho t =
        (alpha*(v t)^2 + T t + M*(f t)^2)/2
  pressure_definition :
    ∀ t ∈ I,
      pressure t =
        (alpha*(v t)^2 + T t - M*(f t)^2)/2
  dust :
    ∀ t ∈ I, pressure t = 0
  conservation :
    ∀ t ∈ I,
      HasDerivAt rho (-3*H t*rho t) t
  conserved_density :
    ∀ t ∈ I, (a t)^3*rho t = C
  conserved_charge :
    ∀ t ∈ I,
      beta*(a t)^6*(f t)^2*T t = Q^2

theorem exact_dust_forces_constant_hubble_squared
    (I : Set ℝ)
    (alpha beta M Q C : ℝ)
    (a H f v T rho pressure : ℝ → ℝ)
    (B : ExactDustBranch I alpha beta M Q C
      a H f v T rho pressure) :
    ∀ t ∈ I,
      (H t)^2 =
        (4*(M*beta*C^2-Q^2*M^2)) /
          (9*alpha*beta*C^2) := by
  have hid : ∀ t ∈ I, rho t = M*(f t)^2 := by
    intro t ht
    exact exact_dust_density_amplitude_identity
      (rho t) (pressure t) alpha (v t) (T t) M (f t)
      (B.density t ht)
      (B.pressure_definition t ht)
      (B.dust t ht)
  intro t ht
  have halpha := B.halpha
  have hbeta := B.hbeta
  have hM := B.hmass
  have hC := B.hC
  have hf := B.hf t ht
  have heq :
      rho =ᶠ[𝓝 t] (fun x => M*(f x)^2) := by
    filter_upwards [B.domain.mem_nhds ht] with x hx
    exact hid x hx
  have hder :
      HasDerivAt rho (M*(2*(f t)*v t)) t := by
    have h :=
      ((B.amplitude_derivative t ht).pow 2).const_mul M
    have h' :
        HasDerivAt (fun x => M*(f x)^2)
          (M*(2*(f t)*v t)) t := by
      convert h using 1
      <;> norm_num
      <;> ring
    exact h'.congr_of_eventuallyEq heq
  have hvel0 :=
    hder.unique (B.conservation t ht)
  rw [hid t ht] at hvel0
  have hvel :
      v t = -(3/2 : ℝ)*H t*f t := by
    apply mul_left_cancel₀
      (show M*f t ≠ 0 from
        ne_of_gt (mul_pos hM hf))
    linarith
  have hbalance :
      T t = M*(f t)^2-alpha*(v t)^2 := by
    linarith [
      B.pressure_definition t ht,
      B.dust t ht]
  rw [hvel] at hbalance
  have hmassdensity :
      (a t)^3*(M*(f t)^2) = C := by
    rw [← hid t ht]
    exact B.conserved_density t ht
  have hcharge := B.conserved_charge t ht
  rw [hbalance] at hcharge
  have hpoly :
      beta*C^2*
        (M-(9/4 : ℝ)*alpha*(H t)^2)
        = Q^2*M^2 := by
    calc
      _ = (beta*(a t)^6*(f t)^2*
            (M*(f t)^2 -
              alpha*(-(3/2 : ℝ)*H t*f t)^2))*M^2 := by
          rw [← hmassdensity]
          ring
      _ = Q^2*M^2 := by rw [hcharge]
  apply (eq_div_iff
    (show 9*alpha*beta*C^2 ≠ 0 by positivity)).2
  linarith

-- STAGE 3

theorem positive_density_raychaudhuri_contradiction
    (I : Set ℝ)
    (alpha beta M Q C : ℝ)
    (a H f v T rho pressure : ℝ → ℝ)
    (B : ExactDustBranch I alpha beta M Q C
      a H f v T rho pressure)
    (t G baryons radiation : ℝ)
    (ht : t ∈ I)
    (hexp : 0 < H t)
    (hG : 0 < G)
    (hb : 0 ≤ baryons)
    (hr : 0 ≤ radiation)
    (hRay :
      HasDerivAt H
        (-4*Real.pi*G*
          (baryons+(4/3 : ℝ)*radiation+rho t)) t) :
    False := by
  let K :=
    (4*(M*beta*C^2-Q^2*M^2)) /
      (9*alpha*beta*C^2)
  have hconst :
      (fun x => (H x)^2) =ᶠ[𝓝 t]
        (fun _ => K) := by
    filter_upwards [B.domain.mem_nhds ht] with x hx
    exact exact_dust_forces_constant_hubble_squared
      I alpha beta M Q C
      a H f v T rho pressure B x hx
  have hzero :
      HasDerivAt (fun x => (H x)^2) 0 t := by
    exact (hasDerivAt_const t K).congr_of_eventuallyEq hconst
  have hder := (hRay.pow 2).unique hzero
  have hrho :
      rho t = M*(f t)^2 :=
    exact_dust_density_amplitude_identity
      (rho t) (pressure t) alpha (v t) (T t) M (f t)
      (B.density t ht)
      (B.pressure_definition t ht)
      (B.dust t ht)
  have hM := B.hmass
  have hf := B.hf t ht
  have hpos : 0 < rho t := by
    rw [hrho]
    positivity
  have hs :
      0 < baryons+(4/3 : ℝ)*radiation+rho t := by
    positivity
  have hneg :
      -4*Real.pi*G*
        (baryons+(4/3 : ℝ)*radiation+rho t) < 0 := by
    have hp :
        0 < 4*Real.pi*G*
          (baryons+(4/3 : ℝ)*radiation+rho t) := by
      positivity
    linarith
  have hstrict :
      2*(H t)*
        (-4*Real.pi*G*
          (baryons+(4/3 : ℝ)*radiation+rho t)) < 0 :=
    mul_neg_of_pos_of_neg (by positivity) hneg
  norm_num at hder
  rcases hder with h | h | h
  · exact (ne_of_gt hexp) h
  · exact (ne_of_gt hG) h
  · exact (ne_of_gt hs) h

-- STAGE 4

def pohozaevFlux
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ) : ℝ :=
  4*f r*p r
  + 2*(p r)^2
  - 2*N*(f r)^2
  - 2*M*r^2*(f r)^2
  - L*r^2*(f r)^4

def pohozaevDensity
    (N L : ℝ)
    (f p : ℝ → ℝ)
    (r : ℝ) : ℝ :=
  4*(p r)^2/r
  + 4*N*(f r)^2/r
  + 2*L*r*(f r)^4

theorem radial_pohozaev_nonexistence
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (hN : 0 < N)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r/r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hboundary :
      ∀ x y : ℝ, 0 < x → x < y →
      ∀ ε : ℝ, 0 < ε →
      ∃ a b : ℝ,
        0 < a ∧ a ≤ x ∧ y ≤ b ∧
        pohozaevFlux N M L f p b -
        pohozaevFlux N M L f p a < ε) :
    ∀ r : ℝ, 0 < r → f r = 0 := by
  let F := pohozaevFlux N M L f p
  let J := pohozaevDensity N L f p
  have hd : ∀ r : ℝ, 0 < r →
      HasDerivAt F (J r) r := by
    intro r hr
    have h1 := hf r hr
    have h2 := hp r hr
    have h3 := hasDerivAt_id' r
    have d1 := (h1.const_mul 4).mul h2
    have d2 := (h2.pow 2).const_mul 2
    have d3 := (h1.pow 2).const_mul (2*N)
    have d4 :=
      ((h3.pow 2).const_mul (2*M)).mul (h1.pow 2)
    have d5 :=
      ((h3.pow 2).const_mul L).mul (h1.pow 4)
    have h :=
      (((d1.add d2).sub d3).sub d4).sub d5
    dsimp [F,J,pohozaevFlux,pohozaevDensity]
    convert h using 1
    <;> norm_num
    <;> field_simp
    <;> ring
  have hn : ∀ r : ℝ, 0 < r → 0 ≤ J r := by
    intro r hr
    dsimp [J,pohozaevDensity]
    positivity
  have hmono : MonotoneOn F (Set.Ioi 0) := by
    apply monotoneOn_of_deriv_nonneg (convex_Ioi 0)
    · intro x hx
      exact (hd x hx).continuousAt.continuousWithinAt
    · intro x hx
      have hx' : x ∈ Set.Ioi (0:ℝ) :=
        interior_subset hx
      exact (hd x hx').differentiableAt.differentiableWithinAt
    · intro x hx
      have hx' : x ∈ Set.Ioi (0:ℝ) :=
        interior_subset hx
      rw [(hd x hx').deriv]
      exact hn x hx'
  have hflat :
      ∀ x y : ℝ, 0 < x → x < y → F x = F y := by
    intro x y hx hxy
    have hy : 0 < y := lt_trans hx hxy
    apply le_antisymm
    · exact hmono hx hy hxy.le
    · by_contra h
      have hpos : 0 < F y-F x :=
        sub_pos.mpr (lt_of_not_ge h)
      obtain ⟨a,b,ha,hax,hyb,hgap⟩ :=
        hboundary x y hx hxy (F y-F x) hpos
      have hb : 0 < b := lt_of_lt_of_le hy hyb
      have hleft : F a ≤ F x :=
        hmono ha hx hax
      have hright : F y ≤ F b :=
        hmono hy hb hyb
      change F b-F a < F y-F x at hgap
      linarith
  intro r hr
  have heq :
      F =ᶠ[𝓝 r] (fun _ => F r) := by
    filter_upwards [Ioi_mem_nhds hr] with x hx
    have hx' : 0 < x := hx
    rcases lt_trichotomy x r with h | h | h
    · exact hflat x r hx' h
    · rw [h]
    · exact (hflat r x hr h).symm
  have hz : HasDerivAt F 0 r :=
    (hasDerivAt_const r (F r)).congr_of_eventuallyEq heq
  have hzero : J r = 0 :=
    (hd r hr).unique hz
  by_contra hne
  have hstrict : 0 < J r := by
    dsimp [J,pohozaevDensity]
    have hterm : 0 < 4*N*(f r)^2/r := by
      positivity
    have hfirst : 0 ≤ 4*(p r)^2/r := by
      positivity
    have hlast : 0 ≤ 2*L*r*(f r)^4 := by
      positivity
    linarith
  exact (ne_of_gt hstrict) hzero

-- STAGE 5

theorem conical_high_mode_nonnegative
    (alpha beta n k u v : ℝ)
    (ha : 0 < alpha)
    (hb : 0 < beta)
    (hmode : 4*beta*n^2 ≤ alpha*k^2) :
    0 ≤ alpha*k^2*u^2
      + 4*beta*n*k*u*v
      + beta*k^2*v^2 := by
  have hgap :
      0 ≤ alpha*k^2-4*beta*n^2 :=
    sub_nonneg.mpr hmode
  have hs :
      0 ≤ (alpha*k*u+2*beta*n*v)^2 :=
    sq_nonneg _
  have ht :
      0 ≤ beta*(alpha*k^2-4*beta*n^2)*v^2 := by
    positivity
  have hid :
      alpha*(alpha*k^2*u^2
        + 4*beta*n*k*u*v
        + beta*k^2*v^2) =
      (alpha*k*u+2*beta*n*v)^2
        + beta*(alpha*k^2-4*beta*n^2)*v^2 := by
    ring
  have hprod :
      0 ≤ alpha*(alpha*k^2*u^2
        + 4*beta*n*k*u*v
        + beta*k^2*v^2) := by
    rw [hid]
    exact add_nonneg hs ht
  exact nonneg_of_mul_nonneg_right hprod ha

end

end DFMMKC

namespace DFMMKC
open MeasureTheory Set Filter
open scoped ENNReal
noncomputable section

-- Positive weighted energy density in t = log r.
def radialLogEnergy (N M L : ℝ) (f p : ℝ → ℝ) (t : ℝ) : ℝ :=
  let r := Real.exp t
  4*(p r)^2 + (2+2*N)*(f r)^2 +
    2 * (|M|) * r^2 * (f r)^2 + L*r^2*(f r)^4

theorem finite_energy_implies_pohozaev_boundary
    (N M L : ℝ) (f p : ℝ → ℝ) (hN : 0 < N) (hL : 0 ≤ L)
    (hE : Integrable (radialLogEnergy N M L f p) volume) :
    ∀ x y : ℝ, 0 < x → x < y → ∀ ε : ℝ, 0 < ε →
    ∃ a b : ℝ, 0 < a ∧ a ≤ x ∧ y ≤ b ∧
      pohozaevFlux N M L f p b - pohozaevFlux N M L f p a < ε := by
  intro x y hx hxy ε he
  have hd : 0 < ε / 2 := half_pos he
  have small : ∀ S : Set ℝ, MeasurableSet S → volume S = ∞ →
      ∃ t ∈ S, radialLogEnergy N M L f p t < ε / 2 := by
    intro S hs hv
    by_contra! h
    have hc : IntegrableOn (fun _ : ℝ => ε / 2) S volume := by
      apply (hE.restrict (s := S)).mono' aestronglyMeasurable_const
      filter_upwards [ae_restrict_mem hs] with t ht
      rw [Real.norm_eq_abs, abs_of_pos hd]
      exact h t ht
    rw [IntegrableOn, integrable_const_iff, isFiniteMeasure_restrict] at hc
    simp [hv, hd.ne'] at hc
  have bound : ∀ t : ℝ,
      |pohozaevFlux N M L f p (Real.exp t)| ≤ radialLogEnergy N M L f p t := by
    intro t
    have h₁ := mul_nonneg (sub_nonneg.mpr (le_abs_self M))
      (show 0 ≤ (Real.exp t)^2*(f (Real.exp t))^2 by positivity)
    have h₂ := mul_nonneg (show 0 ≤ |M| + M by linarith only [neg_le_abs M])
      (show 0 ≤ (Real.exp t)^2*(f (Real.exp t))^2 by positivity)
    have h₃ : 0 ≤ N*(f (Real.exp t))^2 := by positivity
    have h₄ : 0 ≤ L*(Real.exp t)^2*(f (Real.exp t))^4 := by positivity
    dsimp only [pohozaevFlux, radialLogEnergy]
    apply abs_le.mpr
    constructor
    · linarith only [h₁, sq_nonneg (f (Real.exp t) + p (Real.exp t)), sq_nonneg (p (Real.exp t))]
    · linarith only [h₂, h₃, h₄, sq_nonneg (f (Real.exp t) - p (Real.exp t))]
  obtain ⟨u, hu, eu⟩ := small (Iic (Real.log x)) measurableSet_Iic Real.volume_Iic
  obtain ⟨v, hv, ev⟩ := small (Ici (Real.log y)) measurableSet_Ici Real.volume_Ici
  refine ⟨Real.exp u, Real.exp v, Real.exp_pos _, ?_, ?_, ?_⟩
  · exact (Real.exp_le_exp.mpr (show u ≤ Real.log x from hu)).trans_eq (Real.exp_log hx)
  · exact le_trans (Real.exp_log (hx.trans hxy)).symm.le (Real.exp_le_exp.mpr (show Real.log y ≤ v from hv))
  · linarith only [(abs_lt.mp ((bound u).trans_lt eu)).1,
      (abs_lt.mp ((bound v).trans_lt ev)).2]

end
end DFMMKC


namespace DFMMKC

open MeasureTheory

noncomputable section

theorem radial_finite_energy_nonexistence
    (N M L : ℝ)
    (f p : ℝ → ℝ)
    (hN : 0 < N)
    (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r / r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N * f r / r + M * r * f r +
          L * r * (f r)^3) r)
    (hE : Integrable
      (radialLogEnergy N M L f p) volume) :
    ∀ r : ℝ, 0 < r → f r = 0 := by
  exact radial_pohozaev_nonexistence
    N M L f p hN hL hf hp
    (finite_energy_implies_pohozaev_boundary
      N M L f p hN hL hE)

end

end DFMMKC


namespace DFMMKC

open MeasureTheory Set Filter

noncomputable section

def radialPositiveEnergy
    (N M L : ℝ) (f p : ℝ → ℝ) (r : ℝ) : ℝ :=
  (p r)^2 / (2*r^2) +
  N*(f r)^2 / (2*r^2) +
  (|M|)*(f r)^2 / 2 +
  L*(f r)^4 / 4

def radialPositiveLogEnergy
    (N M L : ℝ) (f p : ℝ → ℝ) (t : ℝ) : ℝ :=
  let r := Real.exp t
  r^2 * radialPositiveEnergy N M L f p r

def radialEnergyConstant (N : ℝ) : ℝ :=
  8 + 4/N



theorem radial_positive_energy_domination
    (N M L : ℝ) (f p : ℝ → ℝ)
    (hN : 0 < N) (hL : 0 ≤ L) (t : ℝ) :
    0 ≤ radialLogEnergy N M L f p t ∧
    radialLogEnergy N M L f p t ≤
      radialEnergyConstant N *
        radialPositiveLogEnergy N M L f p t := by
  let r := Real.exp t
  have hr : 0 < r := Real.exp_pos t
  have hN0 : N ≠ 0 := ne_of_gt hN
  have hr0 : r ≠ 0 := ne_of_gt hr
  have he :
      radialPositiveLogEnergy N M L f p t =
        (p r)^2 / 2 + N*(f r)^2 / 2 +
        (|M|)*r^2*(f r)^2 / 2 +
        L*r^2*(f r)^4 / 4 := by
    change r^2 * radialPositiveEnergy N M L f p r = _
    unfold radialPositiveEnergy
    field_simp
    <;> ring
  have hw :
      radialLogEnergy N M L f p t =
        4*(p r)^2 + (2+2*N)*(f r)^2 +
        2 * (|M|) * r^2 * (f r)^2 +
        L*r^2*(f r)^4 := by
    rfl
  constructor
  · rw [hw]
    positivity
  · rw [hw, he]
    unfold radialEnergyConstant
    have hid :
        (8 + 4/N) *
          ((p r)^2 / 2 + N*(f r)^2 / 2 +
            (|M|)*r^2*(f r)^2 / 2 +
            L*r^2*(f r)^4 / 4) -
          (4*(p r)^2 + (2+2*N)*(f r)^2 +
            2 * (|M|) * r^2 * (f r)^2 +
            L*r^2*(f r)^4) =
          2*((p r)^2/N) +
          2*N*(f r)^2 +
          2*(|M|)*r^2*(f r)^2 +
          2*(((|M|)*r^2*(f r)^2)/N) +
          L*r^2*(f r)^4 +
          (L*r^2*(f r)^4)/N := by
      field_simp
      <;> ring
    apply sub_nonneg.mp
    rw [hid]
    positivity



theorem radial_positive_energy_integrability
    (N M L : ℝ) (f p : ℝ → ℝ)
    (hN : 0 < N) (hL : 0 ≤ L)
    (hW : AEStronglyMeasurable
      (radialLogEnergy N M L f p) volume)
    (hE : Integrable
      (radialPositiveLogEnergy N M L f p) volume) :
    Integrable (radialLogEnergy N M L f p) volume := by
  have hc :
      Integrable
        (fun t : ℝ =>
          radialEnergyConstant N *
            radialPositiveLogEnergy N M L f p t)
        volume := hE.const_mul _
  apply hc.mono' hW
  filter_upwards [] with t
  rw [Real.norm_eq_abs,
      abs_of_nonneg
        (radial_positive_energy_domination
          N M L f p hN hL t).1]
  exact
    (radial_positive_energy_domination
      N M L f p hN hL t).2


end
end DFMMKC


namespace DFMMKC

open MeasureTheory Set Filter

noncomputable section

theorem radial_logarithmic_change_of_variables
    (g : ℝ → ℝ)
    (hg : IntegrableOn g (Ioi (0 : ℝ)) volume) :
    Integrable
      (fun t : ℝ => Real.exp t * g (Real.exp t))
      volume := by
  have himage :
      Real.exp '' (Set.univ : Set ℝ) =
        Set.Ioi (0 : ℝ) := by
    rw [Set.image_univ, Real.range_exp]
  have hder :
      ∀ x ∈ (Set.univ : Set ℝ),
        HasDerivWithinAt Real.exp (Real.exp x)
          Set.univ x := by
    intro x hx
    exact (Real.hasDerivAt_exp x).hasDerivWithinAt
  have hinj :
      Set.InjOn Real.exp (Set.univ : Set ℝ) :=
    Real.exp_injective.injOn
  have hsource :
      IntegrableOn g
        (Real.exp '' (Set.univ : Set ℝ)) volume := by
    rw [himage]
    exact hg
  have h :=
    (integrableOn_image_iff_integrableOn_abs_deriv_smul
      MeasurableSet.univ hder hinj g).mp hsource
  simpa only [
    integrableOn_univ,
    abs_of_pos (Real.exp_pos _),
    smul_eq_mul
  ] using h

end
end DFMMKC


namespace DFMMKC

open MeasureTheory Set Filter

noncomputable section

theorem radial_physical_finite_energy_nonexistence
    (N M L : ℝ) (f p : ℝ → ℝ)
    (hN : 0 < N) (hL : 0 ≤ L)
    (hf : ∀ r : ℝ, 0 < r →
      HasDerivAt f (p r / r) r)
    (hp : ∀ r : ℝ, 0 < r →
      HasDerivAt p
        (N*f r/r + M*r*f r + L*r*(f r)^3) r)
    (hW : AEStronglyMeasurable
      (radialLogEnergy N M L f p) volume)
    (hE : IntegrableOn
      (fun r : ℝ =>
        r * radialPositiveEnergy N M L f p r)
      (Ioi (0 : ℝ)) volume) :
    ∀ r : ℝ, 0 < r → f r = 0 := by
  have hlog :=
    radial_logarithmic_change_of_variables
      (fun r : ℝ =>
        r * radialPositiveEnergy N M L f p r) hE
  have he :
      Integrable
        (radialPositiveLogEnergy N M L f p)
        volume := by
    have heq :
        radialPositiveLogEnergy N M L f p =
          (fun t : ℝ =>
            Real.exp t *
              (Real.exp t *
                radialPositiveEnergy N M L f p
                  (Real.exp t))) := by
      funext t
      unfold radialPositiveLogEnergy
      dsimp
      ring
    rw [heq]
    exact hlog
  exact radial_finite_energy_nonexistence
    N M L f p hN hL hf hp
    (radial_positive_energy_integrability
      N M L f p hN hL hW he)

end
end DFMMKC


#print axioms DFMMKC.exact_dust_density_amplitude_identity
#print axioms DFMMKC.exact_dust_forces_constant_hubble_squared
#print axioms DFMMKC.positive_density_raychaudhuri_contradiction
#print axioms DFMMKC.radial_pohozaev_nonexistence
#print axioms DFMMKC.conical_high_mode_nonnegative
#print axioms DFMMKC.finite_energy_implies_pohozaev_boundary
#print axioms DFMMKC.radial_finite_energy_nonexistence
#print axioms DFMMKC.radial_positive_energy_domination
#print axioms DFMMKC.radial_positive_energy_integrability
#print axioms DFMMKC.radial_logarithmic_change_of_variables
#print axioms DFMMKC.radial_physical_finite_energy_nonexistence
