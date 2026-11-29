"""Carregamento dos dados: ONS (padrão), CSV local (--csv) ou série sintética (--sintetico, só testes)."""
import numpy as np
import pandas as pd
from aquisicao_ons import obter_url_csv_ons, carregar_e_preprocessar_carga_ne


def carregar(modo="ons", ano=2025, n_dias=60, inicio_idx=0, csv=None):
    if modo == "ons":
        url = obter_url_csv_ons(ano=ano)
        df, t, y = carregar_e_preprocessar_carga_ne(url, "NE", n_dias, inicio_idx)
        return df, t, y, f"ONS (CKAN) — {url}"
    if modo == "csv":
        df, t, y = carregar_e_preprocessar_carga_ne(csv, "NE", n_dias, inicio_idx)
        return df, t, y, f"CSV local — {csv}"
    # sintético: APENAS para testar o pipeline offline. NÃO são dados do ONS.
    rng = np.random.default_rng(0)
    t = np.arange(n_dias, dtype=float)
    dias = pd.date_range("2025-01-01", periods=n_dias)
    semana = np.array([+700, +800, +750, +700, +650, -500, -1400])[dias.dayofweek]
    y = 11500 + 8 * t + semana + rng.normal(0, 150, n_dias)
    df = pd.DataFrame({"din_instante": dias, "t": t.astype(int), "val_cargaenergiamwmed": y})
    return df, t, y, "SINTÉTICO (apenas teste — não é dado do ONS)"
