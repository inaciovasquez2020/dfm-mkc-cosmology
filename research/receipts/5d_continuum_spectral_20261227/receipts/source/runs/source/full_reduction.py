def full_reduction(bg,k):

    p=bg["p"]
    rho=bg["rho"]

    leaves=bg["leaves"]

    N=len(leaves)+1

    # Physical velocities, physical fields,
    # root shift, root lapse.

    dim=2*N+2

    Z=s.zeros(dim)
    Zd=s.zeros(dim)

    rootshift=2*N
    rootlapse=2*N+1

    for i,leaf in enumerate(leaves):

        local,locald=leaf_reduction(
            bg,leaf,k
        )

        indices=[
            i,
            N+i,
            rootshift,
            rootlapse
        ]

        for j in range(4):
            for l in range(4):

                Z[indices[j],indices[l]]+=local[j,l]

                Zd[indices[j],indices[l]]+=locald[j,l]

    def unit(i):

        v=s.zeros(dim,1)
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

    b0=unit(rootshift)
    L0=unit(rootlapse)

    dustv=unit(N-1)
    dustq=unit(2*N-1)

    e0=Jet(p/2,3*p/2)

    H0=Jet(1,bg["Hd"])

    dust=Jet(rho/2,rho)

    # Root EH scalar action before lapse removal:
    #
    # -4*e0*H0*k*b0*L0
    # -6*e0*H0^2*L0^2

    cross(-4*e0*H0*k,b0,L0)

    square(-6*e0*H0**2,L0)

    square(dust,dustv+b0)

    cross(Jet(rho*k),dustq,L0)

    print("ELIMINATING_FINAL_TWO_ROOT_CONSTRAINTS")

    reduced,rd=schur_jet(
        ms(Z),ms(Zd),2*N
    )

    return {
        "K":reduced[:N,:N],
        "M":reduced[:N,N:],
        "P":reduced[N:,N:],
        "Kd":rd[:N,:N],
        "Md":rd[:N,N:]
    }
