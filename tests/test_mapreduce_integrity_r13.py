"""Regressões R-13 para a integridade de EXPAND e CONTRACT."""
from concurrent.futures import ThreadPoolExecutor as ExecutorReal
from dataclasses import FrozenInstanceError
from threading import Event
from types import SimpleNamespace

import pytest

import semiomorfologia.motor.mapreduce_engine as mapreduce_engine
from semiomorfologia.motor.mapreduce_engine import ErroExpansao, MapReduceEngine


PARES = [("primeiro", "um"), ("segundo", "dois"), ("terceiro", "tres")]


def _executor_observado(ordem_conclusao, segundo_future_concluido, liberar_primeiro):
    class ExecutorObservado(ExecutorReal):
        def submit(self, func, /, *args, **kwargs):
            futuro = super().submit(func, *args, **kwargs)
            indice = args[0]

            def registrar_conclusao(_futuro):
                ordem_conclusao.append(indice)
                if indice == 1:
                    segundo_future_concluido.set()
                    liberar_primeiro.set()

            futuro.add_done_callback(registrar_conclusao)
            return futuro

    return ExecutorObservado


def _falha_no_primeiro(s, _g, _c):
    if s == "primeiro":
        raise ValueError("falha inicial")
    return f"instancia:{s}"


@pytest.mark.parametrize("workers", [1, 3])
def test_falha_unica_usa_contrato_estruturado(workers):
    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=_falha_no_primeiro, n_workers=workers).map_expand("G", PARES)

    erro = capturada.value
    assert len(erro.falhas) == 1
    assert erro.falhas[0].indice == 0
    assert erro.falhas[0].s == "primeiro"
    assert erro.falhas[0].c == "um"
    assert erro.falhas[0].tipo_excecao == "ValueError"
    assert erro.falhas[0].mensagem == "falha inicial"
    assert isinstance(erro.falhas[0].excecao, ValueError)
    assert erro.parciais == (None, "instancia:segundo", "instancia:terceiro")


def test_coleta_todas_as_falhas_ordenadas_e_alinhadas():
    chamadas = []

    def compor(s, _g, _c):
        chamadas.append(s)
        if s in {"primeiro", "terceiro"}:
            raise LookupError(f"falha:{s}")
        return f"instancia:{s}"

    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=compor, n_workers=1).map_expand("G", PARES)

    erro = capturada.value
    assert chamadas == ["primeiro", "segundo", "terceiro"]
    assert [falha.indice for falha in erro.falhas] == [0, 2]
    assert erro.parciais == (None, "instancia:segundo", None)


def test_todas_as_expansoes_falham_sem_produzir_instancias():
    def compor(s, _g, _c):
        raise RuntimeError(s)

    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=compor, n_workers=3).map_expand("G", PARES)

    erro = capturada.value
    assert [falha.indice for falha in erro.falhas] == [0, 1, 2]
    assert erro.parciais == (None, None, None)


def test_preserva_excecao_e_encadeia_a_primeira_por_ordem_de_entrada():
    excecoes = {}

    def compor(s, _g, _c):
        erro = RuntimeError(f"problema:{s}")
        excecoes[s] = erro
        raise erro

    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=compor, n_workers=3).map_expand("G", PARES)

    erro = capturada.value
    assert erro.falhas[0].excecao is excecoes["primeiro"]
    assert erro.__cause__ is excecoes["primeiro"]


def test_primeira_causa_nao_depende_da_ordem_de_conclusao(monkeypatch):
    liberar_primeiro = Event()
    primeiro_iniciou = Event()
    segundo_future_concluido = Event()
    ordem_conclusao = []
    causas = {}
    monkeypatch.setattr(
        mapreduce_engine,
        "ThreadPoolExecutor",
        _executor_observado(
            ordem_conclusao, segundo_future_concluido, liberar_primeiro
        ),
    )

    def compor(s, _g, _c):
        if s == "primeiro":
            primeiro_iniciou.set()
            assert liberar_primeiro.wait(timeout=1)
            erro = ValueError("primeiro")
        else:
            assert primeiro_iniciou.wait(timeout=1)
            erro = ValueError("segundo")
        causas[s] = erro
        raise erro

    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=compor, n_workers=2).map_expand(
            "G", PARES[:2], n_workers=2
        )

    assert segundo_future_concluido.is_set()
    assert ordem_conclusao == [1, 0]
    assert [falha.indice for falha in capturada.value.falhas] == [0, 1]
    assert capturada.value.__cause__ is causas["primeiro"]


@pytest.mark.parametrize("workers", [1, 3])
def test_baseexception_e_propagada_sem_registro_ordinario(workers):
    class InterrupcaoDeTeste(BaseException):
        pass

    def compor(s, _g, _c):
        if s == "primeiro":
            raise InterrupcaoDeTeste()
        return s

    with pytest.raises(InterrupcaoDeTeste):
        MapReduceEngine(compor=compor, n_workers=workers).map_expand("G", PARES)


def test_ordem_original_e_preservada_quando_threads_concluem_fora_de_ordem(monkeypatch):
    liberar_primeiro = Event()
    primeiro_iniciou = Event()
    segundo_future_concluido = Event()
    ordem_conclusao = []
    monkeypatch.setattr(
        mapreduce_engine,
        "ThreadPoolExecutor",
        _executor_observado(
            ordem_conclusao, segundo_future_concluido, liberar_primeiro
        ),
    )

    def compor(s, _g, _c):
        if s == "primeiro":
            primeiro_iniciou.set()
            assert liberar_primeiro.wait(timeout=1)
        else:
            assert primeiro_iniciou.wait(timeout=1)
        return f"instancia:{s}"

    resultado = MapReduceEngine(compor=compor, n_workers=2).map_expand(
        "G", PARES[:2], n_workers=2
    )

    assert segundo_future_concluido.is_set()
    assert ordem_conclusao == [1, 0]
    assert resultado == ["instancia:primeiro", "instancia:segundo"]


def test_caminhos_sequencial_e_paralelo_sao_equivalentes_no_sucesso():
    def compor(s, g, c):
        return f"{s}|{g}|{c}"

    sequencial = MapReduceEngine(compor=compor, n_workers=1).map_expand("G", PARES)
    paralelo = MapReduceEngine(compor=compor, n_workers=3).map_expand("G", PARES)

    assert paralelo == sequencial


def test_caminhos_sequencial_e_paralelo_sao_equivalentes_na_falha():
    def compor(s, _g, _c):
        if s != "segundo":
            raise ValueError(s)
        return s

    erros = []
    for workers in (1, 3):
        with pytest.raises(ErroExpansao) as capturada:
            MapReduceEngine(compor=compor, n_workers=workers).map_expand("G", PARES)
        erros.append(capturada.value)

    assert [(f.indice, f.tipo_excecao, f.mensagem) for f in erros[0].falhas] == [
        (f.indice, f.tipo_excecao, f.mensagem) for f in erros[1].falhas
    ]
    assert erros[0].parciais == erros[1].parciais == (None, "segundo", None)


def test_registro_e_colecoes_de_falha_sao_estruturalmente_imutaveis():
    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=_falha_no_primeiro).map_expand("G", PARES, n_workers=1)

    erro = capturada.value
    assert isinstance(erro.falhas, tuple)
    assert isinstance(erro.parciais, tuple)
    with pytest.raises(FrozenInstanceError):
        erro.falhas[0].indice = 99


def test_mapreduce_nao_reduz_resultados_parciais(monkeypatch):
    engine = MapReduceEngine(compor=_falha_no_primeiro, n_workers=3)

    def nao_deve_reduzir(_instancias):
        pytest.fail("CONTRACT não deve executar após falha em EXPAND")

    monkeypatch.setattr(engine, "reduce_contract", nao_deve_reduzir)
    with pytest.raises(ErroExpansao):
        engine.mapreduce("G", PARES)


def test_erro_de_expansao_impede_conclusao_de_invariancia():
    with pytest.raises(ErroExpansao):
        MapReduceEngine(compor=_falha_no_primeiro).mapreduce("G", PARES)


def test_contratos_de_entrada_vazia():
    engine = MapReduceEngine()

    assert engine.map_expand("G", []) == []
    assert engine.reduce_contract([]) == {"G": "", "n": 0, "metadados": []}
    with pytest.raises(ValueError, match="ao menos um par"):
        engine.mapreduce("G", [])


def test_um_unico_par_valido_preserva_retorno_publico():
    resultado = MapReduceEngine(n_workers=1).map_expand("G", [("S", "C")])
    assert resultado == ["S G C"]


def test_resultado_de_tipo_incompativel_vira_falha_estrutural():
    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=lambda _s, _g, _c: 7).map_expand(
            "G", [("S", "C")], n_workers=1
        )

    falha = capturada.value.falhas[0]
    assert falha.tipo_excecao == "TypeError"
    assert isinstance(falha.excecao, TypeError)
    assert capturada.value.parciais == (None,)


def test_string_valida_com_prefixo_erro_e_preservada_literalmente():
    resultado = MapReduceEngine(compor=lambda _s, _g, _c: "ERRO: evidência válida").map_expand(
        "G", [("S", "C")]
    )
    assert resultado == ["ERRO: evidência válida"]


def test_instancias_duplicadas_legitimas_sao_preservadas():
    resultado = MapReduceEngine(compor=lambda _s, _g, _c: "duplicada").map_expand("G", PARES)
    assert resultado == ["duplicada", "duplicada", "duplicada"]


def test_reducao_sem_invariante_nao_consulta_backend_semantico(monkeypatch):
    # A aproximação semântica deixou de existir em CONTRACT
    # (PANV-MATH-CORRECTION-01): sem invariante, o estado é explícito e
    # nenhuma instância é promovida a G.
    class MotorQueFalha:
        def vetorizar(self, _instancia):
            raise OSError("backend indisponível")

    monkeypatch.setitem(
        __import__("sys").modules,
        "semiomorfologia.similaridade.semantica",
        SimpleNamespace(MotorSemantico=MotorQueFalha),
    )

    resultado = MapReduceEngine().reduce_contract(["alfa", "beta"])
    assert resultado["G"] == ""
    assert resultado["estado"] == "sem_invariante"


@pytest.mark.parametrize("workers", [1, 3])
def test_excecao_sem_string_ainda_permite_coletar_todos_os_diagnosticos(workers):
    class ExcecaoSemMensagem(RuntimeError):
        def __str__(self):
            raise RuntimeError("string indisponível")

    original = ExcecaoSemMensagem()
    chamadas = []

    def compor(s, _g, _c):
        chamadas.append(s)
        if s == "primeiro":
            raise original
        if s == "terceiro":
            raise ValueError("falha final")
        return "instancia válida"

    with pytest.raises(ErroExpansao) as capturada:
        MapReduceEngine(compor=compor, n_workers=workers).map_expand("G", PARES)

    erro = capturada.value
    assert sorted(chamadas) == ["primeiro", "segundo", "terceiro"]
    assert [falha.indice for falha in erro.falhas] == [0, 2]
    assert erro.falhas[0].mensagem == "<mensagem indisponível>"
    assert erro.falhas[0].excecao is original
    assert erro.__cause__ is original
