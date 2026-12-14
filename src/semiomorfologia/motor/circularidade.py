"""
Composição dos operadores e circularidade (SPEC §5).

Separa quatro noções (REV-11):

* recuperação em um ciclo: CONTRACT(SERIALIZE(EXPAND(G))) comparado a G;
* circularidade iterativa: Gₖ₊₁ = CONTRACT(SERIALIZE(EXPAND(Gₖ)));
* desfecho iterativo: ``ponto_fixo_em_G``, ``ponto_fixo_distinto``,
  ``nao_convergiu`` ou ``falha_de_identificacao``;
* garantia: a recuperação exata só é *garantida* quando vale a condição
  suficiente A (SPEC §5.3). Fora dela o resultado é apenas observado.

Lemas 1 e 2 (SPEC §5.2) são condições necessárias diagnosticadas por
:func:`diagnosticar_identificacao`.
"""
from __future__ import annotations

import numbers
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from .identificacao import chaves
from .operadores import contract, expand, serialize
from .tipos_operadores import PADRAO, ErroOperador, Politica, ResultadoInvariante

RECUPERACAO_EXATA = "recuperacao_exata"
RECUPERACAO_DISTINTA = "recuperacao_distinta"
FALHA_DE_IDENTIFICACAO = "falha_de_identificacao"
PONTO_FIXO_EM_G = "ponto_fixo_em_G"
PONTO_FIXO_DISTINTO = "ponto_fixo_distinto"
NAO_CONVERGIU = "nao_convergiu"


@dataclass(frozen=True)
class ConfigCircularidade:
    compor: Optional[Callable[[str, str, str], str]] = None
    ordem: object = None
    politica: Politica = PADRAO
    max_iter: int = 3

    def __post_init__(self) -> None:
        inteiro = isinstance(self.max_iter, numbers.Integral) and not isinstance(self.max_iter, bool)
        if not inteiro or self.max_iter < 1:
            raise ErroOperador("max_iter deve ser um inteiro >= 1")


# --- diagnóstico --------------------------------------------------------------

def _sufixo_comum(seqs: List[List[str]]) -> List[str]:
    comum: List[str] = []
    for col in zip(*(reversed(s) for s in seqs)):
        if len(set(col)) != 1:
            break
        comum.append(col[0])
    return list(reversed(comum))


def _prefixo_comum(seqs: List[List[str]]) -> List[str]:
    comum: List[str] = []
    for col in zip(*seqs):
        if len(set(col)) != 1:
            break
        comum.append(col[0])
    return comum


def _proprio(comum: List[str], seqs: List[List[str]]) -> bool:
    return bool(comum) and all(len(s) > len(comum) for s in seqs)


def _algum_vazio(G: str, pares: Sequence[Tuple[str, str]], normalizacao: str) -> bool:
    partes = [G] + [x for par in pares for x in par]
    return not all(chaves(x, normalizacao) for x in partes)


def _disjuntos_dois_a_dois(conjuntos: List[set]) -> bool:
    return all(not (a & b) for i, a in enumerate(conjuntos) for b in conjuntos[i + 1:])


def condicao_suficiente_A(G: str, pares: Sequence[Tuple[str, str]],
                          normalizacao: str = "exata") -> bool:
    """Condição suficiente A: cada token de Sᵢ e Cᵢ ocorre só na instância i
    e nenhum ocorre em G; G e todos os Sᵢ, Cᵢ são não vazios; n >= 2."""
    if len(pares) < 2 or _algum_vazio(G, pares, normalizacao):
        return False
    conjuntos = [set(chaves(s, normalizacao)) | set(chaves(c, normalizacao)) for s, c in pares]
    return _disjuntos_dois_a_dois(conjuntos + [set(chaves(G, normalizacao))])


def diagnosticar_identificacao(G: str, pares: Sequence[Tuple[str, str]],
                               normalizacao: str = "exata") -> dict:
    """Hipóteses de domínio, Lemas 1–2 (condições necessárias) e condição A."""
    Politica(normalizacao)  # valida
    S = [chaves(s, normalizacao) for s, _ in pares]
    C = [chaves(c, normalizacao) for _, c in pares]
    s_variam = len({tuple(s) for s in S}) > 1
    suf, pre = _sufixo_comum(S), _prefixo_comum(C)
    return {
        "S_variam": s_variam,
        "S_ou_C_vazio": not all(S) or not all(C),
        "pares_repetidos": len(set(pares)) < len(pares),
        "sufixo_comum_S": " ".join(suf),
        "prefixo_comum_C": " ".join(pre),
        "obstrucao_lema1": s_variam and _proprio(suf, S),
        "obstrucao_lema2": s_variam and _proprio(pre, C),
        "condicao_suficiente_A": condicao_suficiente_A(G, pares, normalizacao),
    }


# --- composição ---------------------------------------------------------------

def _mesma_cadeia(a: Optional[str], b: Optional[str]) -> bool:
    return a is not None and b is not None and a.split() == b.split()


def recuperar_um_ciclo(G: str, pares: Sequence[Tuple[str, str]],
                       config: ConfigCircularidade = ConfigCircularidade()
                       ) -> ResultadoInvariante:
    """CONTRACT(SERIALIZE(EXPAND(G))); CONTRACT recebe só as superfícies."""
    return contract(serialize(expand(G, pares, config.compor), config.ordem), config.politica)


def _classificar_recuperacao(r: ResultadoInvariante, G: str) -> str:
    if not r.identificado:
        return FALHA_DE_IDENTIFICACAO
    return RECUPERACAO_EXATA if _mesma_cadeia(r.G, G) else RECUPERACAO_DISTINTA


def _estado_do_ciclo(r: ResultadoInvariante, g_entrada: str, G: str) -> Optional[str]:
    """Desfecho terminal do ciclo, ou None se a iteração deve continuar."""
    if not r.identificado:
        return FALHA_DE_IDENTIFICACAO
    if not _mesma_cadeia(r.G, g_entrada):
        return None
    return PONTO_FIXO_EM_G if _mesma_cadeia(r.G, G) else PONTO_FIXO_DISTINTO


@dataclass(frozen=True)
class ResultadoCircularidade:
    G_inicial: str
    iteracoes: Tuple[ResultadoInvariante, ...]
    recuperacao: str   # um ciclo: recuperacao_exata | recuperacao_distinta | falha_de_identificacao
    estado: str        # iterativo: ponto_fixo_em_G | ponto_fixo_distinto | nao_convergiu | falha_...
    garantia_exata: bool  # condição suficiente A vale: recuperação exata garantida
    diagnostico: dict

    @property
    def exata(self) -> bool:
        return self.recuperacao == RECUPERACAO_EXATA


def circularidade(G: str, pares: Sequence[Tuple[str, str]],
                  config: ConfigCircularidade = ConfigCircularidade()) -> ResultadoCircularidade:
    """Itera G -> EXPAND -> SERIALIZE -> CONTRACT (Proposição 8), no máximo
    ``config.max_iter`` vezes; para em ponto fixo ou falha de identificação."""
    iters: List[ResultadoInvariante] = []
    g, estado = G, None
    while estado is None and len(iters) < config.max_iter:
        r = recuperar_um_ciclo(g, pares, config)
        iters.append(r)
        estado = _estado_do_ciclo(r, g, G)
        g = r.G
    diag = diagnosticar_identificacao(G, pares, config.politica.normalizacao)
    return ResultadoCircularidade(G, tuple(iters), _classificar_recuperacao(iters[0], G),
                                  estado or NAO_CONVERGIU, diag["condicao_suficiente_A"], diag)
