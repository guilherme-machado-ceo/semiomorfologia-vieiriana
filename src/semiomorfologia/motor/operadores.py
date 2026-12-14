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

from .contract_segmentado import contract_segmentado  # noqa: F401  (API pública)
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


def _permutacao_explicita(n: int, ordem: object) -> List[int]:
    if isinstance(ordem, (str, bytes)):
        raise ErroOperador("ordem deve ser uma sequência de índices inteiros")
    perm = [_indice(i) for i in ordem]  # type: ignore[union-attr]
    if sorted(perm) != list(range(n)):
        raise ErroOperador("ordem não é uma permutação dos índices do conjunto")
    return perm


def _permutacao(insts: List[str], ordem: Ordem) -> Tuple[List[int], str]:
    n = len(insts)
    if ordem is None:
        return list(range(n)), "ordem_de_geracao"
    if callable(ordem):
        return sorted(range(n), key=lambda i: ordem(insts[i])), "chave"
    return _permutacao_explicita(n, ordem), "permutacao_explicita"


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


# --- ABSTRACT --------------------------------------------------------------------

def _avaliar_restricao(rho: Restricao, expressao: str) -> bool:
    ok = rho(expressao)
    if not isinstance(ok, bool):
        raise ErroOperador("restrição de 𝒫 deve devolver bool")
    return ok


def _aceita(expressao: str, P: Sequence[Restricao]) -> bool:
    """Aceita se nenhuma ρ ∈ 𝒫 for violada; para na primeira violação."""
    return all(_avaliar_restricao(rho, expressao) for rho in P)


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
    realizadas = r.identificado and bool(abst)
    if not realizadas or None in abst:
        return False
    return len({" ".join(chaves(a, politica.normalizacao)) for a in abst}) == 1
