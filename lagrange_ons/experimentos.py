"""
Cenários A e B, métricas e figuras (Seção 3 e 4 da especificação).
"""
import os
from typing import Dict, List
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lagrange import METODOS, lagrange_global, lagrange_local, base_lagrange, metricas

NOMES = list(METODOS.keys())
CORES = {"Pm (global)": "#d62728", "P1": "#1f77b4", "P2": "#2ca02c", "P3": "#9467bd"}
ESTILOS = {"Pm (global)": "-", "P1": "--", "P2": "-.", "P3": ":"}


# ---------------------------------------------------------------- cenários
def cenario_A(t, y, k):
    """Nós = pontos a cada k dias. Validação = ocultos dentro de [t_0, t_último nó]."""
    idx = np.arange(0, len(t), k)
    nos, v = t[idx], y[idx]
    mask = np.ones(len(t), bool)
    mask[idx] = False
    mask &= (t > nos[0]) & (t < nos[-1])          # só interpolação (sem extrapolar)
    return nos, v, t[mask], y[mask]


def cenario_B(t, y, frac, rng):
    """Remove `frac` dos intermediários (1º e último ficam)."""
    interm = np.arange(1, len(t) - 1)
    rem = np.sort(rng.choice(interm, int(round(frac * len(interm))), replace=False))
    keep = np.setdiff1d(np.arange(len(t)), rem)
    return t[keep], y[keep], t[rem], y[rem]


def avaliar(nos, v, alvos, ya) -> Dict[str, Dict[str, float]]:
    return {nome: metricas(ya, f(alvos, nos, v)) for nome, f in METODOS.items()}


def lebesgue(nos, n_grade=800):
    """Constante de Lebesgue: max_t sum_i |Li(t)| (amplificação de erros nos dados)."""
    grade = np.linspace(nos[0], nos[-1], n_grade)
    return float(max(sum(abs(base_lagrange(i, t, nos)) for i in range(len(nos))) for t in grade))


# ------------------------------------------------------------- experimentos
def rodar_experimentos(t, y, n_mc=300, seed=42) -> dict:
    res = {"A": [], "B": [], "B_mc": [], "lebesgue_A": {}, "lebesgue_B": {}, "ks": (3, 5, 7), "fracs": (0.2, 0.4)}
    for k in res["ks"]:
        nos, v, alvos, ya = cenario_A(t, y, k)
        for nome, m in avaliar(nos, v, alvos, ya).items():
            res["A"].append({"k": k, "n_nos": len(nos), "grau_global": len(nos) - 1, "M": len(alvos), "metodo": nome, **m})
        res["lebesgue_A"][k] = lebesgue(nos)

    rng = np.random.default_rng(seed)
    for frac in res["fracs"]:
        # sorteio representativo (usado nos gráficos)
        nos, v, alvos, ya = cenario_B(t, y, frac, rng)
        res.setdefault("B_rep", {})[frac] = (nos, v, alvos, ya)
        res["lebesgue_B"][frac] = lebesgue(nos)
        # Monte Carlo
        acum = {n: [] for n in NOMES}
        for _ in range(n_mc):
            nos, v, alvos, ya = cenario_B(t, y, frac, rng)
            for nome, m in avaliar(nos, v, alvos, ya).items():
                acum[nome].append(m)
        for nome in NOMES:
            df = pd.DataFrame(acum[nome])
            linha = {"frac": frac, "metodo": nome, "n_mc": n_mc, "M": len(alvos), "n_nos": len(nos) }
            for met in ("MAE", "RMSE", "MAPE"):
                linha[met] = float(df[met].mean()); linha[met + "_med"] = float(df[met].median()); linha[met + "_dp"] = float(df[met].std())
            res["B_mc"].append(linha)
        # sorteio representativo -> tabela determinística
        nos, v, alvos, ya = res["B_rep"][frac]
        for nome, m in avaliar(nos, v, alvos, ya).items():
            res["B"].append({"frac": frac, "n_nos": len(nos), "grau_global": len(nos) - 1, "M": len(alvos), "metodo": nome, **m})

    # Estabilidade vs. número de nós (subamostragem uniforme, k = 2..10)
    est = []
    for k in range(2, 11):
        nos, v, alvos, ya = cenario_A(t, y, k)
        for nome, m in avaliar(nos, v, alvos, ya).items():
            est.append({"k": k, "n_nos": len(nos), "grau_global": len(nos) - 1, "metodo": nome, **m})
        est[-4]["leb"] = lebesgue(nos)
    res["estabilidade"] = est

    # Sazonalidade semanal: ACF e perfil por dia da semana (série sem tendência linear)
    r = y - np.polyval(np.polyfit(t, y, 1), t)
    acf = [float(np.corrcoef(r[:-l], r[l:])[0, 1]) for l in range(1, 22)]
    res["acf"] = acf
    return res


# ------------------------------------------------------------------ figuras
def _grade(nos, n=700):
    return np.linspace(nos[0], nos[-1], n)


def _plot_reconstrucao(ax, t, y, nos, v, alvos, ya, titulo, fim_semana=None):
    if fim_semana is not None:
        for i, d in enumerate(t[fim_semana]):
            ax.axvspan(d - 0.5, d + 0.5, color="#f2c14e", alpha=0.25, lw=0, label="Fim de semana" if i == 0 else None, zorder=0)
    ax.plot(t, y, color="0.35", lw=1.6, label="Série real (ONS)", zorder=2)
    g = _grade(nos)
    for nome in NOMES:
        ax.plot(g, METODOS[nome](g, nos, v), color=CORES[nome], ls=ESTILOS[nome], lw=1.3, label=nome, zorder=3)
    ax.scatter(alvos, ya, s=12, facecolor="none", edgecolor="k", lw=0.7, label="Ocultos (validação)", zorder=4)
    ax.scatter(nos, v, s=22, color="k", label="Nós", zorder=5)
    amp = y.max() - y.min()
    ax.set_ylim(y.min() - 0.6 * amp, y.max() + 0.6 * amp)     # corta explosões do Pm
    ax.set_title(titulo, fontsize=9)
    ax.set_xlabel("t (dias)", fontsize=8); ax.tick_params(labelsize=7); ax.grid(alpha=0.25)


def _legenda(fig, ax, y_anchor=-0.02):
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, fontsize=7.2, frameon=False, bbox_to_anchor=(0.5, y_anchor))


def gerar_figuras(t, y, res, pasta, datas=None):
    os.makedirs(pasta, exist_ok=True)
    caminhos = {}
    fs = None if datas is None else (np.asarray(pd.DatetimeIndex(datas).dayofweek) >= 5)

    fig, axs = plt.subplots(1, 3, figsize=(12, 3.7), sharey=True)
    for ax, k in zip(axs, res["ks"]):
        nos, v, alvos, ya = cenario_A(t, y, k)
        _plot_reconstrucao(ax, t, y, nos, v, alvos, ya, f"Cenário A — k = {k} ({len(nos)} nós, Pm de grau {len(nos)-1})", fs)
    axs[0].set_ylabel("Carga NE (MWmed)", fontsize=8)
    _legenda(fig, axs[0]); fig.tight_layout(rect=(0, 0.07, 1, 1))
    caminhos["A"] = os.path.join(pasta, "fig_cenario_A.png"); fig.savefig(caminhos["A"], dpi=200); plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12, 3.7), sharey=True)
    for ax, frac in zip(axs, res["fracs"]):
        nos, v, alvos, ya = res["B_rep"][frac]
        _plot_reconstrucao(ax, t, y, nos, v, alvos, ya, f"Cenário B — {int(frac*100)}% removidos ({len(nos)} nós, Pm de grau {len(nos)-1})", fs)
    axs[0].set_ylabel("Carga NE (MWmed)", fontsize=8)
    _legenda(fig, axs[0]); fig.tight_layout(rect=(0, 0.07, 1, 1))
    caminhos["B"] = os.path.join(pasta, "fig_cenario_B.png"); fig.savefig(caminhos["B"], dpi=200); plt.close(fig)

    # Estabilidade + sazonalidade
    est = pd.DataFrame(res["estabilidade"])
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.3))
    for nome in NOMES:
        d = est[est.metodo == nome]
        axs[0].semilogy(d.k, d.RMSE, marker="o", ms=3.5, color=CORES[nome], ls="-", label=nome)
    axs[0].axvline(7, color="0.5", ls=":"); axs[0].set_xlabel("passo k (dias)", fontsize=8); axs[0].set_ylabel("RMSE (MWmed)", fontsize=8)
    axs[0].set_title("Erro × passo k (nós uniformes)", fontsize=9); axs[0].legend(fontsize=7); axs[0].grid(alpha=0.25)
    d = est[est.metodo == "Pm (global)"]
    axs[1].semilogy(d.grau_global, d.RMSE, marker="o", ms=3.5, color=CORES["Pm (global)"], label="RMSE de Pm")
    lebs = [(r.grau_global, r.leb) for r in est.itertuples() if r.metodo == NOMES[0] and not np.isnan(getattr(r, "leb", np.nan))]
    if lebs:
        ax2 = axs[1].twinx(); ax2.semilogy(*zip(*lebs), color="0.4", ls="--", marker="s", ms=3, label="Const. de Lebesgue")
        ax2.set_ylabel("Λ (Lebesgue)", fontsize=8); ax2.tick_params(labelsize=7)
    axs[1].set_xlabel("grau m do polinômio global", fontsize=8); axs[1].set_title("Instabilidade do Pm × grau", fontsize=9)
    axs[1].grid(alpha=0.25)
    axs[2].bar(range(1, 22), res["acf"], color=["#d62728" if l == 7 else "#4c78a8" for l in range(1, 22)])
    axs[2].set_xlabel("defasagem (dias)", fontsize=8); axs[2].set_title("Autocorrelação (série sem tendência)", fontsize=9); axs[2].grid(alpha=0.25)
    for a in axs: a.tick_params(labelsize=7)
    fig.tight_layout()
    caminhos["E"] = os.path.join(pasta, "fig_estabilidade_sazonalidade.png"); fig.savefig(caminhos["E"], dpi=200); plt.close(fig)
    return caminhos


def salvar_tabelas(res, pasta):
    os.makedirs(pasta, exist_ok=True)
    pd.DataFrame(res["A"]).to_csv(os.path.join(pasta, "metricas_cenario_A.csv"), index=False, float_format="%.6g")
    pd.DataFrame(res["B"]).to_csv(os.path.join(pasta, "metricas_cenario_B_sorteio.csv"), index=False, float_format="%.6g")
    pd.DataFrame(res["B_mc"]).to_csv(os.path.join(pasta, "metricas_cenario_B_montecarlo.csv"), index=False, float_format="%.6g")
    pd.DataFrame(res["estabilidade"]).to_csv(os.path.join(pasta, "estabilidade_vs_k.csv"), index=False, float_format="%.6g")
