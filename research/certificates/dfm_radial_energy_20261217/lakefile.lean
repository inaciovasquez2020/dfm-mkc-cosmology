import Lake
open Lake DSL

package dfm_radial

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @
  "05c4d64fa23b17a64c9ad4c53778102319544ac6"

@[default_target]
lean_lib FinalAudit
