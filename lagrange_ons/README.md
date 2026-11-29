# Trabalho 2 — Interpolação de Lagrange em séries do ONS (carga do Nordeste)

## Como rodar
    pip install numpy pandas requests matplotlib scipy python-docx
    python main.py

Baixa o CSV de 2025 via API CKAN do ONS (sem CSV estático no repositório), roda a validação
cruzada, os Cenários A e B, e grava em `saida/`: 3 figuras, tabelas CSV e `relatorio_lagrange.docx`.

Opções: `--inicio N` (outro recorte de 60 dias), `--dias`, `--mc` (sorteios do Cenário B), `--csv arquivo` (depuração).
`--sintetico` só testa o pipeline offline (não usar nos resultados).

## Arquivos
- `aquisicao_ons.py` — fornecido pelo professor (API CKAN + pré-processamento)
- `lagrange.py` — Li(t), Pn(t), Pm, P1, P2, P3 e métricas (implementação própria)
- `validacao.py` — validação cruzada com scipy / numpy.interp
- `experimentos.py` — Cenários A e B, Monte Carlo, estabilidade, figuras
- `relatorio.py` — gera o relatório com os números reais
- `main.py` — executa tudo

## Antes de entregar
Preencher os nomes da dupla no relatório, conferir o texto da análise com seus resultados e revisar o limite de 4 páginas.
