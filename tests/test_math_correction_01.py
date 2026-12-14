"""
PANV-MATH-CORRECTION-01 — propriedades dos operadores e dos testes estatísticos.

Cada grupo remete à definição ou proposição que o fundamenta (preprint
PANVIEIRA, Zenodo 10.5281/zenodo.20367826; docs/TEORIA.md §2.1). Os casos
sintéticos usam geradores com semente fixa; nenhuma anotação de LLM é tratada
como referência.
"""
import hashlib
import inspect
import itertools
import json
import pathlib
import random
from types import SimpleNamespace

import numpy as np
import pytest

from semiomorfologia.motor import circularidade as circ
from semiomorfologia.motor import operadores as op
from semiomorfologia.motor.hylomorphism import HylomorphismEngine
from semiomorfologia.motor.invariante import InvarianteAmbiguo, extrair_invariante
from semiomorfologia.motor.mapreduce_engine import ErroExpansao, MapReduceEngine

RAIZ = pathlib.Path(__file__).resolve().parents[1]
OC0005 = [("A natureza insensivel", "nas pedras"), ("a vegetativa", "nos espinhos"),
          ("a sensitiva", "nas aves"), ("a racional", "nos homens")]


def _instancia_com_tokens_unicos(rng, i, n_s, n_c):
    s = " ".join(f"s{i}_{j}" for j in range(n_s))
    c = " ".join(f"c{i}_{j}" for j in range(n_c))
    return s, c


def _pares_frescos(rng, n):
    return [_instancia_com_tokens_unicos(rng, i, rng.randint(1, 3), rng.randint(1, 3))
            for i in range(n)]


# --- MATH-01: CONTRACT -------------------------------------------------------

def test_condicao_suficiente_de_recuperacao_exata():
    """Proposição auxiliar A: tokens de S/C exclusivos de cada instância e
    disjuntos de G implicam CONTRACT(SERIALIZE(EXPAND(G))) = G."""
    rng = random.Random(20261214)
    for _ in range(200):
        g = " ".join(f"g{k}" for k in range(rng.randint(1, 4)))
        pares = _pares_frescos(rng, rng.randint(2, 6))
        r = op.contract(op.serialize(op.expand(g, pares)))
        assert r.estado == op.IDENTIFICADO and r.G == g
        assert r.diferenciadores == tuple(pares)  # preprint: S e C preservados como metadados


def test_lema1_sufixo_comum_de_S_impede_recuperacao_exata():
    rng = random.Random(7)
    for _ in range(100):
        x = " ".join(f"x{k}" for k in range(rng.randint(1, 2)))
        base = _pares_frescos(rng, rng.randint(2, 5))
        pares = [(f"{s} {x}", c) for s, c in base]
        diag = circ.diagnosticar_identificacao("g", pares)
        assert diag["obstrucao_lema1"]
        r = op.contract(op.serialize(op.expand("g", pares)))
        assert r.G != "g"
        assert r.G == f"{x} g"


def test_lema2_prefixo_comum_de_C_impede_recuperacao_exata():
    pares = [("a", "y b"), ("c", "y d"), ("e", "y f")]
    assert circ.diagnosticar_identificacao("g", pares)["obstrucao_lema2"]
    assert op.contract(op.serialize(op.expand("g", pares))).G == "g y"


def test_contract_invariante_a_permutacoes():
    """CONTRACT age sobre o conjunto: o resultado não depende da ordem."""
    casos = [
        ["Uma parte do trigo caiu entre espinhos", "Outra parte caiu sobre pedras",
         "Outra parte caiu no caminho"],
        ["a X b Y c", "d Y e X f"],
        list(op.expand("o perseguiu", OC0005).superficies),
    ]
    for insts in casos:
        resultados = {(r.estado, r.G, r.candidatos) for r in
                      (op.contract_texto(list(p)) for p in itertools.permutations(insts))}
        assert len(resultados) == 1


def test_ambiguidade_explicita_sem_escolha_arbitraria():
    insts = ["Uma parte do trigo caiu entre espinhos", "Outra parte caiu sobre pedras",
             "Outra parte caiu no caminho"]
    r = op.contract_texto(insts)
    assert r.estado == op.AMBIGUO and r.G is None
    assert r.candidatos == ("caiu", "parte")
    with pytest.raises(InvarianteAmbiguo):
        extrair_invariante(insts)


def test_criterio_medial_e_opcional_declarado_e_independente_da_ordem():
    insts = ["Uma parte do trigo caiu entre espinhos", "Outra parte caiu sobre pedras",
             "Outra parte caiu no caminho"]
    for p in itertools.permutations(insts):
        r = op.contract_texto(list(p), criterio="medial")
        assert (r.estado, r.G, r.criterio) == (op.IDENTIFICADO, "caiu", "medial")


def test_empate_que_dependia_da_primeira_instancia_agora_e_ambiguo():
    # O desempate anterior usava o centro da primeira instância.
    assert op.contract_texto(["a X b Y c", "d Y e X f"]).estado == op.AMBIGUO
    assert op.contract_texto(["d Y e X f", "a X b Y c"]).estado == op.AMBIGUO


@pytest.mark.parametrize("insts,motivo", [
    (["a g b"], "menos de duas"),
    (["a g b", "a g b"], "idênticas"),
])
def test_proposicao3_nao_identificavel(insts, motivo):
    r = op.contract_texto(insts)
    assert r.estado == op.NAO_IDENTIFICAVEL and motivo in r.motivo


def test_definicao2_S_constantes_e_leitura_alternativa_da_proposicao3():
    insts = ["o trigo caiu nos espinhos", "o trigo caiu nas pedras"]
    r = op.contract_texto(insts)
    assert r.estado == op.SEM_INVARIANTE and "Definição 2" in r.motivo
    alt = op.contract_texto(insts, exigir_variacao_S=False)
    assert alt.estado == op.IDENTIFICADO


def test_invariante_secundario_em_S_nao_compete_com_G():
    # "natureza" é comum a todos os Sᵢ, mas induz Sᵢ constantes ("a").
    insts = ["a natureza insensível o perseguiu nas pedras",
             "a natureza vegetativa o perseguiu nos espinhos"]
    assert op.contract_texto(insts).G == "o perseguiu"


def test_normalizacao_casefold_e_explicita():
    insts = ["A natureza O Perseguiu, nas pedras", "a vegetativa o perseguiu nos espinhos"]
    assert op.contract_texto(insts).estado != op.IDENTIFICADO or \
        op.contract_texto(insts).G != "o perseguiu"
    assert op.contract_texto(insts, normalizacao="casefold").G == "o perseguiu"
    with pytest.raises(op.ErroOperador):
        op.contract_texto(insts, normalizacao="lema")


def test_contract_segmentado():
    seg = [op.InstanciaSegmentada("A natureza insensivel", "o perseguiu", "nas pedras"),
           op.InstanciaSegmentada("a vegetativa", None, "nos espinhos")]
    r = op.contract_segmentado(seg)
    assert (r.estado, r.G) == (op.IDENTIFICADO, "o perseguiu")
    div = op.contract_segmentado([op.InstanciaSegmentada("a", "g", "b"),
                                  op.InstanciaSegmentada("c", "h", "d")])
    assert div.estado == op.SEM_INVARIANTE and div.candidatos == ("g", "h")
    elid = op.contract_segmentado([op.InstanciaSegmentada("a", None, "b"),
                                   op.InstanciaSegmentada("c", None, "d")])
    assert elid.estado == op.NAO_IDENTIFICAVEL


def test_contrato_legado_extrair_invariante():
    assert extrair_invariante(["alfa beta", "gama delta"]) == ""
    assert extrair_invariante(["a g b"]) == ""
    assert extrair_invariante(list(op.expand("o perseguiu", OC0005).superficies)) == "o perseguiu"


# --- MATH-01: EXPAND e consistência entre motores ----------------------------

def test_expand_valida_dominio_e_preserva_repeticoes():
    with pytest.raises(op.ErroOperador):
        op.expand("  ", [("a", "b")])
    with pytest.raises(op.ErroOperador):
        op.expand("g", [])
    with pytest.raises(TypeError):
        op.expand("g", [("a", "b")], compor=lambda s, g, c: 1)
    conj = op.expand("g", [("a", "b"), ("a", "b")])
    assert conj.superficies == ("a g b", "a g b")


def test_unfold_usa_a_mesma_politica_de_falhas_do_mapreduce():
    def compor(s, g, c):
        if s == "b":
            raise RuntimeError("falha")
        return f"{s} {g} {c}"
    with pytest.raises(ErroExpansao) as hylo:
        HylomorphismEngine(compor=compor).unfold("g", [("a", "x"), ("b", "y")])
    with pytest.raises(ErroExpansao) as mr:
        MapReduceEngine(compor=compor, n_workers=1).map_expand("g", [("a", "x"), ("b", "y")])
    assert [f.indice for f in hylo.value.falhas] == [f.indice for f in mr.value.falhas] == [1]


@pytest.mark.parametrize("g,pares", [
    ("o perseguiu", OC0005),
    ("g", [("a x", "b"), ("c x", "d")]),
    ("caiu", [("Uma parte do trigo", "entre espinhos"), ("Outra parte", "sobre pedras")]),
    ("g", [("a", "b"), ("a", "b")]),
])
def test_hylomorphism_e_mapreduce_concordam(g, pares):
    h = HylomorphismEngine().hylomorphism(g, pares)
    m = MapReduceEngine(n_workers=2).mapreduce(g, pares)
    assert (h["G_recuperado"], h["estado"], h["invariante"]) == (m["G"], m["estado"], m["invariante"])


def test_reduce_contract_nao_usa_backend_semantico(monkeypatch):
    class MotorQueNaoDeveSerUsado:
        def __init__(self, *a, **k):
            raise AssertionError("CONTRACT não pode recorrer a aproximação semântica")
    monkeypatch.setitem(__import__("sys").modules, "semiomorfologia.similaridade.semantica",
                        SimpleNamespace(MotorSemantico=MotorQueNaoDeveSerUsado))
    r = MapReduceEngine().reduce_contract(["alfa", "beta"])
    assert r["G"] == "" and r["estado"] == op.SEM_INVARIANTE


# --- MATH-02: ABSTRACT -------------------------------------------------------

def test_abstract_aplica_P_e_verifica_proposicao2():
    insts = list(op.expand("o perseguiu", OC0005).superficies) + ["intrusa sem padrão"]
    r = op.abstract(insts, P=[lambda e: "perseguiu" in e])
    assert r.rejeitadas == (4,) and r.aceitas == (0, 1, 2, 3)
    assert r.G == "o perseguiu"
    assert r.abstracoes == ("o perseguiu",) * 4
    assert r.equivalencia_generica


def test_abstract_recupera_realizacoes_por_instancia_com_normalizacao():
    insts = ["A natureza O Perseguiu nas pedras", "a vegetativa o perseguiu nos espinhos"]
    r = op.abstract(insts, politica=op.Politica("casefold"))
    assert r.abstracoes == ("O Perseguiu", "o perseguiu")
    assert r.equivalencia_generica


def test_abstract_restricao_deve_ser_booleana():
    with pytest.raises(op.ErroOperador):
        op.abstract(["a g b", "c g d"], P=[lambda e: "sim"])


def test_hylomorphism_abstract_sem_fallback_silencioso():
    with pytest.raises(op.InvarianteNaoIdentificado):
        HylomorphismEngine().abstract(["alfa", "beta"])
    with pytest.raises(InvarianteAmbiguo):
        HylomorphismEngine().abstract(["a X b Y c", "d Y e X f"])
    fonte = inspect.getsource(HylomorphismEngine)
    assert "except Exception" not in fonte


def test_kmeans_e_rotulado_como_candidato():
    from semiomorfologia.motor.abstract_kmeans import AbstractKMeans
    r = AbstractKMeans(k=1).abstract(list(op.expand("o perseguiu", OC0005).superficies))
    assert r["natureza"].startswith("candidato") and r["G"] == r["candidato"]


# --- MATH-03: SERIALIZE ------------------------------------------------------

def test_serialize_padrao_e_ordem_de_geracao():
    conj = op.expand("g", [("a", "b"), ("c", "d"), ("e", "f")])
    s = op.serialize(conj)
    assert s.instancias == conj.superficies and s.criterio == "ordem_de_geracao"
    assert s.segmentadas == conj.segmentadas


def test_serialize_e_bijecao_reversivel():
    conj = op.expand("g", [("a", "b"), ("c", "d"), ("e", "f")])
    for perm in itertools.permutations(range(3)):
        s = op.serialize(conj, list(perm))
        assert sorted(s.instancias) == sorted(conj.superficies)
        assert s.restaurar() == conj.superficies
        assert op.contract(s).G == "g"
    por_chave = op.serialize(conj, ordem=lambda e: e[::-1])
    assert por_chave.criterio == "chave" and por_chave.restaurar() == conj.superficies


def test_serialize_rejeita_ordem_que_nao_e_permutacao():
    with pytest.raises(op.ErroOperador):
        op.serialize(["a g b", "c g d"], [0, 0])


# --- MATH-04: circularidade e composição -------------------------------------

def test_circularidade_oc0005_ponto_fixo_em_G():
    c = circ.circularidade("o perseguiu", OC0005)
    assert c.estado == "ponto_fixo_em_G" and c.exata
    assert c.recuperacao == "recuperacao_exata"
    assert c.garantia_exata is False  # "a" e "nas" se repetem entre instâncias: A não vale


def test_contraexemplo_minimo_de_divergencia():
    c = circ.circularidade("g", [("a x", "y b"), ("c x", "y d")], circ.ConfigCircularidade(max_iter=4))
    assert c.estado == "nao_convergiu" and c.recuperacao == "recuperacao_distinta"
    assert [r.G for r in c.iteracoes] == ["x g y", "x x g y y", "x x x g y y y",
                                          "x x x x g y y y y"]
    assert c.diagnostico["obstrucao_lema1"] and c.diagnostico["obstrucao_lema2"]


def test_circularidade_termina_e_valida_iteracoes():
    for invalido in (0, -1, 1.5, True):
        with pytest.raises(op.ErroOperador):
            circ.ConfigCircularidade(max_iter=invalido)
    c = circ.circularidade("g", [("a", "b")])
    assert c.estado == c.recuperacao == "falha_de_identificacao"


def test_idempotencia_quando_a_recuperacao_e_exata():
    rng = random.Random(3)
    for _ in range(50):
        g = " ".join(f"g{k}" for k in range(rng.randint(1, 3)))
        pares = _pares_frescos(rng, rng.randint(2, 5))
        g1 = op.contract(op.serialize(op.expand(g, pares))).G
        g2 = op.contract(op.serialize(op.expand(g1, pares))).G
        assert g1 == g2 == g


def test_circularidade_nao_e_tautologica():
    """CONTRACT só vê a série: adulterar uma instância muda o resultado."""
    conj = op.expand("g0 g1", [("s0", "c0"), ("s1", "c1"), ("s2", "c2")])
    adulterada = list(conj.superficies)
    adulterada[1] = "s1 h0 h1 c1"
    assert op.contract_texto(adulterada).G != "g0 g1"


def test_renomeacao_bijetiva_de_S_e_C_preserva_G():
    insts = list(op.expand("o perseguiu", OC0005).superficies)
    mapa = {t: f"z{i}" for i, t in enumerate(sorted({t for s, c in OC0005
                                                    for t in (s + " " + c).split()}))}
    renomeadas = [" ".join(mapa.get(t, t) for t in e.split()) for e in insts]
    assert op.contract_texto(renomeadas).G == op.contract_texto(insts).G == "o perseguiu"


def test_exclusao_de_uma_instancia_preserva_G():
    """Proposição 6, etapa 3, em casos sintéticos que satisfazem as hipóteses."""
    rng = random.Random(11)
    for _ in range(50):
        pares = _pares_frescos(rng, rng.randint(3, 6))
        insts = list(op.expand("g", pares).superficies)
        for k in range(len(insts)):
            assert op.contract_texto(insts[:k] + insts[k + 1:]).G == "g"


# --- MATH-05: TAP-PAN (agregação da etapa 4) ---------------------------------

def _resultado_etapa4(nulos, aic=0.0, bic=0.0):
    from semiomorfologia.similaridade.tap_pan import ResultadoTAPPAN
    r = ResultadoTAPPAN()
    r.etapa4_aic_pan, r.etapa4_bic_pan = aic, bic
    r.etapa4_resultados_nulos = nulos
    r.etapa4_amostra_suficiente = True
    return r


@pytest.mark.parametrize("nulos,esperado", [
    ({"n1": {"aic": 1, "bic": 1}, "n2": {"aic": -1, "bic": -1}}, "nao_satisfeita"),  # 1º vence, último perde
    ({"n1": {"aic": -1, "bic": -1}, "n2": {"aic": 1, "bic": 1}}, "nao_satisfeita"),  # 1º perde, último vence
    ({"n1": {"aic": 1, "bic": 1}, "n2": {"aic": 2, "bic": 2}}, "satisfeita"),
    ({"n1": {"aic": 1, "bic": -1}}, "nao_satisfeita"),  # AIC vence, BIC não
])
def test_etapa4_exige_AIC_e_BIC_contra_todos_os_nulos(nulos, esperado):
    from semiomorfologia.similaridade.tap_pan import TAPPAN
    r = _resultado_etapa4(nulos)
    TAPPAN()._avaliar_etapa4(r)
    assert r.etapa4_estado == esperado


def test_etapa4_amostra_insuficiente():
    from semiomorfologia.similaridade.tap_pan import TAPPAN, ResultadoTAPPAN
    r = ResultadoTAPPAN()  # N = n·d = 4 <= k_PAN + 1 = 4, resíduo não nulo
    TAPPAN()._etapa4_benchmark(["x"] * 2, np.array([[1.0, 2.0], [3.0, 5.0]]), r)
    assert r.etapa4_estado == "evidencia_insuficiente"
    assert r.etapa4_aic_pan is not None  # estatística preservada como diagnóstico


def test_etapa4_residuo_nulo_e_insuficiente():
    from semiomorfologia.similaridade.tap_pan import TAPPAN, ResultadoTAPPAN
    r = ResultadoTAPPAN()
    TAPPAN()._etapa4_benchmark(["x"] * 3, np.ones((3, 4)), r)
    assert r.etapa4_estado == "evidencia_insuficiente" and "ilimitada" in r.etapa4_motivo


def test_agregacao_global_trivalente():
    from semiomorfologia.similaridade.tap_pan import TAPPAN, ResultadoTAPPAN
    t = TAPPAN()
    r = ResultadoTAPPAN()
    r.etapa1_estado = r.etapa2_estado = r.etapa3_estado = r.etapa4_estado = "satisfeita"
    assert t._calcular_aderencia(r) and r.estado == "aderente"
    r.etapa2_estado = "evidencia_insuficiente"
    assert not t._calcular_aderencia(r) and r.estado == "evidencia_insuficiente"
    r.etapa3_estado = "nao_satisfeita"
    assert not t._calcular_aderencia(r) and r.estado == "nao_aderente"


# --- MATH-06: TAP-PAN, CSI e FAME --------------------------------------------

def test_etapa2_regra_de_cochran_e_categoria_unica():
    from semiomorfologia.similaridade.tap_pan import TAPPAN, ResultadoTAPPAN
    t = TAPPAN()
    r = ResultadoTAPPAN()
    t._etapa2_independencia(list("abcd"), list("wxyz"), r)
    assert r.etapa2_estado == "evidencia_insuficiente" and r.etapa2_p_valor is not None
    r = ResultadoTAPPAN()
    t._etapa2_independencia(["a"] * 4, list("wxyz"), r)
    assert r.etapa2_estado == "evidencia_insuficiente" and r.etapa2_p_valor is None
    r = ResultadoTAPPAN()
    S, C = ["a", "b"] * 20, ["x"] * 10 + ["y"] * 10 + ["x"] * 10 + ["y"] * 10
    t._etapa2_independencia(S, C, r)
    assert r.etapa2_estado == "satisfeita"  # independência exata, amostra válida


def test_etapa3_reconstrucao_estrutural():
    from semiomorfologia.similaridade.tap_pan import TAPPAN
    pares = [(f"s{i}", f"c{i}") for i in range(5)]
    insts = list(op.expand("g0 g1", pares).superficies)
    r = TAPPAN().executar(insts, [s for s, _ in pares], [c for _, c in pares], n_bootstrap=20)
    assert r.etapa3_estado == "satisfeita"
    assert r.etapa3_G_por_exclusao == ["g0 g1"] * 5
    assert max(r.etapa3_erros) < 1e-9
    r2 = TAPPAN().executar(insts[:2], ["s0", "s1"], ["c0", "c1"], n_bootstrap=20)
    assert r2.etapa3_estado == "evidencia_insuficiente"


def test_tappan_oc0005_estados_por_etapa():
    from semiomorfologia.similaridade.tap_pan import TAPPAN
    insts = list(op.expand("o perseguiu", OC0005).superficies)
    r = TAPPAN().executar(insts, [s for s, _ in OC0005], [c for _, c in OC0005], n_bootstrap=50)
    assert r.estado != "aderente" and r.aderencia is False
    assert r.etapa3_estado == "satisfeita"
    assert r.etapa2_estado == "evidencia_insuficiente"
    assert r.etapa4_estado in ("satisfeita", "nao_satisfeita")  # N = n·d = 2048
    assert r.proveniencia_espaco["etapas_1_e_4"]["modalidade"] == "lexical_hash"


def test_csi_espaco_fixo_limiar_estrito_e_tamanho_dos_nulos(monkeypatch):
    from semiomorfologia.similaridade.csi import CSICalculador
    calc = CSICalculador(n_bootstrap=30)
    insts = ["um dois tres", "quatro cinco", "seis"]
    vistos = []
    original = calc.motor.vetorizar

    def phi(texto):
        vistos.append(len(texto.split()))
        return original(texto)
    r = calc.calcular(insts, embeddings=[original(t) for t in insts], vetorizar=phi)
    assert r.estado == "calculado" and r.n_nulos == 30
    assert vistos == [3, 2, 1] * 30  # mesmo tamanho, em tokens, de cada instância
    assert r.significativo == (r.csi > r.tau)


def test_csi_insuficiencia_explicita():
    from semiomorfologia.similaridade.csi import CSICalculador
    calc = CSICalculador(n_bootstrap=10)
    assert calc.calcular(["unica"]).estado == "evidencia_insuficiente"
    sem_phi = calc.calcular(["a b", "c d"], embeddings=np.eye(2))
    assert sem_phi.estado == "evidencia_insuficiente" and sem_phi.tau is None
    # REV-04: insuficiência não é classificação negativa
    assert sem_phi.significativo is None and sem_phi.categoria == "evidencia_insuficiente"


def test_csi_deterministico_com_proveniencia():
    from semiomorfologia.similaridade.csi import CSICalculador
    insts = list(op.expand("o perseguiu", OC0005).superficies)
    a = CSICalculador(n_bootstrap=50).calcular(insts)
    b = CSICalculador(n_bootstrap=50).calcular(insts)
    assert (a.csi, a.tau) == (b.csi, b.tau)
    assert a.proveniencia_espaco["modalidade"] == "lexical_hash"


def test_fame_nao_deriva_dimensoes_de_um_escore():
    from semiomorfologia.avaliacao.fame import AvaliadorFAME, DIMENSOES
    r = AvaliadorFAME().avaliar(0.8)
    assert r["fame"] is None and r["estado"] == "not_evaluated"
    assert all(r[d] is None for d in DIMENSOES)
    assert r["pontuacao_informada"] == 0.8


def test_fame_media_harmonica_somente_com_seis_dimensoes():
    from semiomorfologia.avaliacao.fame import AvaliadorFAME, DIMENSOES
    dims = dict(zip(DIMENSOES, [0.5, 0.5, 1.0, 1.0, 0.25, 1.0]))
    r = AvaliadorFAME().avaliar(0.5, dims)
    esperado = 6 / sum(1 / v for v in dims.values())
    assert r["fame"] == pytest.approx(esperado, abs=1e-4) and r["estado"] == "known"
    dims["novidade"] = 0.0
    assert AvaliadorFAME().avaliar(0.5, dims)["fame"] == 0.0  # zero não é descartado
    parcial = AvaliadorFAME().avaliar(0.5, {"analogia": 0.9})
    assert parcial["fame"] is None and parcial["dimensoes_avaliadas"] == ["analogia"]
    with pytest.raises(ValueError):
        AvaliadorFAME().avaliar(0.5, {"beleza": 0.9})
    with pytest.raises(ValueError):
        AvaliadorFAME().avaliar(1.5)


def test_fame_contrato_registra_grau_sem_inventar_dimensoes():
    from semiomorfologia.avaliacao.fame import AvaliadorFAME
    r = AvaliadorFAME().avaliar_contrato({"grau_similaridade": 0.7})
    assert r["grau_similaridade"] == 0.7 and r["fame"] is None


# --- integridade dos dados ---------------------------------------------------

def test_corpus_e_anotacoes_preservados_byte_a_byte():
    dados = json.loads((RAIZ / "src/semiomorfologia/web/dados/concordancia.json")
                       .read_text(encoding="utf-8"))
    registrados = dados["governanca"]["entradas_sha256"]
    locais = {
        "corpus-panvieira-wikisource-v1.json": RAIZ / "corpus/corpus-panvieira-wikisource-v1.json",
        "claude-opus55-manual-v3.jsonl": RAIZ / "corpus/anotacoes/claude-opus55-manual-v3.jsonl",
        "gemini4argon-manual-v3.jsonl": RAIZ / "corpus/anotacoes/gemini4argon-manual-v3.jsonl",
    }
    for nome, caminho in locais.items():
        bruto = caminho.read_bytes()
        # O SHA registrado refere-se aos bytes do repositório (LF). Checkouts
        # Windows com core.autocrlf=true convertem para CRLF só na cópia de
        # trabalho; qualquer outra diferença de conteúdo continua falhando.
        canonico = bruto.replace(b"\r\n", b"\n")
        assert hashlib.sha256(canonico).hexdigest() == registrados[nome]
