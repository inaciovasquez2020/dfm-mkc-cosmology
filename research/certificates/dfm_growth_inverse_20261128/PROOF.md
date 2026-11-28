# Quantitative coupled growth identification

Status: PROVED_ANALYTICALLY_SCOPED.
Numerical verification: MAC_COMPUTATION_PASS.
Lean: NOT_RUN.
Independent novelty: NOT_ESTABLISHED.
Empirical validation: OPEN.

## 1. Hypotheses

Let s,b>0, r,L>=0, s+b+r+L=1, g=3/2.
Let a(0)=1 and

    a'=a sqrt(L+(s+b)/a^3+r/a^4).

For 0<=alpha<=gs consider

    x''+2H x'+alpha*x/a^4=g(s*x+b*y)/a^3,
    y''+2H y'=g(s*x+b*y)/a^3,

with x(0)=y(0)=1 and x'(0)=y'(0)=v>=0.

Define

    c=s/(s+b),
    D_alpha=c*x+(1-c)*y,
    I(t)=integral_0^t a(u)^(-2) du,
    R_alpha=D_alpha/D_0.

All comparisons hold at fixed background and
common normalized initial conditions.

## 2. Cooperative comparison

Set p=a^2*x', w=a^2*y'. The first-order system is

    x'=p/a^2,
    y'=w/a^2,
    p'=(gs/a-alpha/a^2)*x+(gb/a)*y,
    w'=(gs/a)*x+(gb/a)*y.

Since a>=1 and alpha<=gs, the coefficient
matrix is entrywise nonnegative. The positive
cone is preserved. All four components are
nonnegative and x,y>=1.

Also (w-p)'=alpha*x/a^2>=0, so x<=y.

For alpha1<alpha2 subtract the systems,
using the alpha1 coefficient matrix.
The difference has zero initial data and
nonnegative forcing in the p component:

    (alpha2-alpha1)*x_alpha2/a^2.

Thus all difference components are nonnegative.
Integration gives

    x_alpha1-x_alpha2
      >= (alpha2-alpha1)*I(t)^2/2,

and consequently

    D_alpha1-D_alpha2
      >= c*(alpha2-alpha1)*I(t)^2/2.

In particular,

    1<=x_alpha<=D_alpha<=D_0,

and D_0 and D_alpha are nondecreasing.

## 3. Two-epoch attenuation

The total growth equation is

    D_alpha''+2H D_alpha'
      -g(s+b)D_alpha/a^3
      =-c*alpha*x_alpha/a^4.

Define W=D_0 D_alpha'-D_alpha D_0'.
Direct differentiation yields

    (a^2 W)'=-c*alpha*D_0*x_alpha/a^2.

W(0)=0. For alpha>0 and t>0, W<0.
Therefore R_alpha is strictly decreasing.

Furthermore,

    -(log R_alpha)'
      = c*alpha/(a^2*D_0*D_alpha)
        * integral_0^t D_0(u)*x_alpha(u)/a(u)^2 du.

For 0<=ta<tb define

    J=I(tb)^2-I(ta)^2,
    A=log(R_alpha(ta)/R_alpha(tb)).

For u<=t<=tb,

    1<=D_0(u)*x_alpha(u)
      <=D_0(t)*D_alpha(t),

and D_0(t)*D_alpha(t)<=D_0(tb)^2.

Integration therefore proves

    c*alpha*J/(2*D_0(tb)^2)
      <= A <= c*alpha*J/2.

The same Wronskian identity applied to R_alpha'
and R_alpha(ta)<=1 gives

    R_alpha(tb)/R_alpha(ta)
      <=1-c*alpha*J/(2*D_0(tb)^2).

These are analytical statements. The separate
expanded attenuation computation is not included
as an independently Mac-verified receipt.

## 4. Quantitative inverse stability

Let E=D_alpha1-D_alpha2, alpha1<alpha2.

The Wronskian identity is

    (a^2*(D_0 E'-E D_0'))'
      =c*D_0*(alpha2*x_alpha2-alpha1*x_alpha1)/a^2.

Cooperative comparison implies

    alpha2*x_alpha2-alpha1*x_alpha1
      <=(alpha2-alpha1)*x_alpha2
      <=(alpha2-alpha1)*D_0.

Integrate from zero and use monotonicity of D_0:

    (E/D_0)'
      <=c*(alpha2-alpha1)*I/a^2.

Integration and Section 2 prove

    c*I(t)^2/(2*D_0(t))
      <= (R_alpha1-R_alpha2)/(alpha2-alpha1)
      <= c*I(t)^2/2.

For each fixed t>0 the map alpha -> R_alpha(t)
is continuous by standard parameter dependence
of linear ODE solutions, strictly decreasing
and injective. Its inverse on its image satisfies

    |alpha_hat-alpha|
      <=2*D_0(t)*epsilon/(c*I(t)^2)

whenever the growth-value error is <=epsilon.

For known nonzero normalized wavenumber k,
alpha=k^4/(4*m^2). A positive alpha determines
a unique finite positive m. The endpoint alpha=0
does not correspond to a finite mass.

## 5. Observable interpretation

In the restricted linear deterministic model,

    P(k,t)=P(k,0)*D_alpha(t)^2.

The ratio between two scales and epochs
cancels initial scale-dependent amplitudes.

This does not remove galaxy bias, survey windows,
neutrino effects, primordial matching, or
other observational nuisance parameters.

## 6. Claim boundary

These results concern the averaged coupled
growth system with a radiation background.
Radiation perturbations, full photon-baryon
dynamics and realistic primordial matching
are not solved by this certificate.

The zero-pressure reference is not the complete
observational Lambda-CDM model.

No physical mass measurement, empirical
likelihood advantage, fifth-dimensional
detection or cosmological truth is claimed.

Finite floating-point tests are not formal proofs.
No Lean verification is claimed.
