def local_jet(
    expr,power,bg,leaf,
    derivative=False
):

    expr=s.sympify(expr)

    vals={
        y:leaf["y"],
        n:leaf["n"],
        H:s.Integer(1)
    }

    yd=leaf["yd"]
    nd=leaf["nd"]

    Hd=bg["Hd"]

    def val(f):
        return simp(f.subs(vals))

    f0=val(expr)

    first=(
        val(expr.diff(y))*yd
        +val(expr.diff(n))*nd
        +val(expr.diff(H))*Hd
    )

    total_first=power*f0+first

    if not derivative:

        return Jet(f0,total_first)

    # Second derivatives are needed only for the
    # integrated trace terms. Their coefficients
    # are independent of the leaf lapse ratio.

    assert not expr.has(n)

    ydd=leaf["ydd"]
    Hdd=bg["Hdd"]

    second=(
        val(expr.diff(y,2))*yd**2
        +2*val(expr.diff(y,H))*yd*Hd
        +val(expr.diff(H,2))*Hd**2
        +val(expr.diff(y))*ydd
        +val(expr.diff(H))*Hdd
    )

    total_second=(
        (power**2+power*Hd)*f0
        +2*power*first
        +second
    )

    return Jet(total_first,total_second)
