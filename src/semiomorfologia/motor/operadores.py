"""
Operadores formais do PANVIEIRA sobre um sistema textual Σ.

Fundamentação: preprint PANVIEIRA (Zenodo, DOI 10.5281/zenodo.20367826,
§3.3-3.4) e ``docs/TEORIA.md`` §2.1. Nesta instanciação, Σ é o conjunto das
cadeias de tokens separados por espaço e ⊗ é a concatenação de tokens
(Definição 4).

    EXPAND(G, {(Sᵢ, Cᵢ)}) -> {Sᵢ ⊗ G ⊗ Cᵢ}       conjunto de instâncias
    SERIALIZE({eᵢ})        -> [e₁, ..., eₙ]        projeção do conjunto numa sequência
    CONTRACT([e₁, ..., eₙ]) -> G                   redução da série ao genérico,
                                                   preservando (Sᵢ, Cᵢ) como metadados
    ABSTRACT(E)            -> G                    extração do invariante de expressões,
                                                   sob as restrições de 𝒫

Identificação de G em texto não segmentado
------------------------------------------
Dadas apenas as cadeias eᵢ, a decomposição eᵢ = Sᵢ ⊗ G ⊗ Cᵢ não é única em
geral. Um fator comum f é *elegível* como G quando, em toda instância, há uma
ocorrência de f com prefixo e sufixo não vazios (Sᵢ e Cᵢ são elementos de Σ,
Definição 4) e os prefixos induzidos não são todos iguais (cada Sᵢ introduz
uma diferença, Definição 2). A última condição pode ser desligada com
``exigir_variacao_S=False``, que adota apenas a leitura da Proposição 3
(as instâncias diferem pelo par (Sᵢ, Cᵢ)); a escolha entre as duas leituras
é uma decisão científica registrada, não um ajuste ao corpus. Os *candidatos*
são os fatores elegíveis
maximais: nenhum fator elegível mais longo os contém (G é a abstração
máxima, Definição 1).

* exatamente um candidato: G identificado;
* mais de um: ``ambiguo``. A Definição 1 exige um G único; quando a entrada
  não o determina, nenhum candidato é escolhido arbitrariamente;
* nenhum: ``sem_invariante``;
* menos de duas instâncias, ou instâncias idênticas (Proposição 3):
  ``nao_identificavel``.

O conjunto de candidatos não depende da ordem das instâncias. Assim,
CONTRACT é invariante a permutações da série.

CONTRACT sobre estruturas segmentadas, em que (Sᵢ, Gᵢ, Cᵢ) já são conhecidos,
é uma operação distinta: ``contract_segmentado``.
"""
from __future__ import annotations

import string
from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional, Sequence, Tuple, Union

IDENTIFICADO = "identificado"
AMBIGUO = "ambiguo"
SEM_INVARIANTE = "sem_invariante"
NAO_IDENTIFICAVEL = "nao_identificavel"
ESTADOS = (IDENTIFICADO, AMBIGUO, SEM_INVARIANTE, NAO_IDENTIFICAVEL)

NORMALIZACOES = ("exata", "casefold")
_PONTUACAO = string.punctuation + "«»“”‘’…—–¿¡"

Restricao = Callable[[str], bool]


class ErroOperador(ValueError):
    """Entrada fora do domínio de um operador PANVIEIRA."""


class InvarianteNaoIdentificado(ErroOperador):
    """G não pôde ser identificado; o resultado detalhado acompanha o erro."""

    def __init__(self, resultado: "ResultadoInvariante") -> None:
        self.resultado = resultado
        super().__init__(f"{resultado.estado}: {resultado.motivo}")


class InvarianteAmbiguo(InvarianteNaoIdentificado):
    """Mais de um candidato satisfaz as condições de identificação."""


@dataclass(frozen=True)
class InstanciaSegmentada:
    """Instância com papéis conhecidos. ``G=None`` indica G elidido."""

    S: str
    G: Optional[str]
    C: str


@dataclass(frozen=True)
class Decomposicao:
    """Papéis de uma instância relativos a um G identificado."""

    estado: str  # "unica", "multipla" ou "ausente"
    S: Optional[str] = None
    G: Optional[str] = None
    C: Optional[str] = None
    ocorrencias: int = 0


@dataclass(frozen=True)
class ResultadoInvariante:
    estado: str
    G: Optional[str]
    candidatos: Tuple[str, ...]
    motivo: str
    n_instancias: int
    normalizacao: str
    decomposicoes: Tuple[Decomposicao, ...] = ()
    criterio: Optional[str] = None

    @property
    def identificado(self) -> bool:
        return self.estado == IDENTIFICADO

    @property
    def diferenciadores(self) -> Tuple[Tuple[str, str], ...]:
        """Pares (Sᵢ, Cᵢ) preservados por CONTRACT, quando todos são únicos."""
        if not self.decomposicoes or any(d.estado != "unica" for d in self.decomposicoes):
            return ()
        return tuple((d.S, d.C) for d in self.decomposicoes)


@dataclass(frozen=True)
class ConjuntoExpandido:
    """Resultado de EXPAND: instâncias com papéis e superfícies."""

    G: str
    segmentadas: Tuple[InstanciaSegmentada, ...]
    superficies: Tuple[str, ...]


@dataclass(frozen=True)
class Serie:
    """Resultado de SERIALIZE: sequência linear e a permutação aplicada.

    ``permutacao[k]`` é o índice, no conjunto de origem, da k-ésima instância.
    """

    instancias: Tuple[str, ...]
    permutacao: Tuple[int, ...]
    criterio: str
    segmentadas: Optional[Tuple[InstanciaSegmentada, ...]] = None

    def restaurar(self) -> Tuple[str, ...]:
        """Inverte a projeção: devolve as instâncias na ordem do conjunto."""
        origem: List[Optional[str]] = [None] * len(self.instancias)
        for k, i in enumerate(self.permutacao):
            origem[i] = self.instancias[k]
        return tuple(origem)  # type: ignore[arg-type]


@dataclass(frozen=True)
class ResultadoAbstract:
    invariante: ResultadoInvariante
    aceitas: Tuple[int, ...]
    rejeitadas: Tuple[int, ...]
    abstracoes: Tuple[Optional[str], ...] = field(default_factory=tuple)

    @property
    def G(self) -> Optional[str]:
        return self.invariante.G

    @property
    def equivalencia_generica(self) -> bool:
        """Proposição 2: ABSTRACT(eᵢ) coincide para todas as instâncias aceitas."""
        if not self.invariante.identificado or not self.abstracoes:
            return False
        chaves = {a for a in self.abstracoes}
        return None not in chaves and len(
            {" ".join(_chaves(a, self.invariante.normalizacao)) for a in chaves}) == 1


# --- tokenização e normalização --------------------------------------------

def _validar_normalizacao(normalizacao: str) -> None:
    if normalizacao not in NORMALIZACOES:
        raise ErroOperador(f"normalização desconhecida: {normalizacao!r}")


def _chave(token: str, normalizacao: str) -> str:
    if normalizacao == "casefold":
        return token.strip(_PONTUACAO).casefold()
    return token


def _tokens(texto: str, normalizacao: str) -> Tuple[List[str], List[str]]:
    """Tokens de superfície e chaves de comparação, alinhados."""
    sup, chv = [], []
    for token in texto.split():
        k = _chave(token, normalizacao)
        if k:
            sup.append(token)
            chv.append(k)
    return sup, chv


def _chaves(texto: str, normalizacao: str) -> List[str]:
    return _tokens(texto, normalizacao)[1]


def _validar_textos(instancias: Sequence[str], nome: str = "instancias") -> None:
    if isinstance(instancias, str):
        raise ErroOperador(f"{nome} deve ser uma sequência de cadeias, não uma cadeia")
    for e in instancias:
        if not isinstance(e, str):
            raise ErroOperador(f"{nome} contém {type(e).__name__}; esperadas cadeias")


# --- identificação ------------------------------------------------------------

def _ocorrencias(seq: Sequence[str], fator: Tuple[str, ...]) -> List[int]:
    m = len(fator)
    return [p for p in range(len(seq) - m + 1) if tuple(seq[p:p + m]) == fator]


def _ocorrencias_internas(seq: Sequence[str], fator: Tuple[str, ...]) -> List[int]:
    m, n = len(fator), len(seq)
    return [p for p in _ocorrencias(seq, fator) if p > 0 and p + m < n]


def _elegivel(seqs: Sequence[Sequence[str]], fator: Tuple[str, ...],
              exigir_variacao_S: bool = True) -> bool:
    prefixos_unicos = []
    for seq in seqs:
        pos = _ocorrencias_internas(seq, fator)
        if not pos:
            return False
        prefixos_unicos.append(tuple(seq[:pos[0]]) if len(pos) == 1 else None)
    if not exigir_variacao_S:
        return True
    # Definição 2: os Sᵢ não podem ser todos iguais. Com ocorrência múltipla em
    # alguma instância há escolhas de prefixo distintas, logo a condição não falha.
    if None in prefixos_unicos:
        return True
    return len(set(prefixos_unicos)) > 1


def _contem_fator(maior: Tuple[str, ...], menor: Tuple[str, ...]) -> bool:
    m = len(menor)
    return any(maior[i:i + m] == menor for i in range(len(maior) - m + 1))


def _candidatos(seqs: Sequence[Sequence[str]],
                exigir_variacao_S: bool = True) -> List[Tuple[str, ...]]:
    base = min(seqs, key=len)
    fatores = {tuple(base[i:j]) for i in range(len(base)) for j in range(i + 1, len(base) + 1)}
    elegiveis = [f for f in fatores if _elegivel(seqs, f, exigir_variacao_S)]
    return sorted(
        f for f in elegiveis
        if not any(len(g) > len(f) and _contem_fator(g, f) for g in elegiveis)
    )


def _desempate_medial(seqs: Sequence[Sequence[str]], candidatos: List[Tuple[str, ...]]
                      ) -> Optional[Tuple[str, ...]]:
    """Critério opcional e declarado: menor afastamento médio do centro.

    Calculado sobre todas as instâncias, portanto independente da ordem.
    Empates continuam ambíguos.
    """
    def afastamento(f: Tuple[str, ...]) -> float:
        total = 0.0
        for seq in seqs:
            centro = (len(seq) - 1) / 2.0
            total += min(abs(p + (len(f) - 1) / 2.0 - centro)
                         for p in _ocorrencias_internas(seq, f))
        return total / len(seqs)

    escores = sorted((afastamento(f), f) for f in candidatos)
    if len(escores) > 1 and abs(escores[0][0] - escores[1][0]) < 1e-12:
        return None
    return escores[0][1]


def _decompor(texto: str, fator: Tuple[str, ...], normalizacao: str) -> Decomposicao:
    sup, chv = _tokens(texto, normalizacao)
    pos = _ocorrencias_internas(chv, fator)
    if not pos:
        return Decomposicao("ausente")
    if len(pos) > 1:
        return Decomposicao("multipla", ocorrencias=len(pos))
    p, m = pos[0], len(fator)
    return Decomposicao("unica", " ".join(sup[:p]), " ".join(sup[p:p + m]),
                        " ".join(sup[p + m:]), 1)


def _validar_identificacao(instancias: Sequence[str], normalizacao: str,
                           criterio: Optional[str]) -> None:
    _validar_normalizacao(normalizacao)
    _validar_textos(instancias)
    if criterio not in (None, "medial"):
        raise ErroOperador(f"critério de desempate desconhecido: {criterio!r}")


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
    if exigir_variacao_S and _candidatos(seqs, False):
        return ("há fatores comuns internos, mas todos induzem Sᵢ constantes "
                "(Definição 2); ver exigir_variacao_S")
    return "nenhum fator comum elegível como G"


def _escolher(seqs: List[List[str]], cands: List[Tuple[str, ...]], criterio: Optional[str]
              ) -> Tuple[Optional[Tuple[str, ...]], Optional[str]]:
    """Candidato único, ou o desempate declarado; (None, None) se ambíguo."""
    if len(cands) == 1:
        return cands[0], None
    if criterio != "medial":
        return None, None
    escolhido = _desempate_medial(seqs, cands)
    return escolhido, ("medial" if escolhido is not None else None)


def _identificar(instancias: Sequence[str], normalizacao: str,
                 criterio: Optional[str], exigir_variacao_S: bool = True
                 ) -> ResultadoInvariante:
    _validar_identificacao(instancias, normalizacao, criterio)
    n = len(instancias)

    def resultado(estado, g=None, cands=(), motivo="", decs=(), crit=None):
        return ResultadoInvariante(estado, g, tuple(cands), motivo, n, normalizacao,
                                   tuple(decs), crit)

    seqs = [_chaves(e, normalizacao) for e in instancias]
    falha = _pre_condicoes(seqs)
    if falha:
        return resultado(falha[0], motivo=falha[1])

    cands = _candidatos(seqs, exigir_variacao_S)
    if not cands:
        return resultado(SEM_INVARIANTE, motivo=_motivo_sem_candidatos(seqs, exigir_variacao_S))
    textos = [" ".join(c) for c in cands]
    escolhido, crit = _escolher(seqs, cands, criterio)
    if escolhido is None:
        return resultado(AMBIGUO, cands=textos,
                         motivo=f"{len(cands)} candidatos maximais; a Definição 1 exige G único")
    decs = [_decompor(e, escolhido, normalizacao) for e in instancias]
    motivo = "candidato maximal único" if crit is None else "desempate pelo critério declarado"
    return resultado(IDENTIFICADO, " ".join(escolhido), textos, motivo, decs, crit)


# --- operadores ---------------------------------------------------------------

def _compor_justaposicao(s: str, g: str, c: str) -> str:
    return f"{s} {g} {c}"


def _validar_par(par: object) -> Tuple[str, str]:
    valido = isinstance(par, tuple) and len(par) == 2 and all(isinstance(x, str) for x in par)
    if not valido:
        raise ErroOperador(f"par inválido: {par!r}")
    return par  # type: ignore[return-value]


def _compor_validado(compor: Callable[[str, str, str], str], s: str, G: str, c: str) -> str:
    e = compor(s, G, c)
    if not isinstance(e, str):
        raise TypeError(f"EXPAND retornou {type(e).__name__}; esperada uma string")
    return e


def expand(G: str, pares: Iterable[Tuple[str, str]],
           compor: Optional[Callable[[str, str, str], str]] = None) -> ConjuntoExpandido:
    """EXPAND: compõe G com cada par (Sᵢ, Cᵢ). Pares repetidos são preservados."""
    if not isinstance(G, str) or not G.strip():
        raise ErroOperador("G deve ser uma cadeia não vazia (Definição 1)")
    validos = [_validar_par(par) for par in pares]
    if not validos:
        raise ErroOperador("EXPAND requer ao menos um par (Sᵢ, Cᵢ)")
    compor = compor or _compor_justaposicao
    segs = tuple(InstanciaSegmentada(s, G, c) for s, c in validos)
    sups = tuple(_compor_validado(compor, s, G, c) for s, c in validos)
    return ConjuntoExpandido(G, segs, sups)


def serialize(conjunto: Union[ConjuntoExpandido, Sequence[str]],
              ordem: Union[None, Sequence[int], Callable[[str], object]] = None) -> Serie:
    """SERIALIZE: projeta o conjunto paralelo numa sequência linear de leitura.

    Sem ``ordem``, usa a ordem de geração, como a implementação de referência
    do preprint (``serializar=list``). ``ordem`` pode ser uma permutação
    explícita dos índices ou uma chave de ordenação (estável). A projeção é
    uma bijeção: preserva o multiconjunto de instâncias e é reversível por
    :meth:`Serie.restaurar`.
    """
    if isinstance(conjunto, ConjuntoExpandido):
        insts, segs = list(conjunto.superficies), list(conjunto.segmentadas)
    else:
        _validar_textos(conjunto, "conjunto")
        insts, segs = list(conjunto), None
    n = len(insts)
    if ordem is None:
        perm, criterio = list(range(n)), "ordem_de_geracao"
    elif callable(ordem):
        perm = sorted(range(n), key=lambda i: ordem(insts[i]))
        criterio = "chave"
    else:
        perm = [int(i) for i in ordem]
        if sorted(perm) != list(range(n)):
            raise ErroOperador("ordem não é uma permutação dos índices do conjunto")
        criterio = "permutacao_explicita"
    return Serie(tuple(insts[i] for i in perm), tuple(perm), criterio,
                 tuple(segs[i] for i in perm) if segs is not None else None)


def contract_texto(instancias: Union[Serie, Sequence[str]], normalizacao: str = "exata",
                   criterio: Optional[str] = None, exigir_variacao_S: bool = True
                   ) -> ResultadoInvariante:
    """CONTRACT sobre cadeias não segmentadas (ver docstring do módulo)."""
    if isinstance(instancias, Serie):
        instancias = instancias.instancias
    return _identificar(list(instancias), normalizacao, criterio, exigir_variacao_S)


def contract(serie: Union[Serie, Sequence[str]], normalizacao: str = "exata",
             criterio: Optional[str] = None, exigir_variacao_S: bool = True
             ) -> ResultadoInvariante:
    """CONTRACT: reduz a série ao genérico usando apenas as superfícies."""
    return contract_texto(serie, normalizacao, criterio, exigir_variacao_S)


def contract_segmentado(instancias: Sequence[InstanciaSegmentada],
                        normalizacao: str = "exata") -> ResultadoInvariante:
    """CONTRACT sobre instâncias com papéis conhecidos.

    G é o componente comum às instâncias com G explícito; instâncias com G
    elidido não o contradizem. Gs explícitos divergentes resultam em
    ``sem_invariante``.
    """
    _validar_normalizacao(normalizacao)
    insts = list(instancias)
    n = len(insts)
    if any(not isinstance(i, InstanciaSegmentada) for i in insts):
        raise ErroOperador("esperadas instâncias InstanciaSegmentada")

    def resultado(estado, g=None, cands=(), motivo="", decs=()):
        return ResultadoInvariante(estado, g, tuple(cands), motivo, n, normalizacao, tuple(decs))

    if n < 2:
        return resultado(NAO_IDENTIFICAVEL, motivo="menos de duas instâncias (Proposição 3)")
    chave = lambda t: " ".join(_chaves(t, normalizacao))  # noqa: E731
    if len({(chave(i.S), chave(i.G or ""), chave(i.C)) for i in insts}) == 1:
        return resultado(NAO_IDENTIFICAVEL, motivo="instâncias idênticas (Proposição 3)")
    explicitos = sorted({chave(i.G) for i in insts if i.G is not None and chave(i.G)})
    if not explicitos:
        return resultado(NAO_IDENTIFICAVEL, motivo="G elidido em todas as instâncias")
    if len(explicitos) > 1:
        return resultado(SEM_INVARIANTE, cands=explicitos, motivo="Gs explícitos divergentes")
    g = explicitos[0]
    decs = [Decomposicao("unica", i.S, i.G if i.G is not None else None, i.C, 1) for i in insts]
    return resultado(IDENTIFICADO, g, explicitos, "G comum às instâncias explícitas", decs)


def abstract(expressoes: Sequence[str], P: Sequence[Restricao] = (),
             normalizacao: str = "exata", criterio: Optional[str] = None,
             exigir_variacao_S: bool = True) -> ResultadoAbstract:
    """ABSTRACT: aplica as restrições de 𝒫 e extrai G das expressões aceitas.

    Distingue-se de CONTRACT pelo domínio (expressões arbitrárias, não uma
    série produzida por SERIALIZE), pela filtragem hermenêutica por 𝒫 e pela
    saída por instância: ``abstracoes[i]`` é a realização de G em cada
    expressão aceita, o que permite verificar a Proposição 2.
    """
    _validar_textos(expressoes, "expressoes")
    aceitas, rejeitadas = [], []
    for i, e in enumerate(expressoes):
        violou = False
        for rho in P:
            ok = rho(e)
            if not isinstance(ok, bool):
                raise ErroOperador("restrição de 𝒫 deve devolver bool")
            if not ok:
                violou = True
                break
        (rejeitadas if violou else aceitas).append(i)
    r = _identificar([expressoes[i] for i in aceitas], normalizacao, criterio,
                     exigir_variacao_S)
    abst = tuple(d.G if d.estado == "unica" else None for d in r.decomposicoes)
    return ResultadoAbstract(r, tuple(aceitas), tuple(rejeitadas), abst)


# --- diagnóstico e circularidade ---------------------------------------------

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


def diagnosticar_identificacao(G: str, pares: Sequence[Tuple[str, str]],
                               normalizacao: str = "exata") -> dict:
    """Condições necessárias para que CONTRACT∘SERIALIZE∘EXPAND recupere G.

    Lema 1: se os Sᵢ não são todos iguais e têm sufixo comum próprio x não
    vazio, x⊗G é elegível e contém G; G não é maximal e a recuperação exata
    é impossível. Lema 2: idem para prefixo comum próprio y dos Cᵢ (G⊗y).
    """
    _validar_normalizacao(normalizacao)
    S = [_chaves(s, normalizacao) for s, _ in pares]
    C = [_chaves(c, normalizacao) for _, c in pares]
    s_variam = len({tuple(s) for s in S}) > 1
    suf = _sufixo_comum(S) if S else []
    pre = _prefixo_comum(C) if C else []
    suf_proprio = bool(suf) and all(len(s) > len(suf) for s in S)
    pre_proprio = bool(pre) and all(len(c) > len(pre) for c in C)
    return {
        "S_variam": s_variam,
        "S_ou_C_vazio": any(not s for s in S) or any(not c for c in C),
        "pares_repetidos": len(set(pares)) < len(pares),
        "sufixo_comum_S": " ".join(suf),
        "prefixo_comum_C": " ".join(pre),
        "obstrucao_lema1": s_variam and suf_proprio,
        "obstrucao_lema2": s_variam and pre_proprio,
    }


@dataclass(frozen=True)
class ResultadoCircularidade:
    G_inicial: str
    iteracoes: Tuple[ResultadoInvariante, ...]
    estado: str  # "ponto_fixo_em_G", "ponto_fixo_distinto", "nao_convergiu", "falhou"
    diagnostico: dict

    @property
    def exata(self) -> bool:
        return bool(self.iteracoes) and self.iteracoes[0].identificado and \
            _mesma_cadeia(self.iteracoes[0].G, self.G_inicial)


def _mesma_cadeia(a: Optional[str], b: Optional[str]) -> bool:
    return a is not None and b is not None and a.split() == b.split()


def circularidade(G: str, pares: Sequence[Tuple[str, str]],
                  compor: Optional[Callable[[str, str, str], str]] = None,
                  ordem=None, normalizacao: str = "exata", max_iter: int = 3
                  ) -> ResultadoCircularidade:
    """Itera G -> EXPAND -> SERIALIZE -> CONTRACT (Proposição 8).

    CONTRACT recebe apenas as superfícies da série. A iteração termina em no
    máximo ``max_iter`` passos; para em ponto fixo (G_{k+1} = G_k) ou falha
    de identificação.
    """
    if max_iter < 1:
        raise ErroOperador("max_iter deve ser >= 1")
    iters: List[ResultadoInvariante] = []
    g, estado = G, None
    while estado is None and len(iters) < max_iter:
        r = contract(serialize(expand(g, pares, compor), ordem), normalizacao)
        iters.append(r)
        estado = _estado_do_ciclo(r, g, G)
        g = r.G
    return ResultadoCircularidade(G, tuple(iters), estado or "nao_convergiu",
                                  diagnosticar_identificacao(G, pares, normalizacao))


def _estado_do_ciclo(r: ResultadoInvariante, g_entrada: str, G: str) -> Optional[str]:
    """Estado terminal do ciclo, ou None se a iteração deve continuar."""
    if not r.identificado:
        return "falhou"
    if not _mesma_cadeia(r.G, g_entrada):
        return None
    return "ponto_fixo_em_G" if _mesma_cadeia(r.G, G) else "ponto_fixo_distinto"
