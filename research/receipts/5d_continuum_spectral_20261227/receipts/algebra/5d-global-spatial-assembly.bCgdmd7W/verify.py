import sympy as s
import json
import signal
from pathlib import Path

signal.alarm(120)

def check(name,expr):
    assert s.cancel(expr)==0,(name,str(expr))
    print(name,":= PASS",flush=True)

a,w,g,j,U,R2,eps=s.symbols(
    "a w g j U R2 eps",positive=True
)

# Normalized local denominator.

we=a*w/(a+eps*w)
je=j+eps*g

den=we*je**2+R2+eps*U

delta=(
    w*a*(g+j/eps)**2
    +(a/eps+w)*(U+R2/eps)
)

check(
    "NORMALIZED_DETERMINANT_CORRESPONDENCE",
    den-delta*eps**2/(a+eps*w)
)

check(
    "LOCAL_DENOMINATOR_LIMIT",
    den.subs(eps,0)-(w*j*j+R2)
)

# Global root constraint matrix.

S,F,B,L,Rv,Ce,Le=s.symbols(
    "S F B L Rv Ce Le"
)

H=s.Matrix([
    [S,-F/2],
    [-F/2,0]
])

check("GLOBAL_ROOT_DETERMINANT",
      H.det()+F**2/4)

root=S*B**2-F*B*L-2*B*(Rv+Ce)-L*Le

check(
    "ROOT_LAPSE_CONSTRAINT",
    s.diff(root,L)+F*B+Le
)

root_reduced=root.subs(B,-Le/F)

check(
    "GLOBAL_ROOT_ELIMINATION",
    root_reduced
    -S*Le**2/F**2
    -2*Le*(Rv+Ce)/F
)

check(
    "ROOT_LAPSE_DISAPPEARS",
    s.diff(root_reduced,L)
)

# Generic finite-dimensional realization of
# the universal outer-product identity.
#
# The analytical argument is dimension
# independent; these checks audit its signs.

for n in (1,2,4,8):
    def vec(name):
        return s.Matrix(s.symbols(
            f"{name}0:{n}"
        ))

    b=vec("b")
    bd=vec("bd")
    r=vec("r")
    rd=vec("rd")
    c=vec("c")
    E=vec("E")

    d=s.diag(*s.symbols(f"d0:{n}"))

    Mdot=d+rd*b.T+r*bd.T

    P=c*b.T+b*c.T+S*b*b.T

    C=Mdot-P

    actual=(E.T*C*E)[0]

    expected=(
        (E.T*d*E)[0]
        -S*(b.dot(E))**2
        +b.dot(E)*(rd-2*c).dot(E)
        +r.dot(E)*bd.dot(E)
    )

    check(
        f"GLOBAL_QUADRATIC_FORM_DIM_{n}",
        actual-expected
    )

# Exact first-derivative transport
# through the rational local reduction.

t=s.symbols("time")

W=s.Function("W")(t)
A=s.Function("A")(t)
G=s.Function("G")(t)
C=s.Function("C")(t)
D=s.Function("D")(t)

M=W*G-A*C/D

expected=(
    s.diff(W,t)*G
    +W*s.diff(G,t)
    -(s.diff(A,t)*C+A*s.diff(C,t))/D
    +A*C*s.diff(D,t)/D**2
)

check(
    "LOCAL_FIRST_DERIVATIVE_TRANSPORT",
    s.diff(M,t)-expected
)

record={
    "normalized_determinant_correspondence":"PASS",
    "local_denominator_limit":"PASS",
    "global_root_elimination":"PASS",
    "global_quadratic_form_sign_audit":"4/4 PASS",
    "local_first_derivative_transport":"PASS",
    "localized_convergence":"ANALYTICAL_REVIEW_REQUIRED",
    "negative_energy_transfer":"CONDITIONAL",
    "independent_physical_completeness":"OPEN",
    "repository_modification":"NONE",
    "merge_gate":"CLOSED"
}

Path("VERIFICATION.json").write_text(
    json.dumps(record,indent=2)+"\n"
)

signal.alarm(0)

print("GLOBAL_SPATIAL_ALGEBRA := PASS")
print("MERGE_GATE := CLOSED")
