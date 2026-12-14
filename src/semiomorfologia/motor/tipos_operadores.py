"""
Tipos, estados e erros dos operadores PANVIEIRA textuais.

Referência normativa: ``docs/specifications/PANV-CORE-SPEC-v1.0.md``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

IDENTIFICADO = "identificado"
AMBIGUO = "ambiguo"
SEM_INVARIANTE = "sem_invariante"
NAO_IDENTIFICAVEL = "nao_identificavel"
ESTADOS = (IDENTIFICADO, AMBIGUO, SEM_INVARIANTE, NAO_IDENTIFICAVEL)

INFERENCIA_TEXTUAL = "inferencia_textual"
REDUCAO_SEGMENTADA = "reducao_segmentada"

NORMALIZACOES = ("exata", "casefold")
CRITERIOS = (None, "medial")

Restricao = Callable[[str], bool]


class ErroOperador(ValueError):
    """Entrada fora do domínio de um operador PANVIEIRA (SPEC §2.2)."""


class InvarianteNaoIdentificado(ErroOperador):
    """G não pôde ser identificado; o resultado detalhado acompanha o erro."""

    def __init__(self, resultado: "ResultadoInvariante") -> None:
        self.resultado = resultado
        super().__init__(f"{resultado.estado}: {resultado.motivo}")


class InvarianteAmbiguo(InvarianteNaoIdentificado):
    """Mais de um candidato satisfaz as condições de identificação."""


@dataclass(frozen=True)
class Politica:
    """Política de identificação (SPEC §3.4–3.6).

    ``normalizacao``: ``exata`` (padrão) ou ``casefold``.
    ``criterio``: desempate declarado; ``None`` (padrão) ou ``medial``.
    ``exigir_variacao_S``: leitura estrita da Definição 2 (padrão) ou apenas
    a da Proposição 3 (``False``).
    """

    normalizacao: str = "exata"
    criterio: Optional[str] = None
    exigir_variacao_S: bool = True

    def __post_init__(self) -> None:
        if self.normalizacao not in NORMALIZACOES:
            raise ErroOperador(f"normalização desconhecida: {self.normalizacao!r}")
        if self.criterio not in CRITERIOS:
            raise ErroOperador(f"critério de desempate desconhecido: {self.criterio!r}")
        if not isinstance(self.exigir_variacao_S, bool):
            raise ErroOperador("exigir_variacao_S deve ser bool")


PADRAO = Politica()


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
    modo: str = INFERENCIA_TEXTUAL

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
    equivalencia_generica: bool = False  # Proposição 2

    @property
    def G(self) -> Optional[str]:
        return self.invariante.G
