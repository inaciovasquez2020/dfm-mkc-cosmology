# Global cross-ratio injectivity: restricted cooperative model

Status: PROVED_SCOPED (analytical reduction with exact rational covering certificate); physical and observational validation OPEN. Extends ../dfm_growth_inverse_20261128/PROOF.md at 4b74ce9f09638bb333fb7c7f2a6d701eb02475d1.

## Theorem
Write Omega=s+b, c=s/Omega, g0=3/2. Assume s,b>0, r,L>=0, s+b+r+L=1. Let a(0)=1 and a'=a sqrt(L+Omega/a^3+r/a^4), H=a'/a. The coupled scalar/baryon equations are x''+2H x'+alpha x/a^4=g0(sx+by)/a^3 and y''+2H y'=g0(sx+by)/a^3, with common x(0)=y(0)=1, x'(0)=y'(0)=v>=0 independent of alpha. Assume 0<=alpha<=g0 s. Write D_alpha=c x+(1-c)y, with D_0 the zero-pressure reference. For fixed finite 0<=ta<tb, define G(alpha)=log D_alpha(ta)-log D_alpha(tb). For 0<k1<k2 set S(theta)=G(theta k2^4)-G(theta k1^4), theta=1/(4m^2) normalized. Then throughout 0<=theta<=g0 s/k2^4,
    S'(theta)>=(3/20)(k2^4-k1^4)G'(0)>0.
Endpoint derivatives are one-sided. The inverse is stable on this entire interval.

## 1. Integrated time and response operators
Set tau=I(t)=integral_0^t a^(-2)du; dots below denote tau derivatives. The equations become ddot x=V D_alpha-alpha x, ddot y=V D_alpha, V=g0 Omega a. The position/momentum first-order matrix is entrywise nonnegative since Vc-alpha>=0. Its positive propagator gives x,y>=1, x<=D_alpha<=D_0, and nonpositive first and nonnegative second alpha derivatives of x and D_alpha: the differentiated systems have respectively nonpositive and nonnegative forcing and zero initial data. Let K_f f(tau)=integral_0^tau(tau-u)f(u)du and K_g f be the zero-data solution of ddot Y-VY=f. Both operators are positive. Subtraction gives y-x=alpha K_f x and D_alpha=D_0-c alpha K_g x. Thus x=D_0-alpha Kx where K=c K_g+(1-c)K_f.

## 2. Joint response estimates
Since da/dtau=a^3 H>=sqrt(Omega) a^(3/2), z=1-sqrt(Omega)tau/2>=a^(-1/2)>0 at every finite t, and a>=z^(-2). Define E(z)=3/(5z^2)+2z^3/5. E has initial value 1 and tau derivative 0, and ddot E=g0 Omega z^(-2) E. Wronskian differentiation gives d/dtau(dot D_0 E-D_0 dot E)=(V-g0 Omega z^(-2))D_0 E>=0; initial value v>=0. Hence D_0/E is nondecreasing, so D_0(u)/D_0(tau)<=E(u)/E(tau) for u<=tau. The free operator bound follows by integration. For K_g the normalized response to D_0 is integral_0^tau dv integral_0^v (D_0(u)/D_0(v))^2 du, by reduction of order. Replace D_0 by E to bound it. Solving these comparison equations with zero data gives dimensionless bounds
    Gz(z)=4*(z^(-2)/14-1/10+z^5/35)/E(z),
    Hz(z)=4*(-3 log(z)/5+z/2-13/25+z^5/50)/E(z).
Thus K_g D_0/D_0<=Gz/Omega, K_f D_0/D_0<=Hz/Omega. These formulas follow by two differentiations using d/dtau=-sqrt(Omega)/2 d/dz. Gz decreases with z by the positive double-integral representation; its limit at zero is 10/21. E decreases with z on (0,1], as does the free numerator (derivative -3/(5z)+1/2+z^4/10<=0). For z near zero, Hz<=4z using nonpositive nonlog terms, E>=3/(5z^2), and -log z<=1/z-1. Both bounds extend continuously to zero. The exact covering program proves Gz<=10/21 and Hz<=1/3. On every finite interval the positive operator K has D_0-weighted sup norm <=h=(7+3c)/(21 Omega).

## 3. Effective-pressure sensitivity
Let q= c(7+3c)/14, so alpha h<=q. In this section partial denotes differentiation in alpha. Differentiating x=D_0-alpha Kx twice and using the sensitivity signs gives 0<=-partial x/D_0<=h and 0<=partial^2 x/D_0<=2h^2: explicitly -partial x=Kx+alpha K(partial x)<=K D_0 and partial^2 x=-2K(partial x)-alpha K(partial^2 x)<=2K(hD_0). Put R_alpha=D_alpha/D_0, F_alpha=K_f x/D_0, p=(3/2)c^2 Gz, R=1-p>0. By positivity and D_alpha=D_0-c alpha K_g x,
    R<=R_alpha<=1, 0<=-partial R_alpha<=c Gz/Omega,
    partial^2 R_alpha>=0,
    0<=F_alpha<=Hz/Omega, partial F_alpha<=0,
    0<=partial^2 F_alpha<=2h^2 Hz/Omega.
In particular alpha*(-partial R_alpha)<=p. Write u=F_alpha/R_alpha. Quotient differentiation, discarding nonpositive terms, gives alpha partial u<=(Hz/Omega)p/R^2 and alpha^2 partial^2 u<=(Hz/Omega)(2q^2/R+2p^2/R^3). Since beta=alpha x/D_alpha=alpha-(1-c)alpha^2 u,
    partial beta+alpha partial^2 beta
    =1-(1-c)(4alpha u+5alpha^2 partial u+alpha^3 partial^2 u)
    >=1-(3/2)c(1-c)Hz/R*(4+5p/R+2p^2/R^2+2q^2).
The last lower bound is the exact covering predicate in verify.py.

## 4. Exact cover and interpretation
Cover [0,1]^2 by 100x100 closed rational cells in (c,z). On a z interval [l,u], Gz(l) is an upper bound and the free numerator at l divided by E(u) bounds Hz, using a rational upper bound on -log(l). At l=0 use 4u. Dyadic reduction puts the log argument in [1/2,1]; for t in that interval x=(1-t)/(1+t), -log t=2 sum_{j>=0} x^(2j+1)/(2j+1), and the ten-term tail is <=2*x^21/(21*(1-x^2)). On each c interval p and q increase with c and Gz; c(1-c) is maximized at 1/2 if contained, otherwise an endpoint. The subtracted bracket grows in p,q for 0<=p<1. Therefore each rational cell lower bound applies to its entire cell. All 10,000 bounds are >=3/20, with positive denominators. No sampling substitute or floating-point proof predicate.

## 5. Riccati completion
Let r_alpha=dot D_alpha/D_alpha. Then dot r_alpha=V-c beta-r_alpha^2. The Wronskian between D_0 and D_alpha gives r_alpha<=r_0, hence D_alpha(u)/D_alpha(tau)>=D_0(u)/D_0(tau) for u<=tau. Define Z=partial r_alpha+alpha partial^2 r_alpha; Z(0)=0 and
    dot Z+2r_alpha Z=-c(partial beta+alpha partial^2 beta)-2alpha(partial r_alpha)^2<=-3c/20.
Integrate with D_alpha^2:
    Z(tau)<=-(3c/20) integral_0^tau (D_alpha(u)/D_alpha(tau))^2 du
           <=-(3c/20) integral_0^tau (D_0(u)/D_0(tau))^2 du.
At alpha=0, partial beta=1, so partial r_0 equals -c times the final integral. Put phi=alpha G'(alpha). Because G=-integral_tau_a^tau_b r_alpha d tau, phi'=-integral Z >=(3/20)G'(0)>0. For theta>0, S'=[phi(theta k2^4)-phi(theta k1^4)]/theta >=(3/20)(k2^4-k1^4)G'(0). Continuity covers theta=0. Consequently if both theta values are admissible and |S(theta_hat)-S(theta)|<=epsilon, |theta_hat-theta|<=20 epsilon/[3(k2^4-k1^4)G'(0)].

## Scope and stop
The theorem is for fixed known background, common normalized initial data, deterministic linear growth and the cooperative pressure interval. Primordial amplitudes cancel in the power cross-ratio, unrestricted scale-time-dependent bias does not. The zero-pressure endpoint is not finite mass. Unknown background, radiation perturbations, earlier oscillatory matching, fundamental action, physical mass inference, empirical likelihood and novelty remain OPEN. No fifth-dimensional detection or cosmological truth claim. The Python exact cover is not a complete Lean proof; the separate Lean checkpoint checks only selected cleared-denominator arithmetic. Mac verification pending.
