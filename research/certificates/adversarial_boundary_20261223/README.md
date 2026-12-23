# Local stationarity is not a global fit certificate

Status: exact mathematical counterexample; bounded rational replay pending CI. No DES likelihood or solver rerun, no new observational inference.

The pinned main `research/certificates/des_y6_3x2pt_frozen_20261213/README.md` explicitly describes fixed-nuisance official-pipeline evaluations, not a profile fit or posterior. The open nuisance-profile PR #377 (observed head e338c4a760ed180fac41fc32b200f92320e589bd at preparation) also scopes its projected-gradient gate to bounded local optimization. No production likelihood, dataset, archived checkpoint, or existing PR is changed.

For a scalar minimized objective take f(x)=(x^2-1)^2+(x^3-3x)/2. f'(x)=(x^2-1)(4x+3/2); f''(x)=12x^2+3x-4. Both x=-1 and x=1 are strictly interior strict local minima (zero derivative and positive Hessian), but f(-1)=1 and f(1)=-1. Even exact first-order and positive second-order certificates at a point do not establish global minimization of a nonconvex objective. A fortiori, finite grid residual or nonzero tolerance is not a global fit certificate. This example is not a claim that the DES objective has these exact stationary points or that DFM is false.

A valid observational comparison must bind the same likelihood, data, masks, priors, model parameter semantics and objective sign for both candidates; report whether the value is fixed-point, conditional nuisance-profile or full fit; distinguish local from global optimality; and quantify optimization uncertainty against the objective difference. An objective advantage alone does not establish predictive adequacy or model evidence.

Next: evaluate the actual official-likelihood projected stationarity and optimization error for both models on the exact pinned profile revision, without substituting fixed-grid stationarity for official-likelihood stationarity. A missing run, guard or timeout is INCOMPLETE.

Audited main revision: `cef414bd1b3de28f3947be45c0ec73308818265b`.
