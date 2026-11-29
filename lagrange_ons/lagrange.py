"""
Núcleo numérico — Interpolação de Lagrange (implementação explícita).

Li(t) = prod_{j!=i} (t - t_j) / (t_i - t_j)        (polinômios base)
Pn(t) = sum_i y_i * Li(t)                           (polinômio interpolador)

Nenhuma função pronta de interpolação é usada aqui. scipy/numpy.interp só
aparecem em `validacao.py`, para validação cruzada.
"""
from typing import Callable, Dict
import numpy as np


def base_lagrange(i: int, t: float, nos: np.ndarray) -> float:
    """Polinômio base Li(t) para os nós `nos` (produtório explícito)."""
    ti = nos[i]
    L = 1.0
    for j, tj in enumerate(nos):
        if j != i:
            L *= (t - tj) / (ti - tj)
    return L


def lagrange_eval(t: float, nos: np.ndarray, valores: np.ndarray) -> float:
    """Pn(t) = sum_i y_i Li(t)  (grau = len(nos) - 1)."""
    return sum(valores[i] * base_lagrange(i, t, nos) for i in range(len(nos)))


def lagrange_global(alvos: np.ndarray, nos: np.ndarray, valores: np.ndarray) -> np.ndarray:
    """Pm: um único polinômio de grau m = len(nos)-1 por todos os nós."""
    return np.array([lagrange_eval(t, nos, valores) for t in alvos])


def _janela_local(t: float, nos: np.ndarray, grau: int) -> slice:
    """
    Escolhe grau+1 nós consecutivos que englobam o intervalo [x_a, x_{a+1}]
    contendo t e cujo centro é o mais próximo de t (janela centrada em t;
    nas bordas a janela é deslocada para dentro do domínio).
    """
    n = len(nos)
    m = grau + 1
    if m > n:
        raise ValueError("Nós insuficientes para o grau pedido.")
    a = int(np.clip(np.searchsorted(nos, t, side="right") - 1, 0, n - 2))
    inicios = [s for s in range(0, n - m + 1) if s <= a and s + m - 1 >= a + 1]
    s = min(inicios, key=lambda s: abs(t - nos[s:s + m].mean()))
    return slice(s, s + m)


def lagrange_local(alvos: np.ndarray, nos: np.ndarray, valores: np.ndarray, grau: int) -> np.ndarray:
    """P1/P2/P3: polinômio de Lagrange de grau `grau` sobre nós vizinhos de cada alvo."""
    saida = np.empty(len(alvos))
    for k, t in enumerate(alvos):
        w = _janela_local(t, nos, grau)
        saida[k] = lagrange_eval(t, nos[w], valores[w])
    return saida


METODOS: Dict[str, Callable] = {
    "Pm (global)": lambda a, x, y: lagrange_global(a, x, y),
    "P1": lambda a, x, y: lagrange_local(a, x, y, 1),
    "P2": lambda a, x, y: lagrange_local(a, x, y, 2),
    "P3": lambda a, x, y: lagrange_local(a, x, y, 3),
}


def metricas(y_real: np.ndarray, y_prev: np.ndarray) -> Dict[str, float]:
    """MAE, RMSE e MAPE (%) nos pontos ocultados."""
    e = y_real - y_prev
    return {
        "MAE": float(np.mean(np.abs(e))),
        "RMSE": float(np.sqrt(np.mean(e ** 2))),
        "MAPE": float(100.0 * np.mean(np.abs(e / y_real))),
    }
