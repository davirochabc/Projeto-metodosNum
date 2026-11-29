"""Geração automática do relatório técnico (.docx)"""
import os
import numpy as np
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT


def _p(doc, texto="", negrito=False, tam=9.5, italico=False, centro=False, espaco=3):
    par = doc.add_paragraph()
    r = par.add_run(texto); r.bold = negrito; r.italic = italico; r.font.size = Pt(tam)
    par.paragraph_format.space_after = Pt(espaco); par.paragraph_format.space_before = Pt(0)
    if centro: par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else: par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return par


def _h(doc, texto):
    par = _p(doc, texto, negrito=True, tam=11, espaco=2); par.paragraph_format.space_before = Pt(5)
    par.paragraph_format.keep_with_next = True


def _tabela(doc, cab, linhas, tam=8):
    t = doc.add_table(rows=1, cols=len(cab)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h in zip(t.rows[0].cells, cab):
        c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(tam)
    for ln in linhas:
        cells = t.add_row().cells
        for c, v in zip(cells, ln):
            c.text = ""; r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(tam)
    for row in t.rows:
        for c in row.cells:
            for par in c.paragraphs:
                par.paragraph_format.space_after = Pt(0); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return t


def _f(x):
    return f"{x:,.1f}".replace(",", " ") if abs(x) < 1e6 else f"{x:.2e}"


def _g(x):
    return f"{x:.2e}" if (abs(x) >= 1e5 or (0 < abs(x) < 1e-2)) else f"{x:.2f}"


DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


def _n(x, nd=0):
    """Número com vírgula decimal e separador de milhar por espaço."""
    return f"{x:,.{nd}f}".replace(",", " ").replace(".", ",")


def _pct(x, nd=0):
    return _n(100 * x, nd) + "%"


def _melhores(d, tol=0.05):
    """Melhor método e métodos em empate prático (RMSE até `tol` acima do melhor)."""
    b = min(d, key=d.get)
    emp = [m for m in d if m != b and d[m] <= d[b] * (1 + tol)]
    return b, emp


def _rotulo(b, emp):
    return b + (f" (empate prático com {', '.join(emp)})" if emp else "")


def _texto_analise(df, t, y, res, A, Bm):
    ks, fracs = res["ks"], res["fracs"]
    RA = {(r.k, r.metodo): r.RMSE for r in A.itertuples()}
    RB = {(r.frac, r.metodo): r.RMSE_med for r in Bm.itertuples()}
    nomes = list(dict.fromkeys(A.metodo))
    PM, loc = nomes[0], nomes[1:]
    est = pd.DataFrame(res["estabilidade"]); estpm = est[est.metodo == PM].sort_values("grau_global")

    # ---- parágrafo 1: comparação geral e estabilidade
    pa = ["k = %d: %s" % (k, _rotulo(*_melhores({m: RA[(k, m)] for m in nomes}))) for k in ks]
    pb = ["%d%%: %s" % (round(f * 100), _rotulo(*_melhores({m: RB[(f, m)] for m in nomes}))) for f in fracs]
    casos = [RA[(k, PM)] > RA[(k, "P1")] for k in ks] + [RB[(f, PM)] > RB[(f, "P1")] for f in fracs]
    n_pior = sum(casos)
    quant = "em todos os" if n_pior == len(casos) else f"em {n_pior} dos"
    razoes = ", ".join(f"{RA[(k, PM)] / RA[(k, 'P1')]:.2g} (k = {k})".replace(".", ",") for k in ks)
    razoesB = ", ".join(f"{RB[(f, PM)] / RB[(f, 'P1')]:.2g} ({round(f*100)}%)".replace(".", ",") for f in fracs)
    leb = ", ".join(f"{res['lebesgue_A'][k]:.2g} (k = {k})".replace(".", ",") for k in ks)
    spread = max(max(RA[(k, m)] for m in loc) / min(RA[(k, m)] for m in loc) - 1 for k in ks)
    g1, g2 = int(estpm.grau_global.iloc[0]), int(estpm.grau_global.iloc[-1])
    r1, r2 = float(estpm.RMSE.iloc[0]), float(estpm.RMSE.iloc[-1])
    corr = float(np.corrcoef(estpm.grau_global, np.log10(estpm.RMSE))[0, 1])
    if corr > 0.5:
        tend = (f"No experimento de estabilidade (k = 2 a 10), o RMSE do Pm cresce com o grau, de {_n(r1)} MWmed (grau {g1}) "
                f"até {_n(r2)} MWmed (grau {g2}), compatível com Runge e com a amplificação de erros pela constante de Lebesgue.")
    else:
        tend = (f"No experimento de estabilidade (k = 2 a 10), o RMSE do Pm foi de {_n(r1)} MWmed (grau {g1}) a {_n(r2)} MWmed (grau {g2}), "
                "sem crescimento monotônico com o grau neste recorte; ainda assim a constante de Lebesgue cresce com o grau.")
    p1 = (f"Melhor método (menor RMSE; empate prático = diferença de até 5%) no Cenário A: " + "; ".join(pa) +
          "; no Cenário B (mediana dos sorteios): " + "; ".join(pb) + ". "
          f"O Pm teve RMSE maior que o P1 {quant} {len(casos)} casos avaliados. A razão RMSE(Pm)/RMSE(P1) é {razoes} no Cenário A e {razoesB} no Cenário B (mediana); "
          f"a constante de Lebesgue dos nós do Cenário A vale {leb}. " + tend +
          f" Já P1, P2 e P3 usam só nós vizinhos: o erro segue o termo local hᵈ⁺¹ e a diferença entre eles no Cenário A é de no máximo {_pct(spread)}, "
          "de modo que aumentar o grau local de 1 para 3 não trouxe ganho relevante.")

    # ---- parágrafo 2: sazonalidade semanal e k = 7
    acf = res["acf"]; a7 = acf[6]
    lag_max = int(np.argmax(acf)) + 1
    rank = 1 + sum(1 for v in acf if v > a7)
    pico_local = a7 > acf[5] and a7 > acf[7]
    if lag_max == 7:
        desc_acf = "o maior valor entre as defasagens de 1 a 21 dias"
    else:
        desc_acf = (f"o {rank}º maior entre as 21 defasagens (o maior é {_n(acf[lag_max-1], 2)}, na defasagem de {lag_max} dia{'s' if lag_max > 1 else ''})"
                    + ("; é um pico local, maior que as defasagens vizinhas" if pico_local else ""))
    r = y - np.polyval(np.polyfit(t, y, 1), t)
    dow = df["din_instante"].dt.dayofweek.to_numpy()
    prof = np.array([r[dow == d].mean() for d in range(7)])
    amp = float(prof.max() - prof.min())
    dia_nos = DIAS[int(dow[0])]
    sd_serie, sd_nos = float(y.std()), float(y[::7].std())
    r7 = {m: RA[(7, m)] for m in nomes}
    loc7 = [r7[m] for m in loc]
    razao = (min(loc7) + max(loc7)) / 2 / sd_serie
    if razao >= 0.9:
        leitura = ("a reconstrução praticamente não melhora a previsão por uma constante igual à média da série")
    else:
        leitura = f"a reconstrução fica {_pct(1 - razao)} abaixo do desvio-padrão da série"
    deg = {m: RA[(7, m)] / RA[(3, m)] - 1 for m in loc}
    d1 = deg["P1"]; dmax, dmin = max(deg.values()), min(deg.values())
    d57 = RA[(7, "P1")] / RA[(5, "P1")] - 1
    sev = "severa" if dmin >= 0.5 else ("moderada" if dmin >= 0.15 else "pequena")
    p2 = (f"Sazonalidade semanal: a autocorrelação da carga sem tendência na defasagem de 7 dias é {_n(a7, 2)}, {desc_acf}. "
          f"A média por dia da semana (série sem tendência) varia {_n(amp)} MWmed entre o dia mais alto e o mais baixo, o que equivale a {_pct(amp / sd_serie)} do desvio-padrão da série ({_n(sd_serie)} MWmed). "
          f"Com k = 7, todos os nós caem numa {dia_nos} (mesma fase do ciclo): pelo critério de Nyquist seria preciso amostrar a cada no máximo 3,5 dias para representar um ciclo de 7 dias, "
          "e com k = 7 ocorre aliasing, de modo que a variação intrassemanal fica invisível para qualquer interpolador, de qualquer grau. "
          f"O desvio-padrão dos nós é {_n(sd_nos)} MWmed (série: {_n(sd_serie)}). "
          f"Com k = 7 o RMSE dos métodos locais é {_n(min(loc7))} a {_n(max(loc7))} MWmed e o do Pm é {_n(r7[PM])} MWmed, ou seja, {leitura}. "
          f"De k = 3 para k = 7, o RMSE dos métodos locais aumenta de {_pct(dmin)} a {_pct(dmax)} (P1: {_n(RA[(3, 'P1')])} → {_n(RA[(7, 'P1')])} MWmed; de k = 5 para k = 7, P1 varia {_pct(d57)}), "
          f"uma degradação {sev} neste recorte. "
          + (f"Com k = 5 o ciclo semanal também sofre aliasing (reaparece como uma oscilação espúria de período {format(1 / (1 / 5 - 1 / 7), '.1f').replace('.', ',')} dias), o que ajuda a explicar por que k = 5 e k = 7 têm erros próximos. " if abs(d57) <= 0.15 else "") +
          "Como P1, P2 e P3 ficam muito próximos, o limite está na informação contida nos nós, e não no grau do polinômio.")

    # ---- conclusão
    medA = float(np.mean([RA[(k, "P1")] for k in ks])); medB = float(np.mean([RB[(f, "P1")] for f in fracs]))
    cmp_ = "menor" if medB < medA else "maior"
    mA = float(np.mean([RA[(k, PM)] for k in ks])); mB = float(np.mean([RB[(f, PM)] for f in fracs]))
    inst = ("sua instabilidade cresce com o número de nós, " if corr > 0.5 else "")
    equiv = ("permaneceram estáveis e equivalentes entre si" if spread <= 0.15 else f"tiveram diferenças de até {_pct(spread)} entre si")
    motivo = (", pois no B os ocultados costumam ter vizinhos próximos" if medB < medA else "")
    p3 = (f"Conclusão: o polinômio global foi pior que o P1 {quant} {len(casos)} casos; {inst}os métodos locais de grau 1 a 3 {equiv}. "
          f"Para o P1, o RMSE médio foi {cmp_} no Cenário B ({_n(medB)} MWmed, mediana dos sorteios) que no A ({_n(medA)} MWmed){motivo}; "
          f"para o Pm, os valores foram {format(mB, '.3g').replace('.', ',')} (B) e {format(mA, '.3g').replace('.', ',')} (A) MWmed. " +
          f"Quanto ao passo k = 7, a degradação em relação a k = 3 foi {sev} e o RMSE dos métodos locais ficou em torno de {_pct(razao)} do desvio-padrão da série. "
          "Limitação: um único recorte de 60 dias; repetir com outros valores de --inicio aumenta a confiança nas conclusões.")
    return p1, p2, p3


def montar_relatorio(df, t, y, res, val, figs, fonte, pasta, integrantes="[Nome 1] e [Nome 2]"):
    A = pd.DataFrame(res["A"]); Bm = pd.DataFrame(res["B_mc"])
    ini, fim = df["din_instante"].iloc[0].date(), df["din_instante"].iloc[-1].date()
    sintetico = "SINTÉTICO" in fonte
    acf = res["acf"]; lag_max = int(np.argmax(acf)) + 1

    doc = Document()
    s = doc.sections[0]
    s.left_margin = s.right_margin = Cm(1.6); s.top_margin = s.bottom_margin = Cm(1.4)
    doc.styles["Normal"].font.name = "Calibri"; doc.styles["Normal"].font.size = Pt(9.5)

    _p(doc, "Interpolação de Lagrange na reconstrução da curva de carga do Nordeste (ONS)", True, 13, centro=True, espaco=1)
    _p(doc, f"Métodos Numéricos — UNICAP — Prof. Robson Lins — Integrantes: {integrantes}", tam=9, centro=True, espaco=4)
    if sintetico:
        _p(doc, "ATENÇÃO: este arquivo foi gerado com dados SINTÉTICOS (teste do pipeline). Rode sem --sintetico para obter o relatório com dados reais do ONS.", True, 9, centro=True)

    _h(doc, "1. Dados e objetivo")
    _p(doc, f"Série diária de carga de energia verificada (val_cargaenergiamwmed, MWmed) do subsistema Nordeste (id_subsistema = 'NE'), "
            f"obtida em tempo de execução pela API CKAN do ONS (conjunto carga-energia). Recorte contínuo de N = {len(t)} dias, de {ini} a {fim}, "
            f"com t = 0, 1, …, {len(t)-1}; média {y.mean():.0f} MWmed, mínimo {y.min():.0f} e máximo {y.max():.0f}. "
            "Objetivo: reconstruir valores ocultados com polinômios de Lagrange global (Pm) e locais (P1, P2, P3) e comparar o erro.")

    _h(doc, "2. Formulação matemática")
    _p(doc, "Dados n+1 nós distintos (tᵢ, yᵢ), i = 0,…,n, o polinômio base de Lagrange é  Lᵢ(t) = ∏ⱼ≠ᵢ (t − tⱼ)/(tᵢ − tⱼ),  com Lᵢ(tⱼ) = δᵢⱼ. "
            "O interpolador é  Pₙ(t) = Σᵢ yᵢ·Lᵢ(t),  único em grau ≤ n, sem resolver o sistema de Vandermonde. "
            "Para f ∈ Cⁿ⁺¹, o erro de truncamento é  f(t) − Pₙ(t) = f⁽ⁿ⁺¹⁾(ξ)/(n+1)! · ∏ᵢ(t − tᵢ),  ξ ∈ (min tᵢ, max tᵢ). "
            "Com nós equidistantes de passo h, |f − Pₙ| ≤ Mₙ₊₁ hⁿ⁺¹ / (4(n+1)) em [t₀, tₙ]; em particular, para P1, |e| ≤ M₂h²/8. "
            "Em grau alto o termo ∏(t − tᵢ) e as derivadas Mₙ₊₁ podem crescer, e o ajuste oscila nas extremidades (fenômeno de Runge). "
            "Numericamente, o erro nos dados é amplificado pela constante de Lebesgue Λₙ = maxₜ Σᵢ|Lᵢ(t)|, que para nós equidistantes cresce como ~2ⁿ⁺¹/(e·n·ln n); "
            "como os Lᵢ têm sinais alternados e grandes, também há cancelamento catastrófico em ponto flutuante.")
    _p(doc, "Métodos: Pm = polinômio único de grau m = (nº de nós) − 1; P1 = grau 1 entre nós adjacentes; P2 e P3 = graus 2 e 3 sobre os 3 ou 4 nós consecutivos "
            "mais próximos (centrados) de cada instante ocultado. Métricas nos M pontos ocultados: MAE = (1/M)Σ|yⱼ − P(tⱼ)|, RMSE = √[(1/M)Σ(yⱼ − P(tⱼ))²], "
            "MAPE = (100/M)Σ|(yⱼ − P(tⱼ))/yⱼ|. O núcleo (Lᵢ e Pₙ) foi implementado explicitamente; scipy.interpolate.lagrange e numpy.interp foram usados só na validação cruzada "
            f"(diferenças máximas: " + "; ".join(f"{k}: {v:.1e}" for k, v in val.items()) + ").")

    _h(doc, "3. Cenários e resultados")
    _p(doc, "Cenário A: nós a cada k ∈ {3, 5, 7} dias (t = 0, k, 2k, …); validação nos pontos ocultados dentro de [t₀, último nó] (sem extrapolação). "
            "Cenário B: remoção aleatória de 20% e 40% dos 58 registros intermediários (primeiro e último mantidos); a figura mostra um sorteio (semente 42) "
            f"e a tabela resume {int(Bm.n_mc.iloc[0])} sorteios, para que a comparação não dependa de uma única amostra.")
    doc.add_picture(figs["A"], width=Cm(17.6)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _p(doc, "Figura 1 — Cenário A: série real, nós, ocultados e reconstruções (eixo vertical truncado; o Pm excede a faixa mostrada onde oscila).", italico=True, tam=8, centro=True)

    linhas = [[r.k, r.metodo + (f" (grau {r.grau_global})" if r.metodo.startswith("Pm") else ""), r.M, _g(r.MAE), _g(r.RMSE), _g(r.MAPE)] for r in A.itertuples()]
    _p(doc, "Tabela 1 — Cenário A (MAE e RMSE em MWmed; MAPE em %).", italico=True, tam=8, centro=True, espaco=1)
    _tabela(doc, ["k", "Método", "M", "MAE", "RMSE", "MAPE (%)"], linhas)

    doc.add_picture(figs["B"], width=Cm(17.6)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _p(doc, "Figura 2 — Cenário B (um sorteio representativo).", italico=True, tam=8, centro=True)
    linhas = [[f"{round(r.frac*100)}%", r.metodo + (f" (grau {r.n_nos-1})" if r.metodo.startswith("Pm") else ""),
               _g(r.MAE_med), _g(r.RMSE_med), f"{_g(r.RMSE)} ± {_g(r.RMSE_dp)}", _g(r.MAPE_med)] for r in Bm.itertuples()]
    _p(doc, "Tabela 2 — Cenário B: mediana dos sorteios para MAE, RMSE e MAPE; última coluna de RMSE: média ± desvio-padrão (no Pm, poucos sorteios explodem numericamente e dominam a média).", italico=True, tam=8, centro=True, espaco=1)
    _tabela(doc, ["Removidos", "Método", "MAE (med.)", "RMSE (med.)", "RMSE média ± dp", "MAPE (med., %)"], linhas)

    doc.add_picture(figs["E"], width=Cm(17.6)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _p(doc, f"Figura 3 — (esq.) RMSE × passo k; (centro) RMSE do Pm e constante de Lebesgue × grau; (dir.) autocorrelação da série sem tendência "
            f"(7 dias em vermelho; maior valor na defasagem de {lag_max} dia{'s' if lag_max > 1 else ''}).", italico=True, tam=8, centro=True)

    _h(doc, "4. Análise crítica")
    p1, p2, p3 = _texto_analise(df, t, y, res, A, Bm)
    _p(doc, p1); _p(doc, p2); _p(doc, p3)
    caminho = os.path.join(pasta, "relatorio_lagrange.docx")
    doc.save(caminho)
    return caminho
