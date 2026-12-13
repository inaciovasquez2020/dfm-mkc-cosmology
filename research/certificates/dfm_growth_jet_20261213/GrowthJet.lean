import Mathlib.Tactic

namespace DFM.GrowthJet

noncomputable def jet2 (v M A z : ℝ) : ℝ := M - 2*v - A*z

noncomputable def jet3 (v M A h z : ℝ) : ℝ :=
  -2*(M-2*v) - 2*h*v + M*(v-3) + A*(6-v)*z

noncomputable def jet4 (v M A h theta z : ℝ) : ℝ :=
  4*(M-2*v) + M*(M-2*v-6*v+15) + A*(-28+12*v-2*M)*z +
    (20*v-7*M+8*A*z)*h + A*z^2*theta

-- Algebraic substitution of the derivative identities, not an ODE proof.
theorem fourth_normal_form (v M A h theta z : ℝ) :
    -2*jet3 v M A h z - 4*h*jet2 v M A z - 2*(-M-4*h)*v +
      M*(jet2 v M A z-6*v+9-3*h) -
      A*z*(M-2*v-theta*z-8*v+16-4*h) = jet4 v M A h theta z := by
  unfold jet2 jet3 jet4
  ring

theorem second_recovery (v M N A B z1 z2 : ℝ) (hz : z1 < z2)
    (e1 : jet2 v M A z1 = jet2 v N B z1)
    (e2 : jet2 v M A z2 = jet2 v N B z2) : A = B ∧ M = N := by
  unfold jet2 at e1 e2
  have hp : (A-B)*(z2-z1) = 0 := by
    linear_combination e1 - e2
  have ha : A = B := sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_right
    (sub_ne_zero.mpr (ne_of_gt hz)))
  subst B
  exact ⟨rfl, by linarith⟩

theorem fourth_minor (v M A z1 z2 : ℝ) :
    (20*v-7*M+8*A*z1)*(A*z2^2) -
      (20*v-7*M+8*A*z2)*(A*z1^2) =
    A*(z2-z1)*((20*v-7*M)*(z1+z2)+8*A*z1*z2) := by ring

theorem cooperative_nonsingular (M A z1 z2 : ℝ)
    (hM : 0 < M) (hz1 : 0 < z1) (hz : z1 < z2)
    (hcap : A*z2 ≤ M) :
    8*A*z1*z2 < 7*M*(z1+z2) := by
  have h1 : 8*A*z1*z2 ≤ 8*M*z1 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr hcap) (le_of_lt hz1)]
  have h2 : 8*M*z1 < 7*M*(z1+z2) := by
    nlinarith [mul_pos hM (sub_pos.mpr hz), mul_pos hM hz1]
  exact lt_of_le_of_lt h1 h2

theorem cooperative_pressure_cap (M c theta z : ℝ)
    (hM : 0 < M) (hc : 0 < c) (hc1 : c < 1)
    (hp : theta*z ≤ M*c) : (c*theta)*z ≤ M := by
  have h1 : (c*theta)*z ≤ c*(M*c) := by
    nlinarith [mul_nonneg (le_of_lt hc) (sub_nonneg.mpr hp)]
  have h2 : c*(M*c) ≤ M := by
    have ha : 0 ≤ 1-c^2 := by nlinarith [mul_nonneg (sub_nonneg.mpr (le_of_lt hc1)) (show 0 ≤ 1+c by linarith)]
    nlinarith [mul_nonneg (le_of_lt hM) ha]
  exact h1.trans h2

theorem reduced_recovery (v M A h H theta Theta z1 z2 : ℝ)
    (hA : 0 < A) (hz1 : 0 < z1) (hz : z1 < z2)
    (hn : v ≠ 0 ∨ 8*A*z1*z2 ≠ 7*M*(z1+z2))
    (e3 : jet3 v M A h z1 = jet3 v M A H z1)
    (e41 : jet4 v M A h theta z1 = jet4 v M A H Theta z1)
    (e42 : jet4 v M A h theta z2 = jet4 v M A H Theta z2) :
    h = H ∧ theta = Theta := by
  unfold jet3 at e3
  unfold jet4 at e41 e42
  have hh : h = H := by
    by_cases hv : v = 0
    · subst v
      have hd : 8*A*z1*z2 - 7*M*(z1+z2) ≠ 0 :=
        sub_ne_zero.mpr (hn.resolve_left (by simp))
      have hp : (z2-z1)*(8*A*z1*z2-7*M*(z1+z2))*(h-H) = 0 := by
        linear_combination z2^2 * e41 - z1^2 * e42
      exact sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_left
        (mul_ne_zero (sub_ne_zero.mpr (ne_of_gt hz)) hd))
    · have hp : (-2*v)*(h-H) = 0 := by linear_combination e3
      exact sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_left (by
        intro he
        apply hv
        linarith))
  subst H
  have hp : (A*z1^2)*(theta-Theta) = 0 := by linear_combination e41
  have ht : theta = Theta := sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_left
    (mul_ne_zero (ne_of_gt hA) (pow_ne_zero _ (ne_of_gt hz1))))
  exact ⟨rfl, ht⟩

-- Joint parameter identification at two scales from explicit jet data.
theorem two_scale_recovery (v M N A B h H theta Theta z1 z2 : ℝ)
    (hA : 0 < A) (hz1 : 0 < z1) (hz : z1 < z2)
    (hn : v ≠ 0 ∨ 8*A*z1*z2 ≠ 7*M*(z1+z2))
    (e21 : jet2 v M A z1 = jet2 v N B z1)
    (e22 : jet2 v M A z2 = jet2 v N B z2)
    (e3 : jet3 v M A h z1 = jet3 v N B H z1)
    (e41 : jet4 v M A h theta z1 = jet4 v N B H Theta z1)
    (e42 : jet4 v M A h theta z2 = jet4 v N B H Theta z2) :
    A = B ∧ M = N ∧ h = H ∧ theta = Theta := by
  obtain ⟨ha, hm⟩ := second_recovery v M N A B z1 z2 hz e21 e22
  subst B
  subst N
  obtain ⟨hh, ht⟩ := reduced_recovery v M A h H theta Theta z1 z2 hA hz1 hz hn e3 e41 e42
  exact ⟨rfl, rfl, hh, ht⟩

theorem cooperative_two_scale_recovery (v M N A B h H theta Theta z1 z2 : ℝ)
    (hA : 0 < A) (hM : 0 < M) (hz1 : 0 < z1) (hz : z1 < z2)
    (hcap : A*z2 ≤ M)
    (e21 : jet2 v M A z1 = jet2 v N B z1)
    (e22 : jet2 v M A z2 = jet2 v N B z2)
    (e3 : jet3 v M A h z1 = jet3 v N B H z1)
    (e41 : jet4 v M A h theta z1 = jet4 v N B H Theta z1)
    (e42 : jet4 v M A h theta z2 = jet4 v N B H Theta z2) :
    A = B ∧ M = N ∧ h = H ∧ theta = Theta := by
  exact two_scale_recovery v M N A B h H theta Theta z1 z2 hA hz1 hz
    (Or.inr (ne_of_lt (cooperative_nonsingular M A z1 z2 hM hz1 hz hcap)))
    e21 e22 e3 e41 e42

-- Convert the reduced parameters to scalar/baryon/background fractions.
theorem physical_fraction_recovery (O P c d r q theta : ℝ)
    (htheta : 0 < theta)
    (hm : 3*O/2 = 3*P/2)
    (ha : c*theta = d*theta)
    (hh : -(3*O+4*r)/2 = -(3*P+4*q)/2) :
    O = P ∧ c = d ∧ r = q ∧ c*O = d*P ∧
      (1-c)*O = (1-d)*P ∧ 1-O-r = 1-P-q := by
  have ho : O = P := by linarith
  subst P
  have hp : (c-d)*theta = 0 := by linear_combination ha
  have hc : c = d := sub_eq_zero.mp ((mul_eq_zero.mp hp).resolve_right (ne_of_gt htheta))
  subst d
  have hr : r = q := by linarith
  subst q
  exact ⟨rfl, rfl, rfl, rfl, rfl, rfl⟩

-- A concrete exceptional-locus collision with positive distinct pressures.
theorem exceptional_collision :
    (0 : ℝ) < 63/64 ∧ (0 : ℝ) < 2 ∧ (2 : ℝ) ≠ 7/3 ∧
    jet2 0 (3/4) (63/64) 1 = jet2 0 (3/4) (63/64) 1 ∧
    jet2 0 (3/4) (63/64) 2 = jet2 0 (3/4) (63/64) 2 ∧
    jet3 0 (3/4) (63/64) (-1) 1 = jet3 0 (3/4) (63/64) (-9/8) 1 ∧
    jet3 0 (3/4) (63/64) (-1) 2 = jet3 0 (3/4) (63/64) (-9/8) 2 ∧
    jet4 0 (3/4) (63/64) (-1) 2 1 = jet4 0 (3/4) (63/64) (-9/8) (7/3) 1 ∧
    jet4 0 (3/4) (63/64) (-1) 2 2 = jet4 0 (3/4) (63/64) (-9/8) (7/3) 2 := by
  norm_num [jet2, jet3, jet4]

end DFM.GrowthJet

#print axioms DFM.GrowthJet.fourth_normal_form
#print axioms DFM.GrowthJet.second_recovery
#print axioms DFM.GrowthJet.fourth_minor
#print axioms DFM.GrowthJet.cooperative_nonsingular
#print axioms DFM.GrowthJet.cooperative_pressure_cap
#print axioms DFM.GrowthJet.reduced_recovery
#print axioms DFM.GrowthJet.two_scale_recovery
#print axioms DFM.GrowthJet.cooperative_two_scale_recovery
#print axioms DFM.GrowthJet.physical_fraction_recovery
#print axioms DFM.GrowthJet.exceptional_collision
