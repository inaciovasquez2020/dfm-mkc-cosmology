"""Add only the effective-CPL method to the already registered direct field."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
old=p.read_text()
binding="        procedure :: BackgroundDensityAndPressure => TDFM_Background\n"
anchor="    function TDFMQuadratic_PythonClass() result(name)\n"
newbinding="        procedure :: Effective_w_wa => TDFM_Effective_w_wa\n"
method="""    subroutine TDFM_Effective_w_wa(this,w,wa)
    class(TDFMQuadratic), intent(inout) :: this
    real(dl), intent(out) :: w,wa
    real(dl) rho
    call this%BackgroundDensityAndPressure(1._dl,1._dl,rho,w)
    wa=-1._dl-w
    write(*,'(A,2ES24.15)') 'DFM_EFFECTIVE_CPL ',w,wa
    end subroutine TDFM_Effective_w_wa

"""
assert old.count(binding)==1 and old.count(anchor)==1 and "TDFM_Effective_w_wa" not in old
fixed=old.replace(binding,binding+newbinding).replace(anchor,method+anchor)
assert fixed.replace(newbinding,"").replace(method,"")==old
p.write_text(fixed)
print("EFFECTIVE_CPL_ONLY_PATCH")
