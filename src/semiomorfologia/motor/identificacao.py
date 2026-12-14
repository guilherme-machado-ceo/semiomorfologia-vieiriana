"""
Identificação de G em cadeias não segmentadas (SPEC §3).

Σ = cadeias de tokens separados por espaço; ⊗ = concatenação de tokens.
Um fator comum f é *elegível* como G quando, em toda instância, há uma
ocorrência de f com prefixo e sufixo não vazios (Def. 4) e, sob a leitura
estrita da Def. 2, os prefixos induzidos não são todos iguais. Os
*candidatos* são os elegíveis maximais (Def. 1). O conjunto de candidatos é
função do conjunto das instâncias, não da ordem (SPEC §3.3).
"""
from __future__ import annotations

import string
from typing import List, Optional, Sequence, Tuple

from .tipos_operadores import (
    AMBIGUO,
    IDENTIFICADO,
    NAO_IDENTIFICAVEL,
    SEM_INVARIANTE,
    Decomposicao,
    ErroOperador,
    Politica,
    ResultadoInvariante,
)

_PONTUACAO = string.punctuation + "«»“”‘’…—–¿¡"
Fator = Tuple[str, ...]


# --- validação e tokenização ---------------------------------------------------

def validar_textos(valores: object, nome: str = "instancias") -> List[str]:
    """Exige uma sequência (não uma cadeia isolada) de cadeias (SPEC §2.2)."""
    if isinstance(valores, (str, bytes)):
        raise ErroOperador(f"{nome} deve ser uma sequência de cadeias, não uma cadeia")
    try:
        lista = list(valores)  # type: ignore[call-overload]
    except TypeError as exc:
        raise ErroOperador(f"{nome} deve ser uma sequência de cadeias") from exc
    tipos_invalidos = [type(e).__name__ for e in lista if not isinstance(e, str)]
    if tipos_invalidos:
        raise ErroOperador(f"{nome} contém {tipos_invalidos[0]}; esperadas cadeias")
    return lista


def _chave(token: str, normalizacao: str) -> str:
    if normalizacao == "casefold":
        return token.strip(_PONTUACAO).casefold()
    return token


def tokens(texto: str, normalizacao: str) -> Tuple[List[str], List[str]]:
    """Tokens de superfície e chaves de comparação, alinhados."""
    pares = [(t, _chave(t, normalizacao)) for t in texto.split()]
    pares = [(t, k) for t, k in pares if k]
    return [t for t, _ in pares], [k for _, k in pares]


def chaves(texto: str, normalizacao: str) -> List[str]:
    return tokens(texto, normalizacao)[1]


# --- fatores e elegibilidade ---------------------------------------------------

def ocorrencias(seq: Sequence[str], fator: Fator) -> List[int]:
    m = len(fator)
    return [p for p in range(len(seq) - m + 1) if tuple(seq[p:p + m]) == fator]


def ocorrencias_internas(seq: Sequence[str], fator: Fator) -> List[int]:
    m, n = len(fator), len(seq)
    return [p for p in ocorrencias(seq, fator) if 0 < p and p + m < n]


def _prefixo_unico(seq: Sequence[str], fator: Fator) -> Tuple[bool, Optional[Fator]]:
    """(tem ocorrência interna, prefixo se a ocorrência interna é única)."""
    pos = ocorrencias_internas(seq, fator)
    if not pos:
        return False, None
    return True, (tuple(seq[:pos[0]]) if len(pos) == 1 else None)


def elegivel(seqs: Sequence[Sequence[str]], fator: Fator, exigir_variacao_S: bool) -> bool:
    achados = [_prefixo_unico(seq, fator) for seq in seqs]
    if not all(tem for tem, _ in achados):
        return False
    prefixos = [p for _, p in achados]
    # Def. 2: com ocorrência múltipla em alguma instância há prefixos distintos possíveis.
    return not exigir_variacao_S or None in prefixos or len(set(prefixos)) > 1


def _contem_fator(maior: Fator, menor: Fator) -> bool:
    m = len(menor)
    return any(maior[i:i + m] == menor for i in range(len(maior) - m + 1))


def _fatores(seq: Sequence[str]) -> set:
    return {tuple(seq[i:j]) for i in range(len(seq)) for j in range(i + 1, len(seq) + 1)}


def candidatos(seqs: Sequence[Sequence[str]], exigir_variacao_S: bool = True) -> List[Fator]:
    """Elegíveis maximais, em ordem lexicográfica (independente da ordem das instâncias)."""
    base = min(seqs, key=len)  # todo fator comum é fator de qualquer instância
    elegiveis = [f for f in _fatores(base) if elegivel(seqs, f, exigir_variacao_S)]
    return sorted(f for f in elegiveis
                  if not any(len(g) > len(f) and _contem_fator(g, f) for g in elegiveis))


def _afastamento_medial(seqs: Sequence[Sequence[str]], fator: Fator) -> float:
    def afastamento(seq: Sequence[str]) -> float:
        centro = (len(seq) - 1) / 2.0
        return min(abs(p + (len(fator) - 1) / 2.0 - centro)
                   for p in ocorrencias_internas(seq, fator))
    return sum(afastamento(s) for s in seqs) / len(seqs)


def desempate_medial(seqs: Sequence[Sequence[str]], cands: List[Fator]) -> Optional[Fator]:
    """Critério declarado: menor afastamento médio do centro; empate permanece ambíguo."""
    escores = sorted((_afastamento_medial(seqs, f), f) for f in cands)
    if len(escores) > 1 and abs(escores[0][0] - escores[1][0]) < 1e-12:
        return None
    return escores[0][1]


def decompor(texto: str, fator: Fator, normalizacao: str) -> Decomposicao:
    sup, chv = tokens(texto, normalizacao)
    pos = ocorrencias_internas(chv, fator)
    if not pos:
        return Decomposicao("ausente")
    if len(pos) > 1:
        return Decomposicao("multipla", ocorrencias=len(pos))
    p, m = pos[0], len(fator)
    return Decomposicao("unica", " ".join(sup[:p]), " ".join(sup[p:p + m]),
                        " ".join(sup[p + m:]), 1)


# --- identificação -------------------------------------------------------------

def _pre_condicoes(seqs: List[List[str]]) -> Optional[Tuple[str, str]]:
    """Estado e motivo quando a entrada não admite identificação (Prop. 3)."""
    if len(seqs) < 2:
        return NAO_IDENTIFICAVEL, "menos de duas instâncias (Proposição 3)"
    if any(not s for s in seqs):
        return SEM_INVARIANTE, "instância sem tokens"
    if len({tuple(s) for s in seqs}) == 1:
        return NAO_IDENTIFICAVEL, "instâncias idênticas (Proposição 3)"
    return None


def _motivo_sem_candidatos(seqs: List[List[str]], exigir_variacao_S: bool) -> str:
    if exigir_variacao_S and candidatos(seqs, False):
        return ("há fatores comuns internos, mas todos induzem Sᵢ constantes "
                "(Definição 2); ver exigir_variacao_S")
    return "nenhum fator comum elegível como G"


def _escolher(seqs: List[List[str]], cands: List[Fator], criterio: Optional[str]
              ) -> Tuple[Optional[Fator], Optional[str]]:
    """Candidato único, ou o desempate declarado; (None, None) se ambíguo."""
    if len(cands) == 1:
        return cands[0], None
    if criterio != "medial":
        return None, None
    escolhido = desempate_medial(seqs, cands)
    return escolhido, ("medial" if escolhido is not None else None)


def identificar(instancias: object, politica: Politica) -> ResultadoInvariante:
    insts = validar_textos(instancias)
    n, norm = len(insts), politica.normalizacao

    def resultado(estado, g=None, cands=(), motivo="", decs=(), crit=None):
        return ResultadoInvariante(estado, g, tuple(cands), motivo, n, norm, tuple(decs), crit)

    seqs = [chaves(e, norm) for e in insts]
    falha = _pre_condicoes(seqs)
    if falha:
        return resultado(falha[0], motivo=falha[1])
    cands = candidatos(seqs, politica.exigir_variacao_S)
    if not cands:
        return resultado(SEM_INVARIANTE,
                         motivo=_motivo_sem_candidatos(seqs, politica.exigir_variacao_S))
    textos = [" ".join(c) for c in cands]
    escolhido, crit = _escolher(seqs, cands, politica.criterio)
    if escolhido is None:
        return resultado(AMBIGUO, cands=textos,
                         motivo=f"{len(cands)} candidatos maximais; a Definição 1 exige G único")
    decs = [decompor(e, escolhido, norm) for e in insts]
    motivo = "candidato maximal único" if crit is None else "desempate pelo critério declarado"
    return resultado(IDENTIFICADO, " ".join(escolhido), textos, motivo, decs, crit)
