"""
ExtratorAnimal: Algoritmo na natureza animal.
Prescruta analogias (heurística, funcional, homológica) nos bichos.
"""
from typing import List

from semiomorfologia.core.ontologia import Morfema, Analogia, TipoAnalogia, DominioNatural
from semiomorfologia.extratores.base import ExtratorAnalogias


class ExtratorAnimal(ExtratorAnalogias):
    """
    Extrator especializado para o domínio animal.

    Aplicações típicas:
        - Robótica biomimética
        - Aeroespacial e hidrodinâmica
        - Materiais bioinspirados
        - Medicina veterinária traduzida
    """

    def __init__(self) -> None:
        super().__init__(DominioNatural.ANIMAL)

    def extrair_heuristica(self, corpus: List[Morfema]) -> List[Analogia]:
        """Heurística animal: convergência evolutiva não-óbvia entre filos distintos."""
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                if self._convergencia_nao_obvia(m1, m2):
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.HEURISTICA,
                            forca=0.88,
                            mapeamento={
                                "solucao_convergente": str(m1.descritores.get("adaptacao", ""))
                            },
                            aplicacao_industrial=(
                                f"Inovação biomimética: "
                                f"{m1.descritores.get('adaptacao', '')} em sistemas artificiais"
                            ),
                        )
                    )
        return analogias

    def extrair_funcional(self, corpus: List[Morfema]) -> List[Analogia]:
        """Funcional animal: mesmo sistema biológico em espécies distintas."""
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                if self._sistema_biologico_equivalente(m1, m2):
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.FUNCIONAL,
                            forca=0.92,
                            mapeamento={"sistema": str(m1.descritores.get("sistema", ""))},
                            aplicacao_industrial=(
                                f"Engenharia reversa de "
                                f"{m1.descritores.get('sistema', 'sistema')}: {m1.id}→{m2.id}"
                            ),
                        )
                    )
        return analogias

    def extrair_homologica(self, corpus: List[Morfema]) -> List[Analogia]:
        """Homológica animal: mesmo órgão/homologia filogenética."""
        analogias: List[Analogia] = []
        for i, m1 in enumerate(corpus):
            for m2 in corpus[i + 1 :]:
                if self._homologia_filogenetica(m1, m2):
                    analogias.append(
                        Analogia(
                            fonte=m1,
                            alvo=m2,
                            tipo=TipoAnalogia.HOMOLOGICA,
                            forca=0.8,
                            mapeamento={"orgao_homologo": str(m1.descritores.get("orgao", ""))},
                            aplicacao_industrial=(
                                f"Modelo animal para patologia humana: "
                                f"estudo de {m1.descritores.get('orgao', 'orgão')}"
                            ),
                        )
                    )
        return analogias

    def _convergencia_nao_obvia(self, m1: Morfema, m2: Morfema) -> bool:
        return self._descritores_equivalentes(m1, m2, "adaptacao") and self._descritores_diferentes(
            m1, m2, "filum"
        )

    def _sistema_biologico_equivalente(self, m1: Morfema, m2: Morfema) -> bool:
        return self._descritores_equivalentes(m1, m2, "sistema")

    def _homologia_filogenetica(self, m1: Morfema, m2: Morfema) -> bool:
        return self._descritores_equivalentes(
            m1, m2, "orgao"
        ) and self._descritores_equivalentes(m1, m2, "filum")
