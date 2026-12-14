"""
CONTRACT por redução de estruturas com papéis conhecidos (SPEC §4.4).

G é o componente comum às instâncias com G explícito; instâncias com G
elidido não o contradizem. Aplica as mesmas condições de identificação do
CONTRACT textual (Prop. 3, Def. 4, Def. 2). O resultado tem
``modo = reducao_segmentada``: G é fornecido pela segmentação, não descoberto.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from .identificacao import chaves
from .tipos_operadores import (
    IDENTIFICADO,
    NAO_IDENTIFICAVEL,
    REDUCAO_SEGMENTADA,
    SEM_INVARIANTE,
    Decomposicao,
    ErroOperador,
    InstanciaSegmentada,
    Politica,
    ResultadoInvariante,
)


def _validar_segmentadas(instancias: object) -> List[InstanciaSegmentada]:
    if isinstance(instancias, (str, bytes)):
        raise ErroOperador("esperada uma sequência de InstanciaSegmentada")
    insts = list(instancias)  # type: ignore[call-overload]
    if any(not isinstance(i, InstanciaSegmentada) for i in insts):
        raise ErroOperador("esperadas instâncias InstanciaSegmentada")
    return insts


def _papeis(insts: List[InstanciaSegmentada], politica: Politica) -> List[Tuple[str, str]]:
    return [(" ".join(chaves(i.S, politica.normalizacao)),
             " ".join(chaves(i.C, politica.normalizacao))) for i in insts]


def _condicao_segmentada(insts: List[InstanciaSegmentada], politica: Politica
                         ) -> Optional[Tuple[str, str]]:
    """Mesmas condições do CONTRACT textual: Prop. 3, Def. 4 e Def. 2 (nesta ordem)."""
    papeis = _papeis(insts, politica)
    verificacoes = (
        (lambda: len(insts) < 2,
         NAO_IDENTIFICAVEL, "menos de duas instâncias (Proposição 3)"),
        (lambda: len(set(papeis)) == 1,
         NAO_IDENTIFICAVEL, "instâncias idênticas (Proposição 3)"),
        (lambda: not all(s and c for s, c in papeis),
         SEM_INVARIANTE, "Sᵢ ou Cᵢ vazio (Definição 4)"),
        (lambda: politica.exigir_variacao_S and len({s for s, _ in papeis}) == 1,
         SEM_INVARIANTE, "Sᵢ constantes (Definição 2); ver exigir_variacao_S"),
    )
    return next(((estado, motivo) for falha, estado, motivo in verificacoes if falha()), None)


def contract_segmentado(instancias: Sequence[InstanciaSegmentada],
                        normalizacao: str = "exata", exigir_variacao_S: bool = True
                        ) -> ResultadoInvariante:
    """CONTRACT segmentado; ver docstring do módulo."""
    politica = Politica(normalizacao, None, exigir_variacao_S)
    insts = _validar_segmentadas(instancias)

    def resultado(estado, g=None, cands=(), motivo="", decs=()):
        return ResultadoInvariante(estado, g, tuple(cands), motivo, len(insts), normalizacao,
                                   tuple(decs), None, REDUCAO_SEGMENTADA)

    falha = _condicao_segmentada(insts, politica)
    if falha:
        return resultado(falha[0], motivo=falha[1])
    explicitos = sorted({" ".join(chaves(i.G, normalizacao)) for i in insts
                         if i.G is not None and chaves(i.G, normalizacao)})
    if not explicitos:
        return resultado(NAO_IDENTIFICAVEL, motivo="G elidido em todas as instâncias")
    if len(explicitos) > 1:
        return resultado(SEM_INVARIANTE, cands=explicitos, motivo="Gs explícitos divergentes")
    decs = [Decomposicao("unica", i.S, i.G, i.C, 1) for i in insts]
    return resultado(IDENTIFICADO, explicitos[0], explicitos,
                     "G fornecido pela segmentação (redução, não inferência)", decs)
