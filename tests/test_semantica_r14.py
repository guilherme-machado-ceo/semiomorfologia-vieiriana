"""Contratos R-14 para backends semânticos offline e espaços vetoriais."""
import builtins
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import types

import numpy as np
import pytest

from semiomorfologia.similaridade.semantica import (
    BackendIndisponivel,
    EspacoVetorial,
    MotorSemantico,
    VetorIdentificado,
    _saco_de_palavras,
    fingerprint_artefato_local,
)


def _artefato_local(diretorio: Path, peso: bytes = b"peso") -> Path:
    diretorio.mkdir()
    (diretorio / "modules.json").write_text("{}", encoding="utf-8")
    (diretorio / "config.json").write_text('{"modelo":"local"}', encoding="utf-8")
    (diretorio / "pesos.bin").write_bytes(peso)
    return diretorio


def _instalar_stub_denso(monkeypatch, dimensao=3, encode=None):
    chamadas = []

    class SentenceTransformerFalso:
        def __init__(self, caminho, *, local_files_only, trust_remote_code):
            chamadas.append((caminho, local_files_only, trust_remote_code))

        def get_sentence_embedding_dimension(self):
            return dimensao

        def encode(self, textos, *, normalize_embeddings):
            assert normalize_embeddings is True
            if encode:
                return encode(textos)
            return np.array([[1.0] + [0.0] * (dimensao - 1)])

    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        types.SimpleNamespace(SentenceTransformer=SentenceTransformerFalso),
    )
    return chamadas


def _espaco(dim=2, modalidade="embedding_denso", versao="teste/v1"):
    return EspacoVetorial(
        type="semantico",
        modalidade=modalidade,
        model_id=None,
        revision=None,
        artefato_fingerprint="sha256:teste" if modalidade == "embedding_denso" else None,
        dim=dim,
        normalizacao="l2",
        tokenizador="teste",
        hash="sha256",
        versao_representacao=versao,
        parametros={"origem": "teste", "camadas": [1, 2]},
    )


def test_backend_padrao_e_lexical_sem_importar_sentence_transformers(monkeypatch):
    monkeypatch.delitem(sys.modules, "sentence_transformers", raising=False)
    importar = builtins.__import__

    def bloquear_importacao(nome, *args, **kwargs):
        if nome == "sentence_transformers":
            pytest.fail("hash_bow não deve importar sentence-transformers")
        return importar(nome, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", bloquear_importacao)
    motor = MotorSemantico()

    assert motor.backend == "hash_bow"
    assert motor.espaco.modalidade == "lexical_hash"
    assert motor.espaco.dim == 512
    assert motor.nivel == 0


def test_hash_lexical_tem_referencia_estavel_e_documentada():
    vetor = _saco_de_palavras("alpha beta alpha")
    indice_alpha = int(hashlib.md5(b"alpha").hexdigest(), 16) % 512
    indice_beta = int(hashlib.md5(b"beta").hexdigest(), 16) % 512
    norma = (2**2 + 1**2) ** 0.5

    assert vetor[indice_alpha] == pytest.approx(2 / norma)
    assert vetor[indice_beta] == pytest.approx(1 / norma)
    assert MotorSemantico().proveniencia()["versao_representacao"] == "hash_bow/v1"
    assert MotorSemantico().proveniencia()["hash"] == "md5"


def test_hash_lexical_independe_de_pythonhashseed_em_subprocessos():
    codigo = (
        "import json; from semiomorfologia.similaridade.semantica import MotorSemantico; "
        "print(json.dumps(MotorSemantico().vetorizar('Sermão da Sexagésima')))"
    )
    ambiente = os.environ.copy()
    ambiente["PYTHONHASHSEED"] = "1"
    primeiro = subprocess.check_output([sys.executable, "-c", codigo], text=True, env=ambiente)
    ambiente["PYTHONHASHSEED"] = "999"
    segundo = subprocess.check_output([sys.executable, "-c", codigo], text=True, env=ambiente)

    assert primeiro == segundo


def test_proveniencia_e_estavel_estritamente_serializavel():
    primeiro = MotorSemantico().proveniencia()
    segundo = MotorSemantico().proveniencia()

    assert primeiro == segundo
    assert primeiro["fallback_used"] is False
    assert json.dumps(primeiro, allow_nan=False, sort_keys=True)


def test_espaco_vetorial_congela_parametros_recursivamente():
    espaco = _espaco()

    assert isinstance(espaco.parametros, tuple)
    assert hash(espaco)
    assert espaco.parametros[0] == "dict"
    with pytest.raises(Exception):
        espaco.dim = 3


def test_vetor_identificado_mantem_valores_imutaveis():
    valores = [1.0, 0.0]
    vetor = VetorIdentificado(valores, _espaco())
    valores[0] = 9.0

    assert vetor.valores == (1.0, 0.0)


def test_espacos_distintos_da_mesma_dimensao_sao_recusados():
    motor = MotorSemantico()
    esquerdo = VetorIdentificado((1.0, 0.0), _espaco())
    direito = VetorIdentificado((1.0, 0.0), replace(_espaco(), versao_representacao="teste/v2"))

    detalhado = motor.similaridade_detalhada(esquerdo, direito)
    assert detalhado.estado == "not_applicable"
    assert detalhado.valor is None
    with pytest.raises(ValueError, match="incompatíveis"):
        motor.comparar_vetores(esquerdo, direito)


def test_dimensoes_diferentes_e_vetores_externos_sao_recusados():
    motor = MotorSemantico()
    espaco = _espaco()
    invalido = VetorIdentificado((1.0, 0.0, 0.0), espaco)
    valido = VetorIdentificado((1.0, 0.0), espaco)

    assert motor.similaridade_detalhada(invalido, valido).estado == "not_applicable"
    assert motor.similaridade_detalhada([1.0, 0.0], [1.0, 0.0]).estado == "not_applicable"
    with pytest.raises(ValueError, match="VetorIdentificado"):
        motor.comparar_vetores([1.0, 0.0], valido)


@pytest.mark.parametrize("entrada", [None, ""])
def test_estados_para_entrada_ausente_ou_texto_vazio(entrada):
    resultado = MotorSemantico().similaridade_detalhada(entrada, "texto")
    esperado = "unknown" if entrada is None else "not_applicable"

    assert resultado.estado == esperado
    assert resultado.valor is None


def test_texto_sem_tokens_nao_produz_escore_substantivo():
    motor = MotorSemantico()
    resultado = motor.similaridade_detalhada("!!!", "???")

    assert resultado.estado == "not_applicable"
    assert resultado.valor is None
    with pytest.raises(ValueError, match="tokens"):
        motor.similaridade("!!!", "???")


@pytest.mark.parametrize(
    "valores",
    [(True, 0.0), (np.bool_(False), 1.0), (float("nan"), 1.0), (float("inf"), 1.0)],
)
def test_componentes_invalidos_produzem_estado_failed(valores):
    vetor = VetorIdentificado(valores, _espaco())
    resultado = MotorSemantico().similaridade_detalhada(vetor, VetorIdentificado((1.0, 0.0), _espaco()))

    assert resultado.estado == "failed"
    assert resultado.valor is None


def test_vetor_nulo_e_rejeitado_sem_sentinela_numerica():
    nulo = VetorIdentificado((0.0, 0.0), _espaco())
    resultado = MotorSemantico().similaridade_detalhada(nulo, VetorIdentificado((1.0, 0.0), _espaco()))

    assert resultado.estado == "not_applicable"
    assert resultado.valor is None


def test_cosseno_e_estavel_para_componentes_extremos_e_simetrico():
    espaco = _espaco()
    pequeno_a = VetorIdentificado((1e-160, 1e-160), espaco)
    pequeno_b = VetorIdentificado((1e-160, 0.0), espaco)
    grande_a = VetorIdentificado((1e160, 1e160), espaco)
    grande_b = VetorIdentificado((1e160, 0.0), espaco)
    motor = MotorSemantico()

    esperado = 2 ** -0.5
    assert motor.comparar_vetores(pequeno_a, pequeno_b) == pytest.approx(esperado)
    assert motor.comparar_vetores(grande_a, grande_b) == pytest.approx(esperado)
    assert motor.comparar_vetores(grande_b, grande_a) == pytest.approx(esperado)
    assert motor.comparar_vetores(grande_a, grande_a) == pytest.approx(1.0)


def test_faixas_de_cosseno_respeitam_modalidade():
    motor = MotorSemantico()
    denso = _espaco()
    lexical = _espaco(modalidade="lexical_hash", versao="hash/v1")

    assert motor.comparar_vetores(
        VetorIdentificado((1.0, 0.0), denso), VetorIdentificado((-1.0, 0.0), denso)
    ) == pytest.approx(-1.0)
    assert motor.comparar_vetores(
        VetorIdentificado((1.0, 0.0), lexical), VetorIdentificado((1.0, 0.0), lexical)
    ) == pytest.approx(1.0)


def test_cache_e_limitado_defensivo_e_indexado_por_espaco():
    motor = MotorSemantico(cache_limit=2)
    primeiro = motor.vetorizar("alpha beta")
    primeiro[0] = 123.0

    assert motor.vetorizar("alpha beta")[0] != 123.0
    motor.vetorizar("gamma")
    motor.vetorizar("delta")
    assert len(motor._vetores_cache) == 2
    assert all(chave[0] == motor.espaco for chave in motor._vetores_cache)


def test_fingerprint_depende_do_conteudo_e_nao_do_diretorio(tmp_path):
    primeiro = _artefato_local(tmp_path / "primeiro", b"aaaa")
    segundo = _artefato_local(tmp_path / "segundo", b"aaaa")
    terceiro = _artefato_local(tmp_path / "terceiro", b"bbbb")

    assert fingerprint_artefato_local(primeiro) == fingerprint_artefato_local(segundo)
    assert fingerprint_artefato_local(primeiro) != fingerprint_artefato_local(terceiro)


def test_backend_denso_exige_artefato_local_e_rejeita_identificador_remoto():
    with pytest.raises(BackendIndisponivel, match="modelo_local_ausente"):
        MotorSemantico("autor/modelo", backend="embedding_denso")


def test_backend_denso_sem_pacote_indica_motivo(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    importar = builtins.__import__
    monkeypatch.delitem(sys.modules, "sentence_transformers", raising=False)

    def bloquear_importacao(nome, *args, **kwargs):
        if nome == "sentence_transformers":
            raise ImportError("ausente")
        return importar(nome, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", bloquear_importacao)
    with pytest.raises(BackendIndisponivel, match="pacote_ausente") as capturada:
        MotorSemantico(str(artefato), backend="embedding_denso")

    assert isinstance(capturada.value.__cause__, ImportError)


def test_backend_denso_exige_api_local_only(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")

    class SemContratoOffline:
        def __init__(self, caminho):
            self.caminho = caminho

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=SemContratoOffline)
    )
    with pytest.raises(BackendIndisponivel, match="contrato_offline_nao_demonstrado"):
        MotorSemantico(str(artefato), backend="embedding_denso")


def test_backend_denso_local_usa_parametros_offline_e_fingerprint(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    chamadas = _instalar_stub_denso(monkeypatch)

    motor = MotorSemantico(str(artefato), backend="embedding_denso")

    assert chamadas == [(str(artefato), True, False)]
    assert motor.espaco.modalidade == "embedding_denso"
    assert motor.espaco.artefato_fingerprint == fingerprint_artefato_local(artefato)
    assert motor.espaco.revision is None
    assert motor.vetorizar("teste") == [1.0, 0.0, 0.0]


def test_falha_de_carregamento_denso_preserva_causa(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")

    class FalhaNoCarregamento:
        def __init__(self, caminho, *, local_files_only, trust_remote_code):
            raise OSError("artefato corrompido")

        def encode(self, textos, *, normalize_embeddings):
            return textos

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=FalhaNoCarregamento)
    )
    with pytest.raises(BackendIndisponivel, match="falha_carregamento") as capturada:
        MotorSemantico(str(artefato), backend="embedding_denso")

    assert isinstance(capturada.value.__cause__, OSError)


def test_falha_de_encode_densa_nao_aciona_fallback_nem_cacheia(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")

    def falhar_encode(_textos):
        raise OSError("encode indisponível")

    _instalar_stub_denso(monkeypatch, encode=falhar_encode)
    motor = MotorSemantico(str(artefato), backend="embedding_denso")

    with pytest.raises(OSError, match="encode indisponível"):
        motor.vetorizar("teste")
    assert not motor._vetores_cache
    assert motor.backend == "embedding_denso"
    assert motor.proveniencia()["fallback_used"] is False
    assert motor.similaridade_detalhada("teste", "teste").estado == "failed"


def test_integracao_com_mapreduce_e_hylomorphism_exercita_caminho_lexical():
    from semiomorfologia.motor.hylomorphism import HylomorphismEngine
    from semiomorfologia.motor.mapreduce_engine import MapReduceEngine

    mapreduce = MapReduceEngine(compor=lambda s, _g, _c: s)
    resultado = mapreduce.mapreduce("G", [("alfa", "x"), ("beta", "y")], n_workers=1)

    assert resultado["n"] == 2
    # ABSTRACT não promove a instância mais central a G (PANV-MATH-CORRECTION-01).
    from semiomorfologia.motor.operadores import InvarianteNaoIdentificado
    with pytest.raises(InvarianteNaoIdentificado):
        HylomorphismEngine().abstract(["alfa", "beta"])


def test_cache_denso_promove_hit_e_nao_repete_encode(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    chamadas_encode = []

    def encode(textos):
        chamadas_encode.append(textos[0])
        return np.array([[1.0, 0.0, 0.0]])

    _instalar_stub_denso(monkeypatch, encode=encode)
    motor = MotorSemantico(str(artefato), backend="embedding_denso", cache_limit=2)
    motor.vetorizar("primeiro")
    motor.vetorizar("segundo")
    motor.vetorizar("primeiro")
    motor.vetorizar("terceiro")

    assert chamadas_encode == ["primeiro", "segundo", "terceiro"]
    textos_cacheados = [chave[1] for chave in motor._vetores_cache]
    assert textos_cacheados == ["primeiro", "terceiro"]


def test_alteracao_de_artefato_durante_carregamento_e_recusada(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo", b"antes")

    class ArtefatoMutante:
        def __init__(self, caminho, *, local_files_only, trust_remote_code):
            (Path(caminho) / "pesos.bin").write_bytes(b"depois")

        def get_sentence_embedding_dimension(self):
            return 3

        def encode(self, textos, *, normalize_embeddings):
            return np.array([[1.0, 0.0, 0.0]])

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=ArtefatoMutante)
    )
    with pytest.raises(BackendIndisponivel, match="falha_carregamento"):
        MotorSemantico(str(artefato), backend="embedding_denso")


def test_embedding_denso_e_normalizado_antes_de_entrar_no_cache(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    _instalar_stub_denso(monkeypatch, encode=lambda _textos: np.array([[3.0, 4.0, 0.0]]))
    motor = MotorSemantico(str(artefato), backend="embedding_denso")

    vetor = motor.vetorizar("teste")

    assert vetor == pytest.approx([0.6, 0.8, 0.0])
    assert sum(componente * componente for componente in vetor) == pytest.approx(1.0)
    assert motor.espaco.normalizacao == "l2"


def test_configuracao_publica_nao_pode_mudar_backend_ou_identidade():
    motor = MotorSemantico()
    espaco = motor.espaco
    proveniencia = motor.proveniencia()
    vetor = motor.vetorizar("alpha")

    with pytest.raises(AttributeError):
        motor.backend = "embedding_denso"
    with pytest.raises(AttributeError):
        motor.modelo = object()
    with pytest.raises(AttributeError):
        motor.modelo_nome = "outro"

    assert motor.backend == "hash_bow"
    assert motor.espaco == espaco
    assert motor.proveniencia() == proveniencia
    assert motor.vetorizar("alpha") == vetor


def test_configuracao_densa_publica_nao_pode_ser_substituida(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    _instalar_stub_denso(monkeypatch)
    motor = MotorSemantico(str(artefato), backend="embedding_denso")
    espaco = motor.espaco

    with pytest.raises(AttributeError):
        motor.backend = "hash_bow"
    with pytest.raises(AttributeError):
        motor.modelo = object()

    assert motor.backend == "embedding_denso"
    assert motor.espaco == espaco
    assert motor.vetorizar("teste") == [1.0, 0.0, 0.0]


def test_canonicalizacao_distingue_tipos_e_estruturas():
    base = dict(type="semantico", modalidade="teste", model_id=None, revision=None,
                artefato_fingerprint=None, dim=2, normalizacao="l2", tokenizador="teste",
                hash=None, versao_representacao="v1")
    espacos = [
        EspacoVetorial(**base, parametros={"a": 1}),
        EspacoVetorial(**base, parametros=[("a", 1)]),
        EspacoVetorial(**base, parametros=("a", 1)),
        EspacoVetorial(**base, parametros={"a": True}),
        EspacoVetorial(**base, parametros={"a": 1.0}),
    ]

    assert len({espaco.parametros for espaco in espacos}) == len(espacos)


@pytest.mark.parametrize("parametros", [{"a": float("nan")}, {"a": float("inf")}, {1: "a"}, {"a": {1}}])
def test_canonicalizacao_rejeita_parametros_ambiguos(parametros):
    with pytest.raises((TypeError, ValueError)):
        _espaco().__class__(
            type="semantico", modalidade="teste", model_id=None, revision=None,
            artefato_fingerprint=None, dim=2, normalizacao="l2", tokenizador="teste",
            hash=None, versao_representacao="v1", parametros=parametros
        )


def test_mapeamentos_ordenados_e_mutacao_posterior_nao_alteram_identidade():
    original = {"b": [2], "a": {"x": True}}
    primeiro = _espaco()
    primeiro = replace(primeiro, parametros=original)
    segundo = replace(_espaco(), parametros={"a": {"x": True}, "b": [2]})
    original["b"].append(3)

    assert primeiro == segundo
    assert primeiro.parametros != replace(_espaco(), parametros=original).parametros
    assert json.dumps(MotorSemantico().proveniencia(), allow_nan=False)


def test_backend_lexical_nao_tenta_rede(monkeypatch):
    import socket
    import urllib.request

    def bloquear(*_args, **_kwargs):
        pytest.fail("tentativa de rede")

    monkeypatch.setattr(socket, "create_connection", bloquear)
    monkeypatch.setattr(urllib.request, "urlopen", bloquear)
    motor = MotorSemantico()
    assert motor.vetorizar("texto local") is not None


def test_stub_denso_nao_tenta_rede_e_detecta_tentativa(tmp_path, monkeypatch):
    import socket

    artefato = _artefato_local(tmp_path / "modelo")
    _instalar_stub_denso(monkeypatch)
    tentativas = []

    def bloquear_rede(*_args, **_kwargs):
        tentativas.append(True)
        raise OSError("rede bloqueada")

    monkeypatch.setattr(socket, "create_connection", bloquear_rede)
    motor = MotorSemantico(str(artefato), backend="embedding_denso")
    assert motor.vetorizar("texto") == [1.0, 0.0, 0.0]

    class StubComRede:
        def __init__(self, caminho, *, local_files_only, trust_remote_code):
            socket.create_connection(("example.invalid", 443))

        def encode(self, textos, *, normalize_embeddings):
            return np.array([[1.0, 0.0, 0.0]])

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=StubComRede))
    with pytest.raises(BackendIndisponivel):
        MotorSemantico(str(artefato), backend="embedding_denso")
    assert tentativas == [True]


def test_whitespace_denso_nao_chama_encode_e_pontuacao_e_aceita(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    chamadas = []

    def encode(textos):
        chamadas.append(textos[0])
        return np.array([[1.0, 0.0, 0.0]])

    _instalar_stub_denso(monkeypatch, encode=encode)
    motor = MotorSemantico(str(artefato), backend="embedding_denso")

    assert motor.similaridade_detalhada("   ", "texto").estado == "not_applicable"
    assert chamadas == []
    assert motor.similaridade_detalhada("!!!", "???").estado == "known"
    assert chamadas == ["!!!", "???"]
    with pytest.raises(ValueError):
        motor.similaridade("   ", "texto")


def test_artefato_com_referencia_externa_e_raiz_simbolica_sao_recusados(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    (artefato / "modules.json").write_text('{"url":"https://example.invalid"}', encoding="utf-8")
    _instalar_stub_denso(monkeypatch)
    with pytest.raises(BackendIndisponivel, match="contrato_offline_nao_demonstrado"):
        MotorSemantico(str(artefato), backend="embedding_denso")

    alvo = _artefato_local(tmp_path / "alvo")
    link = tmp_path / "link"
    link.symlink_to(alvo, target_is_directory=True)
    with pytest.raises(BackendIndisponivel, match="modelo_local_ausente"):
        MotorSemantico(str(link), backend="embedding_denso")


def test_encoder_denso_zero_e_nao_aplicavel_e_nan_falha(tmp_path, monkeypatch):
    artefato = _artefato_local(tmp_path / "modelo")
    _instalar_stub_denso(monkeypatch, encode=lambda _textos: np.array([[0.0, 0.0, 0.0]]))
    motor = MotorSemantico(str(artefato), backend="embedding_denso")
    assert motor.similaridade_detalhada("a", "b").estado == "not_applicable"
    with pytest.raises(ValueError):
        motor.similaridade("a", "b")

    _instalar_stub_denso(monkeypatch, encode=lambda _textos: np.array([[float("nan"), 0.0, 0.0]]))
    motor = MotorSemantico(str(artefato), backend="embedding_denso")
    assert motor.similaridade_detalhada("a", "b").estado == "failed"
    with pytest.raises(ValueError):
        motor.similaridade("a", "b")


def test_requirements_padrao_nao_instala_backend_denso():
    requirements = Path(__file__).resolve().parents[1] / "requirements.txt"
    assert "sentence-transformers" not in requirements.read_text(encoding="utf-8")


def test_extra_embeddings_publica_versao_compativel_com_contrato_offline():
    setup = (Path(__file__).resolve().parents[1] / "setup.py").read_text(encoding="utf-8")
    assert "sentence-transformers>=6.3.0" in setup
