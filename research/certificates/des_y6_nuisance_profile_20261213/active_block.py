"""Bounded interior active-block Newton steps for a deterministic objective."""
import numpy as np

H = 5e-5
TARGET = .35
MAX_ACTIVE = 8
MAX_SWEEPS = 8


def derivatives(f, u, h=H):
    """Centered full gradient and diagonal curvature, with one common base."""
    u = np.asarray(u, float)
    if not np.all((u > 2*h) & (u < 1-2*h)):
        raise ValueError("interior finite-difference domain exhausted")
    f0 = float(f(u))
    g = np.empty_like(u)
    d = np.empty_like(u)
    for i in range(len(u)):
        a = u.copy(); b = u.copy()
        a[i] -= h; b[i] += h
        fp, fm = float(f(b)), float(f(a))
        g[i] = (fp-fm)/(b[i]-a[i])
        d[i] = ((fp-f0)+(fm-f0))/(h*h)
    if not (np.isfinite(f0) and np.isfinite(g).all() and np.isfinite(d).all()):
        raise ValueError("nonfinite derivative")
    return f0, g, d


def active_newton(f, start, emit=lambda record: None):
    """Only accept measured descent. Caller owns total evaluation/time guards."""
    u = np.asarray(start, float).copy()
    if u.shape != (40,):
        raise ValueError("expected 40 normalized nuisance coordinates")
    for sweep in range(MAX_SWEEPS+1):
        f0, g, d = derivatives(f, u)
        residual = float(np.max(np.abs(g)))
        emit({"sweep":sweep,"objective":f0,"residual":residual,
              "gradient":g.tolist(),"diagonal":d.tolist(),"u":u.tolist()})
        if residual <= TARGET:
            return u, True, "active-block target reached"
        if sweep == MAX_SWEEPS:
            break
        indices = np.argsort(-np.abs(g), kind="stable")
        active = indices[np.abs(g[indices]) > .25][:MAX_ACTIVE]
        k = len(active)
        block = np.diag(d[active].copy())
        for a in range(k):
            for b in range(a+1,k):
                i,j = active[a],active[b]
                vals = []
                for si,sj in ((1,1),(1,-1),(-1,1),(-1,-1)):
                    v = u.copy(); v[i] += si*H; v[j] += sj*H
                    vals.append(float(f(v)))
                block[a,b] = block[b,a] = ((vals[0]-vals[1])-(vals[2]-vals[3]))/(4*H*H)
        if not np.isfinite(block).all():
            return u, False, "nonfinite mixed curvature"
        scale = 1/np.sqrt(np.maximum(np.abs(d[active]),100.))
        scaled = scale[:,None]*block*scale[None,:]
        eig, vec = np.linalg.eigh(scaled)
        # Positive regularization, including indefinite/noisy estimates.
        floor = max(.05,.001*float(np.max(np.abs(eig))))
        p = -scale*(vec @ ((vec.T @ (scale*g[active]))/np.maximum(eig,floor)))
        diagonal = -g[active]/np.maximum(np.abs(d[active]),100.)
        emit({"sweep":sweep,"active":active.tolist(),"mixed_hessian":block.tolist(),
              "scaled_eigenvalues":eig.tolist(),"regularization_floor":floor})
        accepted = False
        for label, step in (("block",p),("diagonal",diagonal)):
            step = np.asarray(step,float)
            length = float(np.max(np.abs(step)))
            if not np.isfinite(length) or length == 0:
                continue
            step *= min(1.,.005/length)
            for power in range(8):
                delta = step*(.5**power)
                v = u.copy(); v[active] += delta
                if not np.all((v>2*H)&(v<1-2*H)):
                    continue
                slope = float(g[active] @ delta)
                if slope >= 0:
                    continue
                fv = float(f(v))
                if np.isfinite(fv) and fv < f0-1e-10 and fv <= f0+1e-4*slope:
                    u = v
                    emit({"sweep":sweep,"accepted":label,"backtracks":power,
                          "objective":fv,"decrease":f0-fv,"u":u.tolist()})
                    accepted = True
                    break
            if accepted:
                break
        if not accepted:
            return u, False, "no measured descent in bounded active block"
    return u, False, "active-block sweep limit"
