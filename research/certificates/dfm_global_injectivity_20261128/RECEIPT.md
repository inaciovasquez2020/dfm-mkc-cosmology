# Independent rational replay

Container Python standard-library execution of the original certificate:
RESPONSE_INTERVALS := 100
EXACT_COVER_CELLS := 10000
MINIMUM_CERTIFIED_MARGIN_AT_LEAST := 3/20
MINIMUM_CELL_LOWER_BOUND_APPROX := 0.16355902787251617
MINIMUM_CELL_INDICES_C_Z := (83, 31)
MAX_FREE_RESPONSE_BOUND_APPROX := 0.2574658801791661
COMPUTATION := PASS_EXACT_RATIONAL
Original script SHA256: fa70524bb979f45c9b86542fb4aacf8398d7c6d1ee51770b7448ac8aa2ea7bd5

For the critical cell, independent exact upward rounding of G,H to 2057/5000 and 2301/10000 gives margin 89739320977893051427311161/549178138641802505862500000 >3/20. DFMGlobalExact.lean checks the cleared-denominator arithmetic and selected constants, not all 10,000 cells or the ODE proof. Mac replay must confirm the rounded response bounds from verify.py. Lean source NOT_RUN pending actual Mac output. No mathlib needed; certificate uses Lean 4.29.0 and leaves root stable toolchain unchanged.
