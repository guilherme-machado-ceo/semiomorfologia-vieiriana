"""
Testes baseados em propriedades (Hypothesis) subordinados à
PANV-CORE-SPEC-v1.0. Hypothesis é dependência de desenvolvimento
(``requirements-dev.txt``) e roda no CI remoto; sem ela, o módulo é ignorado.

São evidência empírica com geração aleatória reprodutível (perfil ``ci``,
``derandomize=True``), não prova matemática.
"""
import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings, strategies as st  # noqa: E402

from semiomorfologia.motor import circularidade as circ  # noqa: E402
from semiomorfologia.motor import operadores as op  # noqa: E402
from semiomorfologia.motor.hylomorphism import HylomorphismEngine  # noqa: E402
from semiomorfologia.motor.mapreduce_engine import MapReduceEngine  # noqa: E402

settings.register_profile("ci", max_examples=300, derandomize=True, deadline=None,
                          suppress_health_check=[HealthCheck.too_slow])
settings.load_profile("ci")

token = st.sampled_from(["a", "b", "c", "d", "A", "b,", "g"])
cadeia = st.lists(token, min_size=1, max_size=6).map(" ".join)
instancias = st.lists(cadeia, min_size=0, max_size=5)


@st.composite
def pares_com_tokens_exclusivos(draw):
    n = draw(st.integers(min_value=2, max_value=5))
    pares = []
    for i in range(n):
        ls, lc = draw(st.integers(1, 3)), draw(st.integers(1, 3))
        pares.append((" ".join(f"s{i}_{j}" for j in range(ls)),
                      " ".join(f"c{i}_{j}" for j in range(lc))))
    return pares


G_exclusivo = st.lists(st.sampled_from(["g0", "g1", "g2"]), min_size=1, max_size=3).map(" ".join)


@given(instancias)
def test_fechamento_e_estados_explicitos(insts):  # REQ-CORE-002
    r = op.contract_texto(insts)
    assert r.estado in op.ESTADOS
    assert (r.G is not None) == r.identificado
    if r.estado == op.AMBIGUO:
        assert len(r.candidatos) > 1


@given(instancias)
def test_determinismo(insts):  # REQ-CORE-003
    assert op.contract_texto(insts) == op.contract_texto(insts)


@given(instancias, st.randoms(use_true_random=False))
def test_invariancia_a_permutacoes(insts, rnd):  # REQ-CORE-004
    embaralhadas = list(insts)
    rnd.shuffle(embaralhadas)
    a, b = op.contract_texto(insts), op.contract_texto(embaralhadas)
    assert (a.estado, a.G, a.candidatos) == (b.estado, b.G, b.candidatos)


@given(instancias)
def test_G_identificado_e_fator_comum_interno(insts):  # REQ-CORE-005
    r = op.contract_texto(insts)
    if r.identificado:
        g = r.G.split()
        for e in insts:
            toks = e.split()
            assert any(toks[p:p + len(g)] == g for p in range(1, len(toks) - len(g)))


@given(G_exclusivo, pares_com_tokens_exclusivos())
def test_recuperacao_exata_sob_condicao_A(G, pares):  # REQ-CORE-015
    assert circ.condicao_suficiente_A(G, pares)
    c = circ.circularidade(G, pares)
    assert c.exata and c.garantia_exata and c.estado == "ponto_fixo_em_G"
    assert c.iteracoes[0].diferenciadores == tuple(pares)  # REQ-CORE-010


@given(G_exclusivo, pares_com_tokens_exclusivos(), st.randoms(use_true_random=False))
def test_serialize_bijecao_reversivel_e_contract_invariante(G, pares, rnd):  # REQ-CORE-013
    conj = op.expand(G, pares)
    perm = list(range(len(pares)))
    rnd.shuffle(perm)
    s = op.serialize(conj, perm)
    assert s.restaurar() == conj.superficies
    assert sorted(s.instancias) == sorted(conj.superficies)
    assert op.contract(s).G == op.contract(op.serialize(conj)).G == G


@given(G_exclusivo, pares_com_tokens_exclusivos())
def test_idempotencia_sob_condicao_A(G, pares):  # REQ-CORE-017
    g1 = circ.recuperar_um_ciclo(G, pares).G
    assert circ.recuperar_um_ciclo(g1, pares).G == g1 == G


@given(G_exclusivo, pares_com_tokens_exclusivos(),
       st.lists(st.sampled_from(["x", "y"]), min_size=1, max_size=2).map(" ".join))
def test_lema1_obstrucao(G, pares, x):  # REQ-CORE-016
    pares = [(f"{s} {x}", c) for s, c in pares]
    assert circ.diagnosticar_identificacao(G, pares)["obstrucao_lema1"]
    assert not circ.circularidade(G, pares).exata


@given(st.integers(1, 6), pares_com_tokens_exclusivos())
def test_terminacao(max_iter, pares):  # REQ-CORE-017
    c = circ.circularidade("g", [(f"{s} x", f"y {c}") for s, c in pares],
                           circ.ConfigCircularidade(max_iter=max_iter))
    assert 1 <= len(c.iteracoes) <= max_iter


@given(st.lists(st.tuples(cadeia, cadeia), min_size=1, max_size=4), cadeia)
@settings(max_examples=150)
def test_consistencia_hylomorphism_mapreduce(pares, G):  # REQ-CORE-018
    h = HylomorphismEngine().hylomorphism(G, pares)
    m = MapReduceEngine(n_workers=2).mapreduce(G, pares)
    assert (h["G_recuperado"], h["estado"], h["invariante"]) == (m["G"], m["estado"], m["invariante"])


@given(st.one_of(st.text(max_size=5), st.integers(), st.floats(allow_nan=True)))
def test_rejeicao_de_entradas_invalidas(valor):  # REQ-CORE-001
    with pytest.raises(op.ErroOperador):
        op.contract_texto(valor if isinstance(valor, str) else [valor, "a g b"])
