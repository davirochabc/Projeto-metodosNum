"""Validação cruzada do núcleo numérico (scipy / numpy.interp só aqui)."""
import numpy as np
from scipy.interpolate import lagrange as sp_lagrange
from lagrange import lagrange_global, lagrange_local, _janela_local, lagrange_eval


def validar(t, y, verbose=True) -> dict:
    res = {}
    # Global em grau moderado (scipy é instável em grau alto): nós a cada 7 dias
    nos = t[::7]; v = y[::7]
    alvos = np.setdiff1d(t, nos)
    alvos = alvos[(alvos > nos[0]) & (alvos < nos[-1])]
    ref = sp_lagrange(nos, v)(alvos)
    res["Pm vs scipy.lagrange (grau %d)" % (len(nos) - 1)] = float(np.max(np.abs(lagrange_global(alvos, nos, v) - ref)) / np.max(np.abs(ref)))
    # P1 vs np.interp
    nos = t[::5]; v = y[::5]
    alvos = np.setdiff1d(t, nos); alvos = alvos[(alvos > nos[0]) & (alvos < nos[-1])]
    res["P1 vs numpy.interp"] = float(np.max(np.abs(lagrange_local(alvos, nos, v, 1) - np.interp(alvos, nos, v))))
    # P2 e P3 vs scipy.lagrange sobre a mesma janela
    for g in (2, 3):
        d = 0.0
        for a in alvos:
            w = _janela_local(a, nos, g)
            d = max(d, abs(lagrange_eval(a, nos[w], v[w]) - sp_lagrange(nos[w], v[w])(a)))
        res[f"P{g} vs scipy.lagrange (janela local)"] = float(d)
    # Propriedade: Pm reproduz os nós (Li(tj)=delta_ij)
    nos = t[::7]; v = y[::7]
    res["Pm nos nós (erro máx.)"] = float(np.max(np.abs(lagrange_global(nos, nos, v) - v)))
    if verbose:
        print("=== Validação cruzada ===")
        for k, val in res.items():
            print(f"  {k}: {val:.3e}")
    return res
