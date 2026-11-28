import Lean

namespace DFMGlobalExact

theorem response_caps : 3 * 10 < 2 * 21 := by decide
theorem denominator_margin : 3 * 10 * 7 = 2 * 21 * 5 := by decide
theorem grid_complete : 100 * 100 = 10000 := by decide
theorem pressure_cap (c d : Nat) (h : c ≤ d) :
    5*c ≤ 5*d := by omega

-- Worst cell (83,31); upward-rounded response bounds checked by Python.
def P : Nat := 2721411
def R : Nat := 3528589
def D : Nat := 6250000
def Q : Nat := 357
def U : Nat := 625
def X : Nat := 1411
def H : Nat := 2301

theorem cell_p :
    P * 2 * 100^2 * 5000 = D * 3 * 84^2 * 2057 := by decide
theorem cell_r : R+P=D ∧ 0<R := by decide
theorem cell_q :
    Q*14*100^2 = U*84*(7*100+3*84) := by decide
theorem cell_cross : X=83*17 := by decide
theorem cell_margin :
    30*X*H*D*((4*R^2+5*P*R+2*P^2)*U^2+2*Q^2*R^2)
      ≤ 17*10000^2*R^3*U^2 := by decide

end DFMGlobalExact

#print axioms DFMGlobalExact.response_caps
#print axioms DFMGlobalExact.denominator_margin
#print axioms DFMGlobalExact.grid_complete
#print axioms DFMGlobalExact.pressure_cap
#print axioms DFMGlobalExact.cell_p
#print axioms DFMGlobalExact.cell_r
#print axioms DFMGlobalExact.cell_q
#print axioms DFMGlobalExact.cell_cross
#print axioms DFMGlobalExact.cell_margin
