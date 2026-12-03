"""Contract and integration tests for typed evidence coverage."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import json

import numpy as np
import pytest

from semiomorfologia.core import CoberturaEvidencia
from semiomorfologia.core.ontologia import (
    Analogia,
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


def mineral(identificador: str, descritores: dict[str, object]) -> Morfema:
    return Morfema(
        identificador,
        DominioNatural.MINERAL,
        NivelOrganizacao.MOLECULAR,
        descritores=descritores,
    )


def analogia_legada() -> Analogia:
    fonte = mineral("fonte", {})
    alvo = mineral("alvo", {})
    return Analogia(
        fonte,
        alvo,
        TipoAnalogia.FUNCIONAL,
        0.85,
        {"funcao": "isolamento"},
        "aplicacao",
    )


class TestCoberturaEvidencia:
    def test_construcao_valida_e_cobertura_parcial(self) -> None:
        cobertura = CoberturaEvidencia(2, 5, 1)

        assert cobertura.n_comparaveis == 2
        assert cobertura.n_universo == 5
        assert cobertura.n_correspondencias == 1
        assert cobertura.cobertura == pytest.approx(0.4)

    def test_instancia_e_imutavel(self) -> None:
        cobertura = CoberturaEvidencia(1, 2)

        with pytest.raises(FrozenInstanceError):
            cobertura.n_comparaveis = 2  # type: ignore[misc]

    @pytest.mark.parametrize(
        ("n_comparaveis", "n_universo"),
        [
            (-1, 0),
            (0, -1),
            (True, 1),
            (1, False),
            (np.bool_(True), 1),
            (1, np.bool_(False)),
            (1.5, 2),
            (1, 2.5),
            (np.nan, 1),
            (1, np.inf),
        ],
    )
    def test_rejeita_contagens_invalidas(
        self, n_comparaveis: object, n_universo: object
    ) -> None:
        with pytest.raises(ValueError):
            CoberturaEvidencia(n_comparaveis, n_universo)  # type: ignore[arg-type]

    def test_rejeita_comparaveis_superiores_ao_universo(self) -> None:
        with pytest.raises(ValueError, match="n_comparaveis"):
            CoberturaEvidencia(3, 2)

    @pytest.mark.parametrize(
        "n_correspondencias", [-1, 3, True, np.bool_(False), 1.5, np.nan, np.inf]
    )
    def test_rejeita_correspondencias_invalidas(self, n_correspondencias: object) -> None:
        with pytest.raises(ValueError, match="n_correspondencias"):
            CoberturaEvidencia(2, 3, n_correspondencias)  # type: ignore[arg-type]

    def test_correspondencias_podem_nao_ser_informadas(self) -> None:
        cobertura = CoberturaEvidencia(2, 3)

        assert cobertura.n_correspondencias is None

    def test_universo_vazio_tem_cobertura_indefinida(self) -> None:
        cobertura = CoberturaEvidencia(0, 0, 0)

        assert cobertura.cobertura is None

    def test_zero_comparaveis_em_universo_nao_vazio_tem_cobertura_zero(self) -> None:
        cobertura = CoberturaEvidencia(0, 4, 0)

        assert cobertura.cobertura == 0.0

    def test_cobertura_integral(self) -> None:
        cobertura = CoberturaEvidencia(10, 10, 10)

        assert cobertura.cobertura == 1.0


class TestContratoAnalogiaComCobertura:
    def test_construcao_posicional_legada_preserva_forca_float(self) -> None:
        analogia = analogia_legada()

        assert isinstance(analogia.forca, float)
        assert analogia.cobertura_evidencia is None

    def test_construcao_nomeada_legada_preserva_cobertura_opcional(self) -> None:
        fonte = mineral("fonte", {})
        alvo = mineral("alvo", {})
        analogia = Analogia(
            fonte=fonte,
            alvo=alvo,
            tipo=TipoAnalogia.FUNCIONAL,
            forca=0.85,
        )

        assert analogia.cobertura_evidencia is None

    def test_serializacao_legada_omite_cobertura(self) -> None:
        serializado = analogia_legada().serializar()

        assert set(serializado) == {
            "fonte_id",
            "alvo_id",
            "tipo",
            "forca",
            "mapeamento",
            "aplicacao",
        }

    def test_igualdade_legada_permanece_estavel_e_cobertura_e_semantica(self) -> None:
        primeira = analogia_legada()
        segunda = analogia_legada()
        com_cobertura = Analogia(
            primeira.fonte,
            primeira.alvo,
            primeira.tipo,
            primeira.forca,
            primeira.mapeamento,
            primeira.aplicacao_industrial,
            CoberturaEvidencia(1, 1, 1),
        )

        assert primeira == segunda
        assert primeira != com_cobertura

    def test_serializa_cobertura_quando_registrada_sem_nan(self) -> None:
        analogia = analogia_legada()
        analogia = Analogia(
            analogia.fonte,
            analogia.alvo,
            analogia.tipo,
            analogia.forca,
            analogia.mapeamento,
            analogia.aplicacao_industrial,
            CoberturaEvidencia(1, 10, 1),
        )

        serializado = analogia.serializar()

        assert serializado["cobertura_evidencia"] == {
            "n_correspondencias": 1,
            "n_comparaveis": 1,
            "n_universo": 10,
            "cobertura": 0.1,
        }
        json.dumps(serializado, allow_nan=False)

    def test_serializacao_distingue_cobertura_zero_de_nao_registrada(self) -> None:
        analogia = analogia_legada()
        com_zero = Analogia(
            analogia.fonte,
            analogia.alvo,
            analogia.tipo,
            analogia.forca,
            analogia.mapeamento,
            analogia.aplicacao_industrial,
            CoberturaEvidencia(0, 10, 0),
        )

        assert "cobertura_evidencia" not in analogia.serializar()
        assert com_zero.serializar()["cobertura_evidencia"]["cobertura"] == 0.0

    def test_serializacao_de_universo_vazio_usa_null(self) -> None:
        analogia = analogia_legada()
        com_universo_vazio = Analogia(
            analogia.fonte,
            analogia.alvo,
            analogia.tipo,
            analogia.forca,
            analogia.mapeamento,
            analogia.aplicacao_industrial,
            CoberturaEvidencia(0, 0, 0),
        )

        assert com_universo_vazio.serializar()["cobertura_evidencia"]["cobertura"] is None


class TestIntegracaoCoberturaFuncionalMineral:
    def test_uma_correspondencia_em_universo_dez(self) -> None:
        descritores_a = {"funcao": "isolamento", **{f"p{i}": None for i in range(9)}}
        analogias = ExtratorMineral().extrair_funcional(
            [mineral("a", descritores_a), mineral("b", {"funcao": "isolamento"})]
        )

        assert len(analogias) == 1
        analogia = analogias[0]
        assert analogia.forca == pytest.approx(0.98)
        assert analogia.cobertura_evidencia == CoberturaEvidencia(1, 10, 1)
        assert analogia.cobertura_evidencia.cobertura == pytest.approx(0.1)

    def test_dez_correspondencias_em_universo_dez(self) -> None:
        descritores = {"funcao": "isolamento", **{f"p{i}": i for i in range(9)}}
        analogias = ExtratorMineral().extrair_funcional(
            [mineral("a", descritores), mineral("b", dict(reversed(list(descritores.items()))))]
        )

        assert len(analogias) == 1
        analogia = analogias[0]
        assert analogia.forca == pytest.approx(0.98)
        assert analogia.cobertura_evidencia == CoberturaEvidencia(10, 10, 10)
        assert analogia.cobertura_evidencia.cobertura == 1.0

    def test_mesma_forca_tem_coberturas_distintas(self) -> None:
        poucos = ExtratorMineral().extrair_funcional(
            [
                mineral("a", {"funcao": "isolamento", **{f"p{i}": None for i in range(9)}}),
                mineral("b", {"funcao": "isolamento"}),
            ]
        )[0]
        muitos_descritores = {"funcao": "isolamento", **{f"p{i}": i for i in range(9)}}
        muitos = ExtratorMineral().extrair_funcional(
            [mineral("c", muitos_descritores), mineral("d", muitos_descritores)]
        )[0]

        assert poucos.forca == pytest.approx(muitos.forca)
        assert poucos.cobertura_evidencia.cobertura == pytest.approx(0.1)
        assert muitos.cobertura_evidencia.cobertura == 1.0

    def test_correspondencias_podem_ser_inferiores_aos_comparaveis(self) -> None:
        analogias = ExtratorMineral().extrair_funcional(
            [
                mineral("a", {"funcao": "isolamento", "cor": "azul"}),
                mineral("b", {"funcao": "isolamento", "cor": "vermelho"}),
            ]
        )

        assert len(analogias) == 1
        analogia = analogias[0]
        assert analogia.cobertura_evidencia == CoberturaEvidencia(2, 2, 1)
        assert analogia.forca == pytest.approx(0.7 + 0.28 / 3)

    @pytest.mark.parametrize(
        ("descritores_a", "descritores_b"),
        [
            ({}, {}),
            ({"funcao": "isolamento"}, {}),
            ({"funcao": None}, {"funcao": None}),
        ],
        ids=["omissao_total", "omissao_em_um_lado", "none_em_ambos"],
    )
    def test_ausencia_total_de_comparaveis_nao_emite_analogia(
        self, descritores_a: dict[str, object], descritores_b: dict[str, object]
    ) -> None:
        analogias = ExtratorMineral().extrair_funcional(
            [mineral("a", descritores_a), mineral("b", descritores_b)]
        )

        assert analogias == []

    @pytest.mark.parametrize("valor", [0, False], ids=["zero", "false"])
    def test_zero_e_false_conhecidos_geram_evidencia_com_cobertura(self, valor: object) -> None:
        analogias = ExtratorMineral().extrair_funcional(
            [mineral("a", {"funcao": valor}), mineral("b", {"funcao": valor})]
        )

        assert len(analogias) == 1
        assert analogias[0].cobertura_evidencia == CoberturaEvidencia(1, 1, 1)

    def test_contagens_sao_simetricas_e_invariantes_a_ordem_de_insercao(self) -> None:
        a = mineral("a", {"funcao": "isolamento", "cor": "azul", "extra": None})
        b = mineral("b", {"cor": "vermelho", "funcao": "isolamento", "extra": None})
        extrator = ExtratorMineral()

        direta = extrator._comparacao_descritores_funcionais(a, b)
        inversa = extrator._comparacao_descritores_funcionais(b, a)

        assert direta.cobertura_evidencia == inversa.cobertura_evidencia
        assert direta.jaccard == pytest.approx(inversa.jaccard)

    def test_evidencias_independentes_permanecem_sem_cobertura_forcada(self) -> None:
        vegetal = ExtratorVegetal().extrair_heuristica(
            [
                Morfema(
                    "v1",
                    DominioNatural.VEGETAL,
                    NivelOrganizacao.CELULAR,
                    {"ambiente": "desertico"},
                ),
                Morfema(
                    "v2",
                    DominioNatural.VEGETAL,
                    NivelOrganizacao.CELULAR,
                    {"ambiente": "desertico"},
                ),
            ]
        )
        animal = ExtratorAnimal().extrair_heuristica(
            [
                Morfema(
                    "a1",
                    DominioNatural.ANIMAL,
                    NivelOrganizacao.CELULAR,
                    {"adaptacao": "voo", "filum": "A"},
                ),
                Morfema(
                    "a2",
                    DominioNatural.ANIMAL,
                    NivelOrganizacao.CELULAR,
                    {"adaptacao": "voo", "filum": "B"},
                ),
            ]
        )
        humano = ExtratorHumano().extrair_heuristica(
            [
                Morfema(
                    "h1",
                    DominioNatural.HUMANO,
                    NivelOrganizacao.CELULAR,
                    {"tipo": "biologico", "estrutura_profunda": "x"},
                ),
                Morfema(
                    "h2",
                    DominioNatural.HUMANO,
                    NivelOrganizacao.CELULAR,
                    {"tipo": "linguistico", "estrutura_profunda": "x"},
                ),
            ]
        )

        assert vegetal[0].cobertura_evidencia is None
        assert animal[0].cobertura_evidencia is None
        assert humano[0].cobertura_evidencia is None
