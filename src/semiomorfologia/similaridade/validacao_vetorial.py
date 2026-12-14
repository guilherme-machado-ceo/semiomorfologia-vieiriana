"""
Validação de entradas dos componentes estatísticos experimentais (SPEC §6).

Entradas malformadas (tipo, forma, cardinalidade, valores não finitos,
espaços incompatíveis) são erros (``ValueError``). Condições dos dados que
impedem a medição (vetor nulo, centróide degenerado) são tratadas pelos
chamadores como evidência insuficiente, não como erro.
"""
from typing import List, Optional, Sequence

import numpy as np


def validar_cadeias(valores: object, nome: str) -> List[str]:
    """Exige uma sequência (não uma cadeia isolada) de cadeias."""
    if isinstance(valores, (str, bytes)):
        raise ValueError(f"{nome} deve ser uma sequência de cadeias, não uma cadeia")
    lista = list(valores)  # type: ignore[call-overload]
    if any(not isinstance(v, str) for v in lista):
        raise ValueError(f"{nome} deve conter apenas cadeias")
    return lista


def _como_matriz(embeddings: object) -> np.ndarray:
    try:
        return np.asarray(embeddings, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("embeddings deve ser uma matriz numérica") from exc


def validar_matriz(embeddings: object, n: int) -> np.ndarray:
    """Matriz (n, d) de valores finitos, com d >= 1."""
    matriz = _como_matriz(embeddings)
    _validar_forma(matriz, n)
    if not np.all(np.isfinite(matriz)):
        raise ValueError("embeddings contém valores não finitos")
    return matriz


def _validar_forma(matriz: np.ndarray, n: int) -> None:
    if matriz.ndim != 2:
        raise ValueError(f"embeddings deve ter 2 dimensões; recebido {matriz.ndim}")
    if matriz.shape[0] != n:
        raise ValueError(f"embeddings tem {matriz.shape[0]} linhas para {n} instâncias")
    if matriz.shape[1] < 1:
        raise ValueError("embeddings deve ter dimensão >= 1")


def validar_vetor(vetor: Optional[Sequence[float]], dim: int) -> Optional[np.ndarray]:
    """Vetor finito de dimensão ``dim`` (espaço compatível) ou None."""
    if vetor is None:
        return None
    v = np.asarray(vetor, dtype=float)
    if v.ndim != 1 or v.shape[0] != dim:
        raise ValueError(f"vetor de dimensão {v.shape} incompatível com o espaço (d = {dim})")
    if not np.all(np.isfinite(v)):
        raise ValueError("vetor contém valores não finitos")
    return v


def tem_norma_nula(matriz: np.ndarray, tol: float = 1e-12) -> bool:
    return bool(np.any(np.linalg.norm(matriz, axis=1) <= tol))


def centroide_degenerado(matriz: np.ndarray, tol: float = 1e-12) -> bool:
    return bool(np.linalg.norm(np.mean(matriz, axis=0)) <= tol)
