import Lake
open Lake DSL

package dfm_signed_energy

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @
  "05c4d64fa23b17a64c9ad4c53778102319544ac6"

lean_lib FinalAudit
lean_lib SignedFlux
lean_lib NegativeFlux
lean_lib PositiveFlux
lean_lib QuarticExclusion
lean_lib ZeroQuarticExclusion
lean_lib FluxConvergence
lean_lib IntegralCorrection
lean_lib IntegralPrimitive
lean_lib QuarticIntegrability
lean_lib AmplitudeSublinear
lean_lib WeightedAmplitudeDecay
lean_lib CorrectedEnergy
lean_lib EnergyCoercivity
lean_lib EnergyDifferentialBound
lean_lib EnergyIntegratingFactor
lean_lib EnergyContradictionAlgebra
lean_lib EnergyTailContradiction
lean_lib BackwardPropagation

@[default_target]
lean_lib SignedEnergyFinal
