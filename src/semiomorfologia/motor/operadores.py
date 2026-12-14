"""
Operadores formais do PANVIEIRA sobre um sistema textual Σ.

Referência normativa: ``docs/specifications/PANV-CORE-SPEC-v1.0.md``.
Fundamentação: preprint PANVIEIRA (Zenodo, DOI 10.5281/zenodo.20367826,
§3.3-3.4) e ``docs/TEORIA.md`` §2.1. Σ é o conjunto das cadeias de tokens
separados por espaço e ⊗ é a concatenação de tokens (Definição 4).

    EXPAND(G, {(Sᵢ, Cᵢ)}) -> {Sᵢ ⊗ G ⊗ Cᵢ}       conjunto de instâncias
    SERIALIZE({eᵢ})        -> [e₁, ..., eₙ]        projeção do conjunto numa sequência
    CONTRACT([e₁, ..., eₙ]) -> G                   redução da série ao genérico,
                                                   preservando (Sᵢ, Cᵢ) como metadados
    ABSTRACT(E)            -> G                    extração do invariante de expressões,
                                                   sob as restrições de 𝒫

CONTRACT textual (``contract_texto``) *infere* G e os papéis a partir das
cadeias (ver :mod:`semiomorfologia.motor.identificacao`). CONTRACT
segmentado (``contract_segmentado``) *reduz* estruturas cujos papéis já são
conhecidos; não é descoberta independente de G. As duas operações aplicam as
mesmas condições de identificação (Defs. 2 e 4, Prop. 3). A composição e a
circularidade estão em :mod:`semiomorfologia.motor.circularidade`.
"""
from __future__ import annotations

import numbers
from typing import Callable, Iterable, List, Optional, Sequence, Tuple, Union

from .identificacao import chaves, identificar, validar_textos
from .tipos_operadores import (  # noqa: F401  (reexportados como API pública)
    AMBIGUO,
    ESTADOS,
    IDENTIFICADO,
    INFERENCIA_TEXTUAL,
    NAO_IDENTIFICAVEL,
    NORMALIZACOES,
    PADRAO,
    REDUCAO_SEGMENTADA,
    SEM_INVARIANTE,
    ConjuntoExpandido,
    Decomposicao,
    ErroOperador,
    InstanciaSegmentada,
    InvarianteAmbiguo,
    InvarianteNaoIdentificado,
    Politica,
    Restricao,
    ResultadoAbstract,
    ResultadoInvariante,
    Serie,
)

Compor = Callable[[str, str, str], str]
Ordem = Union[None, Sequence[int], Callable[[str], object]]


def _compor_justaposicao(s: str, g: str, c: str) -> str:
    return f"{s} {g} {c}"


# --- EXPAND ----------------------------------------------------------------------

def _e_par_de_cadeias(par: object) -> bool:
    if not isinstance(par, tuple) or len(par) != 2:
        return False
    return all(isinstance(x, str) for x in par)


def _validar_par(par: object) -> Tuple[str, str]:
    if not _e_par_de_cadeias(par):
        raise ErroOperador(f"par inválido: {par!r}")
    if not all(x.strip() for x in par):  # type: ignore[union-attr]
        raise ErroOperador("Sᵢ e Cᵢ devem ser não vazios (Definição 4)")
    return par  # type: ignore[return-value]


def _validar_G(G: object) -> str:
    if not isinstance(G, str) or not G.strip():
        raise ErroOperador("G deve ser uma cadeia não vazia (Definição 1)")
    return G


def _validar_pares_expand(pares: object) -> List[Tuple[str, str]]:
    if isinstance(pares, (str, bytes)):
        raise ErroOperador("pares deve ser uma sequência de pares (Sᵢ, Cᵢ)")
    validos = [_validar_par(par) for par in pares]  # type: ignore[union-attr]
    if not validos:
        raise ErroOperador("EXPAND requer ao menos um par (Sᵢ, Cᵢ)")
    return validos


def _compor_validado(compor: Compor, s: str, G: str, c: str) -> str:
    e = compor(s, G, c)
    if not isinstance(e, str):
        raise TypeError(f"EXPAND retornou {type(e).__name__}; esperada uma string")
    return e


def expand(G: str, pares: Iterable[Tuple[str, str]],
           compor: Optional[Compor] = None) -> ConjuntoExpandido:
    """EXPAND: compõe G com cada par (Sᵢ, Cᵢ) (SPEC §4.1).

    Domínio: G, Sᵢ e Cᵢ cadeias não vazias (Defs. 1 e 4). Pares repetidos
    são preservados; a Prop. 3 é verificada por CONTRACT, não por EXPAND.
    """
    G = _validar_G(G)
    validos = _validar_pares_expand(pares)
    compor = compor or _compor_justaposicao
    segs = tuple(InstanciaSegmentada(s, G, c) for s, c in validos)
    sups = tuple(_compor_validado(compor, s, G, c) for s, c in validos)
    return ConjuntoExpandido(G, segs, sups)


# --- SERIALIZE -------------------------------------------------------------------

def _indice(valor: object) -> int:
    if isinstance(valor, bool) or not isinstance(valor, numbers.Integral):
        raise ErroOperador(f"índice inválido em ordem: {valor!r} (esperado inteiro)")
    return int(valor)


def _permutacao(insts: List[str], ordem: Ordem) -> Tuple[List[int], str]:
    n = len(insts)
    if ordem is None:
        return list(range(n)), "ordem_de_geracao"
    if callable(ordem):
        return sorted(range(n), key=lambda i: ordem(insts[i])), "chave"
    if isinstance(ordem, (str, bytes)):
        raise ErroOperador("ordem deve ser uma sequência de índices inteiros")
    perm = [_indice(i) for i in ordem]
    if sorted(perm) != list(range(n)):
        raise ErroOperador("ordem não é uma permutação dos índices do conjunto")
    return perm, "permutacao_explicita"


def serialize(conjunto: Union[ConjuntoExpandido, Sequence[str]], ordem: Ordem = None) -> Serie:
    """SERIALIZE: projeta o conjunto paralelo numa sequência linear (SPEC §4.2).

    Sem ``ordem``, usa a ordem de geração, como a implementação de referência
    do preprint (``serializar=list``). ``ordem`` pode ser uma permutação
    explícita de índices inteiros (sem coerção) ou uma chave de ordenação
    estável. A projeção é uma bijeção reversível por :meth:`Serie.restaurar`.
    """
    if isinstance(conjunto, ConjuntoExpandido):
        insts, segs = list(conjunto.superficies), list(conjunto.segmentadas)
    else:
        insts, segs = validar_textos(conjunto, "conjunto"), None
    perm, criterio = _permutacao(insts, ordem)
    return Serie(tuple(insts[i] for i in perm), tuple(perm), criterio,
                 tuple(segs[i] for i in perm) if segs is not None else None)


# --- CONTRACT --------------------------------------------------------------------

def contract_texto(instancias: Union[Serie, Sequence[str]], normalizacao: str = "exata",
                   criterio: Optional[str] = None, exigir_variacao_S: bool = True
                   ) -> ResultadoInvariante:
    """CONTRACT por inferência sobre cadeias não segmentadas (SPEC §4.3)."""
    if isinstance(instancias, Serie):
        instancias = instancias.instancias
    return identificar(instancias, Politica(normalizacao, criterio, exigir_variacao_S))


def contract(serie: Union[Serie, Sequence[str]], politica: Politica = PADRAO
             ) -> ResultadoInvariante:
    """CONTRACT: reduz a série ao genérico usando apenas as superfícies."""
    if isinstance(serie, Serie):
        serie = serie.instancias
    return identificar(serie, politica)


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
    """CONTRACT por redução de estruturas com papéis conhecidos (SPEC §4.4).

    G é o componente comum às instâncias com G explícito; instâncias com G
    elidido não o contradizem. O resultado tem ``modo = reducao_segmentada``:
    G é fornecido pela segmentação, não descoberto.
    """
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


# --- ABSTRACT --------------------------------------------------------------------

def _aceita(expressao: str, P: Sequence[Restricao]) -> bool:
    for rho in P:
        ok = rho(expressao)
        if not isinstance(ok, bool):
            raise ErroOperador("restrição de 𝒫 deve devolver bool")
        if not ok:
            return False
    return True


def abstract(expressoes: Sequence[str], P: Sequence[Restricao] = (),
             politica: Politica = PADRAO) -> ResultadoAbstract:
    """ABSTRACT: aplica as restrições de 𝒫 e extrai G das expressões aceitas (SPEC §4.5).

    Distingue-se de CONTRACT pelo domínio (expressões arbitrárias, não uma
    série produzida por SERIALIZE), pela filtragem hermenêutica por 𝒫 e pela
    saída por instância: ``abstracoes[i]`` é a realização de G em cada
    expressão aceita, o que permite verificar a Proposição 2.
    """
    exprs = validar_textos(expressoes, "expressoes")
    _validar_P(P)
    aceitas = [i for i, e in enumerate(exprs) if _aceita(e, P)]
    rejeitadas = [i for i in range(len(exprs)) if i not in aceitas]
    r = identificar([exprs[i] for i in aceitas], politica)
    abst = tuple(d.G if d.estado == "unica" else None for d in r.decomposicoes)
    return ResultadoAbstract(r, tuple(aceitas), tuple(rejeitadas), abst,
                             _equivalencia_generica(r, abst, politica))


def _validar_P(P: object) -> None:
    if isinstance(P, (str, bytes)) or not all(callable(rho) for rho in P):  # type: ignore[union-attr]
        raise ErroOperador("𝒫 deve ser uma sequência de restrições chamáveis")


def _equivalencia_generica(r: ResultadoInvariante, abst: Tuple[Optional[str], ...],
                           politica: Politica) -> bool:
    """Proposição 2: todas as realizações de G têm a mesma chave."""
    if not r.identificado or not abst or None in abst:
        return False
    return len({" ".join(chaves(a, politica.normalizacao)) for a in abst}) == 1
