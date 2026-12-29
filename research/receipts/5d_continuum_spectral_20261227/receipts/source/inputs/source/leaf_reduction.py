def leaf_reduction(bg,leaf,k):

    K=leaf["K"]
    W=leaf["W"]

    def local(expr,power=0,derivative=False):

        return local_jet(
            expr,power,bg,leaf,derivative
        )

    e=local(K*y**3/(2*n),3)

    f=local(K*n*y/2,1)

    Hl=local(H*n/y)

    g=local(W,3)

    w=local(
        W*y*y*J/(2*(n+y)),
        5
    )

    I=local(W*n*y*JP,3)

    ZA=6*e*Hl**2+f*(4*k*k/3)+I

    ZB=f*(-4*k*k/3)

    tau0=y*y*(-K*H+W*JP/(3*H))

    tauk=2*K*y*y/(9*H)

    tau_dot=(
        local(tau0,3,True)
        +local(tauk,1,True)*k*k
    )

    zeta=-local(tauk,1)*k*k

    zeta_dot=-local(tauk,1,True)*k*k

    # Local variables:
    #
    # 0 leaf physical velocity
    # 1 leaf physical field
    # 2 root shift
    # 3 root lapse
    # 4 residual leaf trace
    # 5 leaf shift
    #
    # Eliminate only the last two variables here.

    Z=s.zeros(6)
    Zd=s.zeros(6)

    def unit(i):
        v=s.zeros(6,1)
        v[i]=1
        return v

    def add(c,M):
        nonlocal Z,Zd

        c=Jet.cv(c)

        Z+=c.v*M
        Zd+=c.d*M

    def square(c,v):
        add(c,v*v.T)

    def cross(c,u,v):
        add(c,(u*v.T+v*u.T)/2)

    v=unit(0)
    Efield=unit(1)

    rootshift=unit(2)
    rootlapse=unit(3)

    trace=unit(4)
    shift=unit(5)

    square(e*q(2,3),v-k*shift)

    square(w,shift-rootshift)

    source=[
        (ZA,trace),
        (ZB,Efield)
    ]

    for i,(ci,vi) in enumerate(source):

        square(
            ci*ci/(24*e*Hl**2),
            vi
        )

        for cj,vj in source[i+1:]:

            cross(
                2*ci*cj/(24*e*Hl**2),
                vi,vj
            )

        cross(
            ci*(-k)/(3*Hl),
            vi,shift
        )

    square(-3*e*Hl**2,trace)

    square(
        f*(2*k*k/9),
        trace-Efield
    )

    square(
        local(
            W*spatial.coeff_monomial(E**2),
            3
        ),
        Efield
    )

    square(
        local(
            W*spatial.coeff_monomial(T**2),
            3
        ),
        trace
    )

    cross(
        local(
            W*spatial.coeff_monomial(E*T),
            3
        ),
        Efield,trace
    )

    square(-tau_dot/2,trace)

    cross(-zeta,trace,v)

    cross(-zeta_dot,trace,Efield)

    # Keep the root lapse as a global variable.
    # Its source has only the leaf trace here.

    cross(
        local(-W*y*J,3),
        trace,rootlapse
    )

    # Root lapse is not eliminated until after
    # every individual leaf has been reduced.

    return schur_jet(
        ms(Z),ms(Zd),4
    )
