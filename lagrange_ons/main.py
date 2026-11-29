"""
Trabalho 2 — Interpolação de Lagrange em séries do ONS (carga do Nordeste).

Uso:
    python main.py                 # baixa os dados do ONS via API CKAN (padrão)
    python main.py --inicio 0 --dias 60 --ano 2025
    python main.py --csv arquivo.csv      # CSV baixado manualmente (só para depuração)
    python main.py --sintetico            # teste offline do pipeline (NÃO usar no relatório)
Saídas em ./saida: figuras, tabelas CSV e relatorio_lagrange.docx
"""
import argparse, os, json
import numpy as np
from dados import carregar
from validacao import validar
from experimentos import rodar_experimentos, gerar_figuras, salvar_tabelas
from relatorio import montar_relatorio


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ano", type=int, default=2025)
    p.add_argument("--dias", type=int, default=60)
    p.add_argument("--inicio", type=int, default=0)
    p.add_argument("--csv"); p.add_argument("--sintetico", action="store_true")
    p.add_argument("--mc", type=int, default=300, help="sorteios Monte Carlo do Cenário B")
    p.add_argument("--saida", default="saida")
    p.add_argument("--integrantes", default="Davi Rocha e João Victor Muniz")
    a = p.parse_args()

    modo = "sintetico" if a.sintetico else ("csv" if a.csv else "ons")
    df, t, y, fonte = carregar(modo, a.ano, a.dias, a.inicio, a.csv)
    print(f"Fonte: {fonte}\nPeríodo: {df['din_instante'].iloc[0].date()} a {df['din_instante'].iloc[-1].date()}  (N = {len(t)})")

    val = validar(t, y)
    res = rodar_experimentos(t, y, n_mc=a.mc)
    os.makedirs(a.saida, exist_ok=True)
    salvar_tabelas(res, a.saida)
    figs = gerar_figuras(t, y, res, a.saida, df['din_instante'])
    docx = montar_relatorio(df, t, y, res, val, figs, fonte, a.saida, a.integrantes)
    print("\nArquivos gerados em", os.path.abspath(a.saida))
    print(" -", docx)


if __name__ == "__main__":
    main()
