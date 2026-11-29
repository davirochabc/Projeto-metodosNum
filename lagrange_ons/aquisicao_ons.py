"""
Seção 2 — Aquisição e Pré-processamento dos Dados (ONS)
Trabalho: Interpolação de Lagrange em Séries Temporais do Setor Elétrico

Este script realiza:
1. Consulta aos metadados do conjunto 'carga-energia' via API CKAN do ONS.
2. Localização automática do recurso CSV referente ao ano de 2025.
3. Download e leitura direta do CSV (separador ';', codificação UTF-8).
4. Filtragem do subsistema Nordeste ('NE'), ordenação cronológica e mapeamento
   do eixo temporal t = 0, 1, ..., n para um recorte contínuo de N dias.
"""

from typing import Tuple
import numpy as np
import pandas as pd
import requests

CKAN_ENDPOINT = "https://dados.ons.org.br/api/3/action/package_show?id=carga-energia"


def obter_url_csv_ons(ano: int = 2025, timeout: int = 30) -> str:
    """
    Consulta a API CKAN do ONS e retorna a URL do arquivo CSV
    correspondente ao ano informado.
    """
    resposta = requests.get(CKAN_ENDPOINT, timeout=timeout)
    resposta.raise_for_status()
    payload = resposta.json()

    if not payload.get("success"):
        raise RuntimeError("A API CKAN do ONS retornou falha na consulta de metadados.")

    recursos = payload["result"].get("resources", [])
    ano_str = str(ano)

    for recurso in recursos:
        formato = str(recurso.get("format", "")).strip().lower()
        nome = str(recurso.get("name", ""))
        url = str(recurso.get("url", ""))

        if formato == "csv" and (ano_str in nome or ano_str in url):
            return url

    raise FileNotFoundError(
        f"Nenhum recurso CSV referente ao ano {ano} foi encontrado no endpoint do ONS."
    )


def carregar_e_preprocessar_carga_ne(
    url_csv: str,
    subsistema: str = "NE",
    n_dias: int = 60,
    inicio_idx: int = 0,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """
    Baixa o CSV diretamente da URL do ONS, filtra o subsistema desejado,
    ordena cronologicamente e extrai um recorte contínuo de `n_dias`.

    Retorna:
        df_recorte: DataFrame filtrado com colunas ['din_instante', 't', 'val_cargaenergiamwmed']
        t: vetor NumPy de dias inteiros consecutivos [0, 1, ..., n_dias - 1]
        y: vetor NumPy da carga de energia verificada (MWmed)
    """
    # Download e parsing conforme padrão ONS (separador ';' e UTF-8)
    df = pd.read_csv(url_csv, sep=";", encoding="utf-8")

    # Normalização de nomes de colunas por segurança
    df.columns = [col.strip().lower() for col in df.columns]

    colunas_obrigatorias = {"id_subsistema", "din_instante", "val_cargaenergiamwmed"}
    faltantes = colunas_obrigatorias - set(df.columns)
    if faltantes:
        raise KeyError(f"Colunas esperadas ausentes no CSV: {sorted(faltantes)}")

    # Filtragem pelo subsistema Nordeste ('NE')
    df_ne = df[df["id_subsistema"].astype(str).str.strip().str.upper() == subsistema].copy()

    # Conversão de data/tempo e ordenação cronológica
    df_ne["din_instante"] = pd.to_datetime(df_ne["din_instante"], errors="coerce")
    df_ne["val_cargaenergiamwmed"] = pd.to_numeric(
        df_ne["val_cargaenergiamwmed"].astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    )

    # Remoção de registros inválidos e ordenação
    df_ne = (
        df_ne.dropna(subset=["din_instante", "val_cargaenergiamwmed"])
        .sort_values("din_instante")
        .drop_duplicates(subset=["din_instante"])
        .reset_index(drop=True)
    )

    if len(df_ne) < inicio_idx + n_dias:
        raise ValueError(
            f"Registros insuficientes ({len(df_ne)}) para recorte de {n_dias} dias "
            f"a partir do índice {inicio_idx}."
        )

    # Seleção do recorte contínuo de N = 60 dias consecutivos
    df_recorte = df_ne.iloc[inicio_idx : inicio_idx + n_dias].copy().reset_index(drop=True)

    # Mapeamento do eixo temporal t para dias inteiros consecutivos (0, 1, ..., n)
    df_recorte["t"] = np.arange(len(df_recorte), dtype=int)

    df_recorte = df_recorte[["din_instante", "t", "val_cargaenergiamwmed"]]
    t = df_recorte["t"].to_numpy(dtype=float)
    y = df_recorte["val_cargaenergiamwmed"].to_numpy(dtype=float)

    return df_recorte, t, y


if __name__ == "__main__":
    print("Consultando API CKAN do ONS...")
    url_csv_2025 = obter_url_csv_ons(ano=2025)
    print(f"Recurso CSV localizado: {url_csv_2025}\n")

    df_serie, t_dias, y_carga = carregar_e_preprocessar_carga_ne(
        url_csv=url_csv_2025,
        subsistema="NE",
        n_dias=60,
        inicio_idx=0,
    )

    print("Pré-processamento concluído com sucesso!")
    print(f"Período selecionado: {df_serie['din_instante'].iloc[0].date()} a {df_serie['din_instante'].iloc[-1].date()}")
    print(f"Total de pontos (N): {len(df_serie)}")
    print(f"Carga média no recorte: {y_carga.mean():.2f} MWmed\n")
    print("Primeiros 10 registros:")
    print(df_serie.head(10).to_string(index=False))