"""
PANV-ENGINEERING-BASELINE-01 — cobertura dos achados REV e verificação
exaustiva em domínios finitos pequenos.

Requisitos: docs/specifications/PANV-CORE-SPEC-v1.0.md. Os testes exaustivos
cobrem *todos* os casos do domínio finito declarado em cada teste; fora dele
são evidência empírica, não prova.
"""
import itertools

import numpy as np
import pytest

from semiomorfologia.avaliacao.fame import DIMENSOES, AvaliadorFAME
from semiomorfologia.motor import circularidade as circ
from semiomorfologia.motor import operadores as op
from semiomorfologia.motor.hylomorphism import HylomorphismEngine
from semiomorfologia.motor.invariante import extrair_invariante
from semiomorfologia.motor.mapreduce_engine import MapReduceEngine
from semiomorfologia.similaridade.csi import CSICalculador
from semiomorfologia.similaridade.tap_pan import TAPPAN


# --- REV-01: CONTRACT textual × segmentado ------------------------------------

def test_rev01_segmentado_aplica_definicao2_e_parametro_alternativo():
    seg = [op.InstanciaSegmentada("o trigo", "caiu", "nos espinhos"),
           op.InstanciaSegmentada("o trigo", "caiu", "nas pedras")]
    assert op.contract_segmentado(seg).estado == op.SEM_INVARIANTE
    assert op.contract_texto(["o trigo caiu nos espinhos", "o trigo caiu nas pedras"]
                             ).estado == op.SEM_INVARIANTE
    alt = op.contract_segmentado(seg, exigir_variacao_S=False)
    assert alt.estado == op.IDENTIFICADO and alt.G == "caiu"


def test_rev01_segmentado_aplica_definicao4_e_proposicao3():
    vazio = [op.InstanciaSegmentada("", "g", "b"), op.InstanciaSegmentada("c", "g", "d")]
    assert "Definição 4" in op.contract_segmentado(vazio).motivo
    iguais = [op.InstanciaSegmentada("a", "g", "b"), op.InstanciaSegmentada("a", None, "b")]
    assert op.contract_segmentado(iguais).estado == op.NAO_IDENTIFICAVEL


def test_rev01_reducao_segmentada_nao_e_apresentada_como_descoberta():
    seg = [op.InstanciaSegmentada("a", "g", "b"), op.InstanciaSegmentada("c", "g", "d")]
    r = op.contract_segmentado(seg)
    assert r.modo == op.REDUCAO_SEGMENTADA and "não inferência" in r.motivo
    assert op.contract_texto(["a g b", "c g d"]).modo == op.INFERENCIA_TEXTUAL


# --- REV-06 / REV-07: SERIALIZE e validação de entradas ------------------------

@pytest.mark.parametrize("ordem", [[0.0, 1.0], [True, False], ["0", "1"], "01", [0, 1.5]])
def test_rev06_serialize_rejeita_indices_nao_inteiros(ordem):
    with pytest.raises(op.ErroOperador):
        op.serialize(["a g b", "c g d"], ordem)


def test_rev06_serialize_aceita_inteiros_numpy_sem_coercao_de_tipo_externo():
    s = op.serialize(["a g b", "c g d"], [np.int64(1), np.int64(0)])
    assert s.permutacao == (1, 0) and all(type(i) is int for i in s.permutacao)


@pytest.mark.parametrize("chamada", [
    lambda: op.contract_texto("a g b"),
    lambda: op.contract("a g b"),
    lambda: op.abstract("a g b"),
    lambda: op.serialize("a g b"),
    lambda: op.expand("g", "ab"),
    lambda: op.contract_segmentado("ab"),
    lambda: op.abstract(["a g b", "c g d"], P="x"),
    lambda: extrair_invariante("a g b"),
    lambda: HylomorphismEngine().abstract("a g b"),
])
def test_rev07_cadeia_isolada_e_rejeitada_nos_pontos_de_entrada(chamada):
    with pytest.raises(op.ErroOperador):
        chamada()


@pytest.mark.parametrize("chamada", [
    lambda: MapReduceEngine().map_expand("g", "ab"),
    lambda: HylomorphismEngine().hylomorphism("g", "ab"),
    lambda: TAPPAN().executar("abc", ["a"], ["b"]),
    lambda: CSICalculador(n_bootstrap=5).calcular("abc"),
])
def test_rev07_cadeia_isolada_e_rejeitada_nos_motores(chamada):
    with pytest.raises(ValueError):
        chamada()


# --- REV-08: EXPAND e garantias condicionadas ---------------------------------

@pytest.mark.parametrize("par", [("", "b"), ("a", " "), ("a",), ("a", 1)])
def test_rev08_expand_rejeita_pares_fora_da_definicao4(par):
    with pytest.raises(op.ErroOperador):
        op.expand("g", [par])


def test_rev08_garantia_so_sob_condicao_suficiente():
    com_A = circ.circularidade("g", [("s1", "c1"), ("s2", "c2")])
    sem_A = circ.circularidade("g", [("a x", "b"), ("c x", "d")])
    assert com_A.garantia_exata and com_A.exata
    assert not sem_A.garantia_exata and not sem_A.exata
    h = HylomorphismEngine().hylomorphism("g", [("a x", "b"), ("c x", "d")])
    assert h["garantia_exata"] is False


# --- REV-09: FAME ----------------------------------------------------------------

def test_rev09_media_harmonica_sem_arredondamento_intermediario():
    valores = [0.123456, 0.654321, 0.999999, 0.5, 0.333333, 0.876543]
    r = AvaliadorFAME().avaliar(0.5, dict(zip(DIMENSOES, valores)))
    assert r["fame"] == 6 / sum(1 / v for v in valores)  # igualdade exata em ponto flutuante
    assert r["analogia"] == 0.123456


# --- REV-04 / REV-05: CSI ----------------------------------------------------------

@pytest.mark.parametrize("emb", [
    np.ones((3, 4)),                       # cardinalidade (2 instâncias)
    np.ones(4),                            # dimensionalidade
    np.ones((2, 0)),                       # d = 0
    np.array([[1.0, np.nan], [0.0, 1.0]]),  # não finito
    [["a", "b"], ["c", "d"]],               # formato
])
def test_rev04_csi_valida_embeddings(emb):
    with pytest.raises(ValueError):
        CSICalculador(n_bootstrap=5).calcular(["a b", "c d"], embeddings=emb)


def test_rev04_csi_rejeita_espacos_incompativeis():
    emb = np.eye(2)
    with pytest.raises(ValueError):
        CSICalculador(n_bootstrap=5).calcular(["a b", "c d"], embeddings=emb,
                                              vetorizar=lambda t: [1.0, 0.0, 0.0])


def test_rev04_csi_centroide_degenerado_e_insuficiente():
    emb = np.array([[1.0, 0.0], [-1.0, 0.0]])
    r = CSICalculador(n_bootstrap=5).calcular(["a b", "c d"], embeddings=emb,
                                              vetorizar=lambda t: [1.0, 0.0])
    assert r.estado == "evidencia_insuficiente" and r.significativo is None
    assert "degenerado" in r.motivo


def test_rev05_csi_reporta_nivel_nominal_e_valor_p_monte_carlo():
    insts = ["s0 g h c0", "s1 g h c1", "s2 g h c2"]
    r = CSICalculador(n_bootstrap=50).calcular(insts)
    assert r.nivel_nominal == pytest.approx(0.25)
    assert 0 < r.p_monte_carlo <= 1


# --- REV-02 / REV-03 / REV-12: delimitação dos componentes estatísticos -------------

def test_rev02_contraexemplo_etapa1_nao_discrimina_controle_negativo():
    """Limitação científica reproduzida: com ε₁ = 0,15, a etapa 1 é satisfeita por
    instâncias sem invariante. Mantida como questão científica (backlog)."""
    r = TAPPAN().executar(["gato preto dorme", "bicicleta azul corre",
                           "telescopio velho brilha", "sopa quente esfria"],
                          ["gato", "bicicleta", "telescopio", "sopa"],
                          ["dorme", "corre", "brilha", "esfria"], n_bootstrap=20)
    assert r.G_identificado is None and r.etapa1_estado == "satisfeita"


def test_rev03_verossimilhanca_usa_N_igual_n_vezes_d():
    emb = np.random.RandomState(1).normal(size=(4, 3))
    r = TAPPAN()._criterios_informacao(10.0, 12, 4)
    assert r["aic"] == pytest.approx(2 * 4 + 12 * np.log(10.0 / 12))
    assert r["bic"] == pytest.approx(4 * np.log(12) + 12 * np.log(10.0 / 12))
    assert r["aicc"] == pytest.approx(r["aic"] + 2 * 4 * 5 / (12 - 4 - 1))
    from semiomorfologia.similaridade.tap_pan import ResultadoTAPPAN
    res = ResultadoTAPPAN()
    TAPPAN()._etapa4_benchmark(["x"] * 4, emb, res)
    rss = float(np.sum((emb - emb.mean(axis=0)) ** 2))
    assert res.etapa4_aic_pan == pytest.approx(2 * 4 + 12 * np.log(rss / 12))


def test_rev12_nao_rejeicao_nao_e_evidencia_positiva():
    from semiomorfologia.similaridade.tap_pan import ResultadoTAPPAN
    r = ResultadoTAPPAN()
    S, C = ["a", "b"] * 20, ["x"] * 10 + ["y"] * 10 + ["x"] * 10 + ["y"] * 10
    TAPPAN()._etapa2_independencia(S, C, r)
    assert r.etapa2_interpretacao == "nao_rejeicao"
    assert "não é evidência positiva" in r.etapa2_motivo


# --- verificação exaustiva em domínios finitos -----------------------------------

ALFABETO = ("a", "b", "c")


def _cadeias(max_len):
    for n in range(1, max_len + 1):
        for toks in itertools.product(ALFABETO, repeat=n):
            yield " ".join(toks)


def test_exaustivo_invariancia_a_permutacao_n2():
    """Todos os 7 140 pares não ordenados de cadeias distintas sobre {a,b,c} com 1 a 4
    tokens (120 cadeias): CONTRACT(e1, e2) = CONTRACT(e2, e1)."""
    cadeias = list(_cadeias(4))
    for e1, e2 in itertools.combinations(cadeias, 2):
        r1, r2 = op.contract_texto([e1, e2]), op.contract_texto([e2, e1])
        assert (r1.estado, r1.G, r1.candidatos) == (r2.estado, r2.G, r2.candidatos)


def test_exaustivo_correcao_do_resultado_identificado_n2():
    """Todo G identificado é fator comum com ocorrência interna em cada instância
    e nenhum fator elegível estritamente maior o contém (Defs. 1, 2, 4)."""
    from semiomorfologia.motor.identificacao import candidatos, elegivel, ocorrencias_internas
    cadeias = list(_cadeias(4))
    for e1, e2 in itertools.combinations(cadeias, 2):
        r = op.contract_texto([e1, e2])
        seqs = [e1.split(), e2.split()]
        if r.identificado:
            f = tuple(r.G.split())
            assert all(ocorrencias_internas(s, f) for s in seqs)
            assert elegivel(seqs, f, True) and candidatos(seqs) == [f]
        assert (r.G is not None) == r.identificado


def _pares_exclusivos(ls, lc):
    return [(" ".join(f"s{i}_{j}" for j in range(ls[i])),
             " ".join(f"c{i}_{j}" for j in range(lc[i]))) for i in range(len(ls))]


def _casos_condicao_A():
    """G ∈ {g, g h}; n ∈ {2, 3}; Sᵢ e Cᵢ com 1 ou 2 tokens exclusivos (todos os casos)."""
    for G, n in itertools.product(("g", "g h"), (2, 3)):
        tamanhos = list(itertools.product([1, 2], repeat=n))
        for ls, lc in itertools.product(tamanhos, repeat=2):
            yield G, _pares_exclusivos(ls, lc)


def test_exaustivo_condicao_suficiente_A():
    """Recuperação exata em todos os casos do domínio finito (Proposição auxiliar A)."""
    casos = list(_casos_condicao_A())
    assert len(casos) == 2 * (4 ** 2 + 8 ** 2)
    for G, pares in casos:
        assert circ.condicao_suficiente_A(G, pares)
        c = circ.circularidade(G, pares)
        assert c.exata and c.estado == "ponto_fixo_em_G"


def test_exaustivo_lema1_sufixo_comum():
    """Sᵢ = sᵢ' ⊗ x com x ∈ {x, x y}, sᵢ' exclusivos de 1 ou 2 tokens: a recuperação
    exata é impossível e o diagnóstico acusa a obstrução (Lema 1)."""
    for x in ("x", "x y"):
        for ls in itertools.product([1, 2], repeat=2):
            pares = [(" ".join(f"s{i}_{j}" for j in range(ls[i])) + " " + x, f"c{i}")
                     for i in range(2)]
            assert circ.diagnosticar_identificacao("g", pares)["obstrucao_lema1"]
            assert not circ.circularidade("g", pares).exata


def test_exaustivo_serialize_reversivel_ate_n5():
    for n in range(1, 6):
        insts = [f"s{i} g c{i}" for i in range(n)]
        for perm in itertools.permutations(range(n)):
            s = op.serialize(insts, list(perm))
            assert s.restaurar() == tuple(insts)
            assert sorted(s.instancias) == sorted(insts)
