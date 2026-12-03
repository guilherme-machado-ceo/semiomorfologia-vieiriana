"""
Classe base para extratores de analogias.
Define o contrato que todo extrator especializado deve implementar.
"""
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List

from semiomorfologia.core.ontologia import Morfema, Analogia, TipoAnalogia, DominioNatural


class ExtratorAnalogias(ABC):
    """
    Classe base abstrata para extratores especializados por domínio.

    Cada domínio natural (mineral, vegetal, animal, humano) implementa
    seus próprios critérios para as 3 tipologias de analogia.
    """

    def __init__(self, dominio: DominioNatural) -> None:
        self.dominio = dominio
        self.heuristicas: List[Callable[[Morfema, Morfema], bool]] = []
        self.funcionais: List[Callable[[Morfema, Morfema], bool]] = []
        self.homologicas: List[Callable[[Morfema, Morfema], bool]] = []

    @abstractmethod
    def extrair_heuristica(self, corpus: List[Morfema]) -> List[Analogia]:
        """Extrai analogias heurísticas: descobertas não-óbvias, emergências."""
        ...

    @abstractmethod
    def extrair_funcional(self, corpus: List[Morfema]) -> List[Analogia]:
        """Extrai analogias funcionais: mesma função, estrutura diferente."""
        ...

    @abstractmethod
    def extrair_homologica(self, corpus: List[Morfema]) -> List[Analogia]:
        """Extrai analogias homológicas: mesma origem/evolução."""
        ...

    @staticmethod
    def _descritores_equivalentes(m1: Morfema, m2: Morfema, chave: str) -> bool:
        """Compara somente descritores conhecidos, preservando ``0`` e ``False``."""
        if chave not in m1.descritores or chave not in m2.descritores:
            return False

        valor1: Any = m1.descritores[chave]
        valor2: Any = m2.descritores[chave]
        if valor1 is None or valor2 is None:
            return False
        return valor1 == valor2

    @staticmethod
    def _descritores_diferentes(m1: Morfema, m2: Morfema, chave: str) -> bool:
        """Identifica divergência apenas quando ambos os descritores são conhecidos."""
        if chave not in m1.descritores or chave not in m2.descritores:
            return False

        valor1: Any = m1.descritores[chave]
        valor2: Any = m2.descritores[chave]
        if valor1 is None or valor2 is None:
            return False
        return valor1 != valor2

    def processar(self, corpus: List[Morfema]) -> Dict[TipoAnalogia, List[Analogia]]:
        """
        Executa os 3 algoritmos de extração para o domínio.

        Returns:
            Dicionário mapeando TipoAnalogia -> lista de Analogias extraídas.
        """
        return {
            TipoAnalogia.HEURISTICA: self.extrair_heuristica(corpus),
            TipoAnalogia.FUNCIONAL: self.extrair_funcional(corpus),
            TipoAnalogia.HOMOLOGICA: self.extrair_homologica(corpus),
        }
