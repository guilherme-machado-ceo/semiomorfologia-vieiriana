"""Testes do gerador do mapa jurídico de obrigações."""
import importlib.util
import json
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gerar_obrigacoes", RAIZ / "scripts" / "gerar_obrigacoes.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)


def _anotacao(dispositivo="Art. 1", G="deve agir", S="O agente", C=None):
    return {
        "dispositivo": dispositivo,
        "G": G,
        "S": S,
        "C": C,
        "trechos": {"G": G, "S": S, "C": C},
        "confianca": 0.9,
    }


def _corpus(tmp_path, texto="O agente deve agir."):
    caminho = tmp_path / "corpus.txt"
    caminho.write_text(f"Art. 1. {texto}\n", encoding="utf-8")
    return caminho


def test_aceita_trechos_literais_no_dispositivo_indicado(tmp_path):
    corpus = _corpus(tmp_path)
    anotacoes = tmp_path / "anotacoes.json"
    anotacoes.write_text(json.dumps({"modelo": "teste", "anotacoes": [_anotacao()]}), encoding="utf-8")
    dados = G.gerar(corpus, [anotacoes], tmp_path / "obrigacoes.json", tmp_path / "fonte-ausente.json")
    assert dados["auditoria"] == {
        "brutas": 1,
        "aceitas": 1,
        "descartadas": {
            "dispositivo_inexistente": 0,
            "trecho_inexistente": 0,
            "trecho_sem_fronteira": 0,
            "anotacao_invalida": 0,
        },
    }
    assert dados["obrigacoes"][0]["dispositivo"] == "Art. 1"


def test_descarta_trecho_inexistente(tmp_path):
    motivo = G.validar_anotacao(G.ler_corpus(_corpus(tmp_path)), _anotacao(G="deve sumir"))
    assert motivo == "trecho_inexistente"


def test_descarta_dispositivo_inexistente(tmp_path):
    motivo = G.validar_anotacao(G.ler_corpus(_corpus(tmp_path)), _anotacao(dispositivo="Art. 99"))
    assert motivo == "dispositivo_inexistente"


def test_descarta_trecho_que_so_ocorre_dentro_de_outra_palavra(tmp_path):
    anotacao = _anotacao(G="verá")
    motivo = G.validar_anotacao(G.ler_corpus(_corpus(tmp_path, "O agente deverá agir.")), anotacao)
    assert motivo == "trecho_sem_fronteira"


def test_pagina_tem_aba_juridico_sem_selo_em_breve():
    pagina = (RAIZ / "src" / "semiomorfologia" / "web" / "index.html").read_text(encoding="utf-8")
    aba = re.search(r'<button[^>]+id="aba-juridico"[^>]*>.*?</button>', pagina, flags=re.DOTALL)
    assert aba and "em breve" not in aba.group(0).lower()
    assert 'id="juridico"' in pagina
