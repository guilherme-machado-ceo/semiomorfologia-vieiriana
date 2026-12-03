"""Regression tests for Sprint 2A.1 core-integrity defects R-01 and R-02.

These tests describe the required behavior before the implementation changes.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from semiomorfologia.core.ontologia import (
    DominioNatural,
    Morfema,
    NivelOrganizacao,
    TipoAnalogia,
)
from semiomorfologia.extratores import (
    ExtratorAnimal,
    ExtratorHumano,
    ExtratorMineral,
    ExtratorVegetal,
)


NIVEL = NivelOrganizacao.CELULAR


def morfema_mineral(identificador: str, propriedades: dict[object, object]) -> Morfema:
    return Morfema(
        identificador,
        DominioNatural.MINERAL,
        NivelOrganizacao.MOLECULAR,
        propriedades=propriedades,
    )


class TestR01AlinhamentoDePropriedades:
    def setup_method(self) -> None:
        self.extrator = ExtratorMineral()

    def test_contraexemplo_original_nao_indica_emergencia(self) -> None:
        a = morfema_mineral("a", {"a": 1, "b": 5, "c": 2, "d": 4})
        b = morfema_mineral("b", {"c": 2, "a": 1, "d": 4, "b": 5})

        assert not self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.6)

    def test_invariante_a_ordem_de_insercao(self) -> None:
        ordenado = morfema_mineral("ordenado", {"a": 1, "b": 2, "c": 3, "d": 4})
        permutado = morfema_mineral("permutado", {"c": 3, "a": 1, "d": 4, "b": 2})

        assert not self.extrator._emergencia_nao_linear(ordenado, permutado)
        assert not self.extrator._emergencia_nao_linear(permutado, ordenado)
        assert self.extrator._calcular_forca_emergencia(
            ordenado, permutado
        ) == self.extrator._calcular_forca_emergencia(permutado, ordenado)

    def test_comparacao_correlacional_e_simetrica(self) -> None:
        a = morfema_mineral("a", {"p1": 1, "p2": 2, "p3": 3, "p4": 4})
        b = morfema_mineral("b", {"p4": 3, "p3": 1, "p2": 4, "p1": 2})

        assert self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._emergencia_nao_linear(a, b) == self.extrator._emergencia_nao_linear(
            b, a
        )
        assert self.extrator._calcular_forca_emergencia(
            a, b
        ) == pytest.approx(self.extrator._calcular_forca_emergencia(b, a))

    def test_alinha_somente_chaves_compartilhadas_em_ordem_estavel(self) -> None:
        a = morfema_mineral("a", {"extra_a": 100, "p3": 3, "p1": 1, "p2": 2})
        b = morfema_mineral("b", {"p2": 4, "extra_b": 200, "p1": 2, "p3": 1})

        v1, v2 = self.extrator._pares_propriedades_numericas(a, b)

        assert np.array_equal(v1, np.array([1.0, 2.0, 3.0]))
        assert np.array_equal(v2, np.array([2.0, 4.0, 1.0]))
        assert not self.extrator._emergencia_nao_linear(a, b)

    def test_chaves_disjuntas_nao_produzem_evidencia(self) -> None:
        a = morfema_mineral("a", {"a": 1, "b": 2, "c": 3})
        b = morfema_mineral("b", {"x": 1, "y": 2, "z": 3})

        assert not self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.6)

    def test_comprimentos_totais_diferentes_usam_intersecao_compartilhada(self) -> None:
        a = morfema_mineral("a", {"p1": 1, "p2": 2, "p3": 3, "somente_a": 4})
        b = morfema_mineral(
            "b", {"somente_b1": 9, "p3": 1, "p1": 2, "somente_b2": 8, "p2": 4}
        )

        assert not self.extrator._emergencia_nao_linear(a, b)
        assert math.isfinite(self.extrator._calcular_forca_emergencia(a, b))

    @pytest.mark.parametrize(
        ("propriedades_a", "propriedades_b"),
        [
            ({}, {}),
            ({"p1": 1}, {"p1": 2}),
            ({"p1": 1, "p2": 2}, {"p1": 2, "p2": 1}),
        ],
        ids=["zero_pares", "um_par", "dois_pares"],
    )
    def test_menos_de_tres_pares_validos_nao_produz_evidencia(
        self, propriedades_a: dict[str, object], propriedades_b: dict[str, object]
    ) -> None:
        a = morfema_mineral("a", propriedades_a)
        b = morfema_mineral("b", propriedades_b)

        assert not self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.6)

    def test_tres_ou_mais_pares_validos_preservam_formula_anterior(self) -> None:
        a = morfema_mineral("a", {"p1": 1, "p2": 2, "p3": 3, "p4": 4})
        b = morfema_mineral("b", {"p1": 2, "p2": 4, "p3": 1, "p4": 3})

        assert self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.95)

    @pytest.mark.parametrize(
        ("propriedades_a", "propriedades_b"),
        [
            ({"p1": 1, "p2": 1, "p3": 1}, {"p1": 2, "p2": 3, "p3": 4}),
            ({"p1": 1, "p2": 2, "p3": 3}, {"p1": 5, "p2": 5, "p3": 5}),
        ],
        ids=["primeiro_constante", "segundo_constante"],
    )
    def test_vetores_constantes_nao_produzem_evidencia(
        self, propriedades_a: dict[str, object], propriedades_b: dict[str, object]
    ) -> None:
        a = morfema_mineral("a", propriedades_a)
        b = morfema_mineral("b", propriedades_b)

        assert not self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.6)

    def test_exclui_booleanos_nan_inf_e_valores_ausentes_conjuntamente(self) -> None:
        a = morfema_mineral(
            "a",
            {
                "p1": 1,
                "p2": 2,
                "p3": 3,
                "p4": 4,
                "bool_nativo": True,
                "bool_numpy": np.bool_(False),
                "nan": np.nan,
                "inf": np.inf,
                "menos_inf": -np.inf,
                "ausente": None,
                "texto": "nao-numerico",
            },
        )
        b = morfema_mineral(
            "b",
            {
                "p1": 2,
                "p2": 4,
                "p3": 1,
                "p4": 3,
                "bool_nativo": False,
                "bool_numpy": np.bool_(True),
                "nan": 1,
                "inf": 1,
                "menos_inf": 1,
                "ausente": 1,
                "texto": 1,
            },
        )

        v1, v2 = self.extrator._pares_propriedades_numericas(a, b)

        assert np.array_equal(v1, np.array([1.0, 2.0, 3.0, 4.0]))
        assert np.array_equal(v2, np.array([2.0, 4.0, 1.0, 3.0]))
        assert self.extrator._emergencia_nao_linear(a, b)
        assert self.extrator._calcular_forca_emergencia(a, b) == pytest.approx(0.95)
        assert math.isfinite(self.extrator._calcular_forca_emergencia(a, b))


FUNCIONAIS = [
    (ExtratorMineral, DominioNatural.MINERAL, "funcao", "_funcao_equivalente"),
    (ExtratorVegetal, DominioNatural.VEGETAL, "processo", "_funcao_fisiologica_equivalente"),
    (ExtratorAnimal, DominioNatural.ANIMAL, "sistema", "_sistema_biologico_equivalente"),
    (ExtratorHumano, DominioNatural.HUMANO, "funcao_cognitiva", "_funcao_cognitiva_equivalente"),
]


def morfema_com_descritor(
    identificador: str, dominio: DominioNatural, descritores: dict[str, object]
) -> Morfema:
    return Morfema(identificador, dominio, NIVEL, descritores=descritores)


class TestR02DescritoresAusentes:
    @pytest.mark.parametrize(
        ("classe", "dominio", "chave", "metodo"),
        FUNCIONAIS,
        ids=["mineral", "vegetal", "animal", "humano"],
    )
    @pytest.mark.parametrize(
        ("descritores_a", "descritores_b"),
        [
            ({}, {}),
            ({}, {"valor": "conhecido"}),
            ({"valor": "conhecido"}, {}),
            ({"valor": None}, {"valor": None}),
        ],
        ids=["ambos_ausentes", "primeiro_ausente", "segundo_ausente", "ambos_none"],
    )
    def test_funcionais_exigem_descritor_conhecido_em_ambos_os_lados(
        self,
        classe: type,
        dominio: DominioNatural,
        chave: str,
        metodo: str,
        descritores_a: dict[str, object],
        descritores_b: dict[str, object],
    ) -> None:
        a = morfema_com_descritor("a", dominio, {chave: descritores_a.get("valor")})
        b = morfema_com_descritor("b", dominio, {chave: descritores_b.get("valor")})
        if "valor" not in descritores_a:
            a.descritores.clear()
        if "valor" not in descritores_b:
            b.descritores.clear()

        assert not getattr(classe(), metodo)(a, b)

    @pytest.mark.parametrize(
        ("classe", "dominio", "chave", "metodo"),
        FUNCIONAIS,
        ids=["mineral", "vegetal", "animal", "humano"],
    )
    def test_funcionais_preservam_igualdade_conhecida_e_sao_simetricas(
        self, classe: type, dominio: DominioNatural, chave: str, metodo: str
    ) -> None:
        a = morfema_com_descritor("a", dominio, {chave: "equivalente"})
        b = morfema_com_descritor("b", dominio, {chave: "equivalente"})
        extrator = classe()

        assert getattr(extrator, metodo)(a, b)
        assert getattr(extrator, metodo)(a, b) == getattr(extrator, metodo)(b, a)

    @pytest.mark.parametrize(
        ("classe", "dominio", "chave", "metodo"),
        FUNCIONAIS,
        ids=["mineral", "vegetal", "animal", "humano"],
    )
    def test_funcionais_rejeitam_descritores_conhecidos_diferentes(
        self, classe: type, dominio: DominioNatural, chave: str, metodo: str
    ) -> None:
        a = morfema_com_descritor("a", dominio, {chave: "primeiro"})
        b = morfema_com_descritor("b", dominio, {chave: "segundo"})

        assert not getattr(classe(), metodo)(a, b)

    @pytest.mark.parametrize("valor", [0, False], ids=["zero", "false"])
    def test_valores_zero_e_false_conhecidos_sao_preservados(self, valor: object) -> None:
        extrator = ExtratorMineral()
        a = morfema_com_descritor("a", DominioNatural.MINERAL, {"funcao": valor})
        b = morfema_com_descritor("b", DominioNatural.MINERAL, {"funcao": valor})

        assert extrator._funcao_equivalente(a, b)

    def test_homologias_exigem_todos_os_descritores_relevantes_conhecidos(self) -> None:
        mineral = ExtratorMineral()
        vegetal = ExtratorVegetal()
        animal = ExtratorAnimal()
        humano = ExtratorHumano()

        assert not mineral._origem_comum(
            morfema_com_descritor("a", DominioNatural.MINERAL, {}),
            morfema_com_descritor("b", DominioNatural.MINERAL, {}),
        )
        assert mineral._origem_comum(
            morfema_com_descritor("a", DominioNatural.MINERAL, {"elemento_base": "C"}),
            morfema_com_descritor("b", DominioNatural.MINERAL, {"elemento_base": "C"}),
        )
        assert not vegetal._homologia_evolutiva(
            morfema_com_descritor("a", DominioNatural.VEGETAL, {}),
            morfema_com_descritor("b", DominioNatural.VEGETAL, {}),
        )
        assert vegetal._homologia_evolutiva(
            morfema_com_descritor("a", DominioNatural.VEGETAL, {"familia": "Fabaceae"}),
            morfema_com_descritor("b", DominioNatural.VEGETAL, {"familia": "Fabaceae"}),
        )
        assert not animal._homologia_filogenetica(
            morfema_com_descritor("a", DominioNatural.ANIMAL, {"orgao": "asa"}),
            morfema_com_descritor("b", DominioNatural.ANIMAL, {"orgao": "asa"}),
        )
        assert animal._homologia_filogenetica(
            morfema_com_descritor(
                "a", DominioNatural.ANIMAL, {"orgao": "asa", "filum": "Chordata"}
            ),
            morfema_com_descritor(
                "b", DominioNatural.ANIMAL, {"orgao": "asa", "filum": "Chordata"}
            ),
        )
        assert not humano._homologia_desenvolvimental(
            morfema_com_descritor("a", DominioNatural.HUMANO, {"tipo": "biologico"}),
            morfema_com_descritor("b", DominioNatural.HUMANO, {"tipo": "biologico"}),
        )
        assert humano._homologia_desenvolvimental(
            morfema_com_descritor(
                "a", DominioNatural.HUMANO, {"tipo": "biologico", "via": "neural"}
            ),
            morfema_com_descritor(
                "b", DominioNatural.HUMANO, {"tipo": "biologico", "via": "neural"}
            ),
        )

    def test_evidencias_independentes_validas_sao_preservadas_em_todos_os_extratores(self) -> None:
        mineral = ExtratorMineral().processar(
            [
                morfema_com_descritor("m1", DominioNatural.MINERAL, {"elemento_base": "C"}),
                morfema_com_descritor("m2", DominioNatural.MINERAL, {"elemento_base": "C"}),
            ]
        )
        vegetal = ExtratorVegetal().processar(
            [
                morfema_com_descritor("v1", DominioNatural.VEGETAL, {"ambiente": "desertico"}),
                morfema_com_descritor("v2", DominioNatural.VEGETAL, {"ambiente": "desertico"}),
            ]
        )
        animal = ExtratorAnimal().processar(
            [
                morfema_com_descritor(
                    "a1", DominioNatural.ANIMAL, {"adaptacao": "voo", "filum": "Arthropoda"}
                ),
                morfema_com_descritor(
                    "a2", DominioNatural.ANIMAL, {"adaptacao": "voo", "filum": "Chordata"}
                ),
            ]
        )
        humano = ExtratorHumano().processar(
            [
                morfema_com_descritor(
                    "h1",
                    DominioNatural.HUMANO,
                    {"tipo": "biologico", "estrutura_profunda": "recursao"},
                ),
                morfema_com_descritor(
                    "h2",
                    DominioNatural.HUMANO,
                    {"tipo": "linguistico", "estrutura_profunda": "recursao"},
                ),
            ]
        )

        assert len(mineral[TipoAnalogia.HOMOLOGICA]) == 1
        assert len(mineral[TipoAnalogia.FUNCIONAL]) == 0
        assert len(vegetal[TipoAnalogia.HEURISTICA]) == 1
        assert len(vegetal[TipoAnalogia.FUNCIONAL]) == 0
        assert len(vegetal[TipoAnalogia.HOMOLOGICA]) == 0
        assert len(animal[TipoAnalogia.HEURISTICA]) == 1
        assert len(animal[TipoAnalogia.FUNCIONAL]) == 0
        assert len(animal[TipoAnalogia.HOMOLOGICA]) == 0
        assert len(humano[TipoAnalogia.HEURISTICA]) == 1
        assert len(humano[TipoAnalogia.FUNCIONAL]) == 0
        assert len(humano[TipoAnalogia.HOMOLOGICA]) == 0

    def test_similaridade_funcional_exclui_descritores_desconhecidos_do_calculo(self) -> None:
        """A força pública permanece escalar; o contrato não comporta metadados de cobertura."""
        extrator = ExtratorMineral()
        descritores_poucos_a = {"funcao": "isolamento", **{f"p{i}": None for i in range(9)}}
        descritores_poucos_b = {"funcao": "isolamento"}
        descritores_muitos = {"funcao": "isolamento", **{f"p{i}": i for i in range(9)}}
        poucos_comparaveis_a = morfema_com_descritor(
            "a", DominioNatural.MINERAL, descritores_poucos_a
        )
        poucos_comparaveis_b = morfema_com_descritor(
            "b", DominioNatural.MINERAL, descritores_poucos_b
        )
        muitos_comparaveis_a = morfema_com_descritor(
            "c", DominioNatural.MINERAL, descritores_muitos
        )
        muitos_comparaveis_b = morfema_com_descritor(
            "d", DominioNatural.MINERAL, descritores_muitos
        )

        assert extrator._funcao_equivalente(poucos_comparaveis_a, poucos_comparaveis_b)
        assert extrator._funcao_equivalente(muitos_comparaveis_a, muitos_comparaveis_b)
        assert extrator._calcular_similaridade_funcional(
            poucos_comparaveis_a, poucos_comparaveis_b
        ) == pytest.approx(0.98)
        assert isinstance(
            extrator._calcular_similaridade_funcional(
                muitos_comparaveis_a, muitos_comparaveis_b
            ),
            float,
        )
