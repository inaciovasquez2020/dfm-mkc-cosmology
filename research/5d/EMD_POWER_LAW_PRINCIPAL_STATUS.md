# Electric power-law EMD constraints and principal modes

**Scope.** Classical 5D Einstein–Maxwell–dilaton theory on the specified electric power-law background. This note gives the background, nonzero-momentum auxiliary rank and principal kinetic and gradient operators, and the homogeneous diagonal scalar modes.

Use spatial circle period $2\pi$, signature $(-++++)$, and $8\pi G_5=1$. The Lagrangian is $R/2-(\partial\phi)^2/2-V-fF^2/4$. With $a=t^{3/2}$, $b=b_0t^{3/4}$, $t,b_0>0$, take $c=3/(2\sqrt2)$, $\bar\phi=c\log t$, $f=e^{-7\phi/c}$, and $V=(255/32)e^{-2\phi/c}$. The orthonormal electric field is $E=(\sqrt{51}/4)t^{5/2}$; the conserved flux $a^3 fE=\sqrt{51}/4$ and $(\rho,p_x,p_y)=(81/8,-93/16,-9)t^{-2}$ give the background equations. The homogeneous scalar equation multiplied by $ct^2$ has residual $(153-510+357)/32=0$. This background differs from the finite-window inverse construction.

At a nonzero physical Fourier covector $p=(k/a,0,0,n/b)$ let $P=|p|$, $l=p/P$, and $H=\operatorname{diag}(H_a,H_a,H_a,H_b)$. Impose $hl=0,\operatorname{tr}h=0$ on the spatial metric and $l\cdot\mathcal A=0$ on the spatial Maxwell perturbation. After projecting orthogonal to $l$, the trace time-gauge coefficient is $2C$, where $C=\operatorname{tr}H-l^\top H l>0$. Spatial gauge removes the longitudinal row and column with nonzero coefficients $P,2P$; Maxwell gauge removes the last longitudinal potential with coefficient $P$. The gauge is nonsingular on either single-axis limit with $P>0$. Pair the real field cosine amplitudes with sine shift and temporal Maxwell amplitudes; the companion quadrature follows by a phase translation.

Use $(\alpha,S_L,S_\perp,U)$ for perturbations of the lapse, longitudinal shift, three transverse shifts and temporal Maxwell potential. With the common positive volume factor removed, the ADM auxiliary Hessian is
$$
 \begin{pmatrix}
 -2V &-PC &P H_{l\perp} &fP E_l\\
 -PC&0&0&0\\
 P H_{l\perp}^\top&0&(P^2/2)I_3&0\\
 fP E_l&0&0&fP^2
 \end{pmatrix}.
$$
Here $E_l=l\cdot\bar E$. With shift contribution $X=-P(lS^\top+Sl^\top)$, the coefficient $(\operatorname{tr}X^2-(\operatorname{tr}X)^2)/8$ contains $(P^2/4)|S_\perp|^2$ only. The background Hamiltonian equation makes the coefficient of $1/N$ at zero perturbation $-V$. These facts give the lapse and shift entries. The temporal electric variation is $-P l U$, which gives the two Maxwell entries. The determinant is $-fC^2P^{10}/8$. The longitudinal shift enforces the momentum constraint and fixes the lapse. The complementary shift and temporal Maxwell equations, followed by the lapse equation, determine the other auxiliaries algebraically.

All auxiliary couplings to the independent physical velocities are in the lapse row. For the metric, velocity terms paired with a shift contain $l^\top\dot h$ or $\operatorname{tr}\dot h$, whose velocity coefficients vanish in this gauge. Time derivatives of the moving transverse basis enter without the velocities of the independent amplitudes. The Maxwell time derivative is transverse in the same sense. The inverse lapse diagonal is zero, so integrating out the auxiliaries leaves the velocity Hessian unchanged. In a trace-orthonormal graviton basis it is $a^3b\,(\frac14 I_5\oplus1\oplus fI_3)$. In the rotational scalar sector the graviton amplitude uses $h=g(ee^\top-P_{\rm unused}/2)$, giving $K=a^3b\,\operatorname{diag}(3/8,1,f)$ in the order $g,\delta\phi,v$. The curvature, scalar and magnetic gradient terms give $P^2K$ at principal order. The auxiliary corrections have lower differential order because the linear spatial curvature vanishes in transverse traceless gauge, the lapse source has no powers of $P$, and the remaining sources carry one factor of $P$. All nine nonzero-mode polarizations have positive kinetic form and luminal principal characteristics on this chart.

For $P=0$, the homogeneous diagonal $SO(3)$-invariant system at fixed flux and in proper time has variables $(u,v,w)=(\delta\log a,\delta\log b,\delta\phi/c)$. Its electric and potential variations are $\delta(fE^2)/(fE^2)=-6u+7w$ and $\delta V/V=-2w$. With $t^\lambda$ amplitudes the two spatial trace-reversed equations and the scalar equation give
$$
 \begin{pmatrix}
 \lambda^2+35\lambda/4+51/8&3\lambda/2&51/16\\
 9\lambda/4-51/4&\lambda^2+5\lambda&51/2\\
 3\lambda-119/2&\lambda&\lambda^2+17\lambda/4+391/4
 \end{pmatrix}.
$$
The Hamiltonian row is $(45\lambda/4+153/16,9\lambda/2,-9\lambda/8+153/32)$. Its maximal minors with the three evolution rows have common roots $0,-1,-17/4,(-17\pm i\sqrt{5831})/8$; the $-17/2$ root of the evolution block is excluded. The roots $0$ and $-1$ correspond to the circle scale and time-origin shift; the other modes decay as $t\to\infty$. The homogeneous modes in other symmetry sectors, the lower-order vector/scalar mixed operators and their independent componentwise field-equation matching remain open.

Replay with Python 3 and SymPy 1.14.0:

    python3 -B research/5d/emd_power_law_principal_audit.py

The script exactly checks the coordinate background tensor residuals, the auxiliary and velocity Hessian algebra, and the diagonal homogeneous polynomial. It does not establish all-sector stability, physical detection, or novelty.
