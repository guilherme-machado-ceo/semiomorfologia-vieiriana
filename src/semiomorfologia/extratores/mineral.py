"""
ExtratorMineral: Algoritmo na natureza mineral.
Prescruta analogias (heurística, funcional, homológica) em pedras, minérios e terras raras.
"""
from dataclasses import dataclass
from numbers import Real
from typing import Dict, List, Optional, Tuple

import numpy as np

from semiomorfologia.core.ontologia import (
    Analogia,
    CoberturaEvidencia,
    DominioNatural,
    Morfema,
    TipoAnalogia,
)
from semiomorfologia.extratores.base import ExtratorAnalogias


@dataclass(frozen=True)
class _ComparacaoDescritoresFuncionais:
    """Dados determinísticos compartilhados pela força e pela cobertura funcional."""
    n_comparaveis: int
    n_universo: int
    n_correspondencias: int

    @property
    def cobertura_evidencia(self) -> CoberturaEvidencia:
        return CoberturaEvidencia(
            n_comparaveis=self.n_comparaveis,
            n_universo=self.n_universo,
            n_correspondencias=self.n_correspondencias,
        )

    @property
    def jaccard(self) -> float:
        if self.n_comparaveis == 0:
            return 0.0
        return self.n_correspondencias / (2 * self.n_comparaveis - self.n_correspondencias)


class ExtratorMineral(ExtratorAnalogias):
    """
    Extrator especializado para o domínio mineral.

    Aplicações típicas:
        - Materiais avançados e compósitos
        - Engenharia de superfícies
        - Eletrônica e fotônica
        - Mineração sustentável
    """

    def __init__(self) -> None:
        super().__init__(DominioNatural.MINERAL)

    def extrair_heuristica(self, corpus: List[Morfema]) -> List[Analogia]:
        """
        Heurística mineral: emergência não-linear de propriedades.

        Detecta pares onde propriedades comuns se comportam de forma
        não-correlacionada, sugerindo fenômenos emergentes transferíveis.
        """
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                if self._emergencia_nao_linear(m1, m2):
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.HEURISTICA,
                            forca=self._calcular_forca_emergencia(m1, m2),
                            mapeamento=self._mapear_propriedades(m1, m2),
                            aplicacao_industrial=self._inferir_aplicacao(m1, m2, "heuristica"),
                        )
                    )
        return analogias

    def extrair_funcional(self, corpus: List[Morfema]) -> List[Analogia]:
        """
        Funcional mineral: mesma função, estrutura cristalográfica diferente.

        Exemplo: isolamento térmico em aerogel de sílica vs. isolamento
        em estruturas porosas de zeólitas.
        """
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                comparacao = self._comparacao_descritores_funcionais(m1, m2)
                if self._funcao_equivalente(m1, m2) and comparacao.n_comparaveis > 0:
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.FUNCIONAL,
                            forca=self._calcular_similaridade_funcional(m1, m2),
                            mapeamento=self._mapear_funcoes(m1, m2),
                            aplicacao_industrial=self._inferir_aplicacao(m1, m2, "funcional"),
                            cobertura_evidencia=comparacao.cobertura_evidencia,
                        )
                    )
        return analogias

    def extrair_homologica(self, corpus: List[Morfema]) -> List[Analogia]:
        """
        Homológica mineral: mesma origem cristalográfica / elemento base.

        Exemplo clássico: diamante, grafite, grafeno (carbono allotrópico).
        """
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                if self._origem_comum(m1, m2):
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.HOMOLOGICA,
                            forca=self._calcular_proximidade_estrutural(m1, m2),
                            mapeamento=self._mapear_estrutura(m1, m2),
                            aplicacao_industrial=self._inferir_aplicacao(m1, m2, "homologica"),
                        )
                    )
        return analogias

    # --- Critérios específicos ---

    @staticmethod
    def _numero_finito(valor: object) -> Optional[float]:
        """Converte um escalar numérico finito, exceto booleanos, para ``float``."""
        if isinstance(valor, (bool, np.bool_)) or not isinstance(valor, Real):
            return None
        numero = float(valor)
        return numero if np.isfinite(numero) else None

    def _pares_propriedades_numericas(
        self, m1: Morfema, m2: Morfema
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Alinha e filtra pares numéricos pelas chaves compartilhadas ordenadas."""
        valores1: List[float] = []
        valores2: List[float] = []
        chaves_comuns = sorted(set(m1.propriedades) & set(m2.propriedades))

        for chave in chaves_comuns:
            valor1 = self._numero_finito(m1.propriedades[chave])
            valor2 = self._numero_finito(m2.propriedades[chave])
            if valor1 is None or valor2 is None:
                continue
            valores1.append(valor1)
            valores2.append(valor2)

        return np.array(valores1, dtype=float), np.array(valores2, dtype=float)

    def _correlacao_propriedades(self, m1: Morfema, m2: Morfema) -> Optional[float]:
        """Calcula correlação apenas para pares suficientes e não degenerados."""
        v1, v2 = self._pares_propriedades_numericas(m1, m2)
        if len(v1) < 3:
            return None
        if np.ptp(v1) == 0 or np.ptp(v2) == 0:
            return None

        with np.errstate(invalid="ignore", divide="ignore"):
            corr = float(np.corrcoef(v1, v2)[0, 1])
        return corr if np.isfinite(corr) else None

    def _emergencia_nao_linear(self, m1: Morfema, m2: Morfema) -> bool:
        """Verifica se propriedades comuns têm comportamento não-linear."""
        corr = self._correlacao_propriedades(m1, m2)
        return corr is not None and abs(corr) < 0.3  # Baixa correlação = emergência

    def _funcao_equivalente(self, m1: Morfema, m2: Morfema) -> bool:
        return self._descritores_equivalentes(m1, m2, "funcao")

    def _origem_comum(self, m1: Morfema, m2: Morfema) -> bool:
        return self._descritores_equivalentes(m1, m2, "elemento_base")

    # --- Cálculo de força ---

    # Forças determinísticas, calculadas dos dados dos morfemas e mantidas nas
    # mesmas faixas dos antigos sorteios (np.random.uniform), para preservar
    # os limiares usados adiante.

    @staticmethod
    def _jaccard(a: set, b: set) -> float:
        uniao = a | b
        return len(a & b) / len(uniao) if uniao else 0.0

    def _calcular_forca_emergencia(self, m1: Morfema, m2: Morfema) -> float:
        corr = self._correlacao_propriedades(m1, m2)
        correlacao_absoluta = abs(corr) if corr is not None else 1.0
        return 0.6 + 0.35 * (1.0 - min(correlacao_absoluta, 1.0))

    def _comparacao_descritores_funcionais(
        self, m1: Morfema, m2: Morfema
    ) -> _ComparacaoDescritoresFuncionais:
        """Calcula o universo observado e os descritores válidos da função mineral.

        Sem esquema fixo no extrator, o universo é a união das chaves observadas,
        incluindo chaves cujo valor é ``None``. Um descritor só é comparável
        quando a mesma chave possui valores conhecidos nos dois morfemas.
        """
        chaves_universo = set(m1.descritores) | set(m2.descritores)
        chaves_comparaveis = tuple(
            chave
            for chave in sorted(chaves_universo)
            if (
                chave in m1.descritores
                and chave in m2.descritores
                and m1.descritores[chave] is not None
                and m2.descritores[chave] is not None
            )
        )
        n_correspondencias = int(
            sum(
                self._descritores_equivalentes(m1, m2, chave)
                for chave in chaves_comparaveis
            )
        )
        return _ComparacaoDescritoresFuncionais(
            n_comparaveis=len(chaves_comparaveis),
            n_universo=len(chaves_universo),
            n_correspondencias=n_correspondencias,
        )

    def _calcular_similaridade_funcional(self, m1: Morfema, m2: Morfema) -> float:
        comparacao = self._comparacao_descritores_funcionais(m1, m2)
        return 0.7 + 0.28 * comparacao.jaccard

    def _calcular_proximidade_estrutural(self, m1: Morfema, m2: Morfema) -> float:
        j = self._jaccard(set(m1.propriedades), set(m2.propriedades))
        return 0.5 + 0.4 * j

    # --- Mapeamentos ---

    def _mapear_propriedades(self, m1: Morfema, m2: Morfema) -> Dict[str, str]:
        comuns = sorted(set(m1.propriedades) & set(m2.propriedades))
        return {chave: chave for chave in comuns}

    def _mapear_funcoes(self, m1: Morfema, m2: Morfema) -> Dict[str, str]:
        return {"funcao": str(m1.descritores.get("funcao", ""))}

    def _mapear_estrutura(self, m1: Morfema, m2: Morfema) -> Dict[str, str]:
        return {
            "estrutura_cristalina": "equivalente",
            "sistema": str(m1.descritores.get("sistema_cristalino", "")),
        }

    def _inferir_aplicacao(self, m1: Morfema, m2: Morfema, tipo: str) -> str:
        aplicacoes = {
            "heuristica": f"Novo material compósito inspirado em {m1.id}+{m2.id}",
            "funcional": (
                f"Substituição sustentável de {m1.id} por {m2.id} "
                f"em {m1.descritores.get('funcao', 'aplicação')}"
            ),
            "homologica": (
                f"Engenharia de allotropos: otimização de "
                f"{m1.descritores.get('elemento_base', 'material')}"
            ),
        }
        return aplicacoes.get(tipo, "Pesquisa básica em materiais")
