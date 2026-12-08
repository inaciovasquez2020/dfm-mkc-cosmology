"""Bounded DESI DR2 Gaussian BAO shape test, standard library only."""
import hashlib,json,math,urllib.request
from fractions import Fraction as Q
REV="bb0c1c9009dc76d1391300e169e8df38fd1096db"
ROOT="https://raw.githubusercontent.com/CobayaSampler/bao_data/"+REV+"/desi_bao_dr2/desi_gaussian_bao_ALL_GCcomb_"
FILES={"mean":(472,"8aff444fdb42c0946342aa0011ab287eda097c4c"),"cov":(2547,"fd8e5697ab61379b07b52efb781ea6713417a4d9")}
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def fetch(key):
    n,sha=FILES[key]
    with urllib.request.urlopen(ROOT+key+".txt",timeout=25) as r: b=r.read(n+1)
    need(len(b)==n and hashlib.sha1(("blob "+str(n)+"\0").encode()+b).hexdigest()==sha,"source "+key)
    return b
def dot(a,b): return math.fsum(x*y for x,y in zip(a,b))
def chol(C):
    n=len(C); L=[[0.0]*n for _ in C]
    for i in range(n):
        for j in range(i+1):
            need(C[i][j]==C[j][i],"covariance symmetry")
            a=C[i][j]-dot(L[i][:j],L[j][:j])
            if i==j:
                need(a>0,"covariance SPD"); L[i][j]=math.sqrt(a)
            else: L[i][j]=a/L[j][j]
    return L
def white(L,x):
    y=[]
    for i,v in enumerate(x): y.append((v-dot(L[i][:i],y))/L[i][i])
    return y
def main():
    raw={k:fetch(k) for k in FILES}
    rows=[l.split() for l in raw["mean"].decode().splitlines() if l.strip() and not l.startswith("#")]
    C=[list(map(float,l.split())) for l in raw["cov"].decode().splitlines() if l.strip()]
    n=len(rows); need(n==13 and len(C)==n and all(len(r)==n for r in C),"shape")
    need(all(len(r)==3 for r in rows),"mean schema")
    labels=[(float(z),tag) for z,_,tag in rows]
    expected=[(.295,"DV_over_rs")]+[(z,t) for z in (.51,.706,.934,1.321,1.484) for t in ("DM_over_rs","DH_over_rs")]+[(2.33,"DH_over_rs"),(2.33,"DM_over_rs")]
    need(labels==expected,"row labels")
    L=chol(C); y=white(L,[float(r[1]) for r in rows])
    def score(E,D):
        v=[]
        for z,tag in labels:
            dm,dh=D(z),1/E(z)
            v.append({"DM_over_rs":dm,"DH_over_rs":dh,"DV_over_rs":(z*dm*dm*dh)**(1/3)}[tag])
        x=white(L,v); A=dot(x,y)/dot(x,x)
        need(A>0,"positive scale")
        r=[a-A*b for a,b in zip(y,x)]
        need(abs(dot(x,r))<1e-8,"profile stationary")
        return A,dot(r,r)
    def lcdm(om,steps):
        def E(z): return math.sqrt(om*(1+z)**3+1-om)
        def D(z):
            h=z/steps
            return h/3*(1+1/E(z)+math.fsum((4 if i%2 else 2)/E(i*h) for i in range(1,steps)))
        return score(E,D)
    def fit(steps):
        a,b=.05,.7
        for _ in range(55):
            l=a+(b-a)/3;r=b-(b-a)/3
            if lcdm(l,steps)[1]<lcdm(r,steps)[1]: b=r
            else:a=l
        om=(a+b)/2; A,c=lcdm(om,steps);return {"omega_m":om,"scale":A,"chi2":c}
    a,b=fit(256),fit(512);need(abs(a["chi2"]-b["chi2"])<1e-6 and abs(a["omega_m"]-b["omega_m"])<1e-6,"refinement")
    cases=[]
    for name,p in [("expanding_J",Q(0)),("expanding_E",Q(1,3)),("EMD_J",Q(2,3)),("EMD_E",Q(11,15))]:
        pp=float(p)
        A,c=score(lambda z:(1+z)**pp,lambda z:math.expm1((1-pp)*math.log1p(z))/(1-pp))
        cases.append({"name":name,"p":str(p),"scale":A,"chi2":c,"delta_chi2":c-b["chi2"]})
    need(abs(b["chi2"]-10.271041002680422)<1e-5,"independent JS comparison")
    for row,target in zip(cases,[14606.344810005769,6869.755091974937,2094.44512363543,1496.6191539115957]):
        need(abs(row["chi2"]-target)<1e-5,"independent JS comparison "+row["name"])
    # Exact Einstein-frame energy identities for the specified electric EMD solution.
    K=Q(27,64)+Q(9,16)+Q(51,32); V=Q(255,32); rho=K+V
    need(rho==3*Q(15,8)**2 and K/rho==Q(11,45) and (K-V)/rho==Q(-23,45),"EMD energy identities")
    print("AUDIT_RESULT "+json.dumps({"status":"COMPUTATION_PASS_FIXED_GEOMETRY_ONLY","source_revision":REV,"sha256":{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},"n":n,"lcdm":b,"cases":cases,"emd_E_w":"-23/45","full_physical_model":"NOT_RUN","siren_fit":"NOT_RUN"},sort_keys=True))
if __name__=="__main__":main()
