"""Testes do gerador do mapa de obrigações (scripts/gerar_obrigacoes.py) e da aba Jurídico."""
import hashlib
import importlib.util
import json
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gerar_obrigacoes", RAIZ / "scripts" / "gerar_obrigacoes.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)

CORPUS = "\n".join([
    "Art. 41\tArt. 41. O controlador deverá indicar encarregado pelo tratamento de dados pessoais.",
    "Art. 48\tArt. 48. O controlador deverá comunicar à autoridade nacional e ao titular a ocorrência "
    "de incidente de segurança que possa acarretar risco ou dano relevante aos titulares.",
]) + "\n"
DISPOSITIVOS = G.ler_corpus(CORPUS)


PADRAO = {"dispositivo": "Art. 48", "G_": "deverá comunicar", "S": "O controlador", "C": None,
          "trechos": None, "confianca": 0.9}


def _obr(**campos):
    c = {**PADRAO, **campos}
    t = {"G": c["G_"], "S": c["S"], "C": c["C"]}
    t.update(c["trechos"] or {})
    return {"id": "t", "dispositivo": c["dispositivo"], "G": c["G_"], "S": c["S"], "C": c["C"],
            "trechos": t, "confianca": c["confianca"]}


def test_aceita_trecho_literal_no_dispositivo():
    o = _obr(C="incidente de segurança")
    motivo, pos = G.validar(o, DISPOSITIVOS)
    assert motivo is None
    texto = DISPOSITIVOS["Art. 48"]
    assert texto[slice(*pos["G"])] == "deverá comunicar"
    assert texto[slice(*pos["S"])] == "O controlador"
    assert texto[slice(*pos["C"])] == "incidente de segurança"


def test_descarta_trecho_inexistente():
    o = _obr(C="em até 2 dias úteis")
    assert G.validar(o, DISPOSITIVOS) == ("trecho_inexistente", None)


def test_descarta_dispositivo_inexistente():
    assert G.validar(_obr(dispositivo="Art. 99"), DISPOSITIVOS) == ("dispositivo_inexistente", None)
    # o trecho existe, mas em outro dispositivo: também é descartado
    o = _obr(dispositivo="Art. 41", G_="deverá comunicar")
    assert G.validar(o, DISPOSITIVOS) == ("trecho_inexistente", None)


def test_descarta_trecho_que_so_existe_dentro_de_outra_palavra():
    # "indica" só aparece dentro de "indicar"
    o = _obr(dispositivo="Art. 41", G_="deverá indica")
    assert G.validar(o, DISPOSITIVOS) == ("trecho_so_dentro_de_palavra", None)
    assert G.ocorrencias("deverá indicar", "indica") == []
    assert G.ocorrencias("deverá indicar", "indicar") == [(7, 14)]


def test_papel_deve_estar_no_trecho():
    o = _obr(trechos={"G": "deverá comunicar à autoridade nacional"}, G_="deverá informar")
    assert G.validar(o, DISPOSITIVOS) == ("papel_fora_do_trecho", None)


def test_auditoria_conta_brutas_aceitas_e_descartadas_por_motivo():
    doc = {"anotador": "teste", "obrigacoes": [
        _obr(), _obr(dispositivo="Art. 99"), _obr(C="em até 2 dias úteis"), _obr(confianca=1.5)]}
    fonte = {"sha256": hashlib.sha256(CORPUS.encode("utf-8")).hexdigest()}
    d = G.gerar(CORPUS, fonte, [("teste.json", doc)])
    a = d["auditoria"]
    assert (a["brutas"], a["aceitas"], a["descartadas"]) == (4, 1, 3)
    assert a["descartadas_por_motivo"]["dispositivo_inexistente"] == 1
    assert a["descartadas_por_motivo"]["trecho_inexistente"] == 1
    assert a["descartadas_por_motivo"]["confianca_invalida"] == 1
    assert d["fonte"]["sha256_confere"] is True
    assert [o["validacao_humana"] for o in d["obrigacoes"]] == [False]


def test_dados_publicados_correspondem_as_entradas():
    """O JSON publicado é o que o gerador produz hoje (determinístico, sem data de geração)."""
    corpus_txt = G.CORPUS.read_bytes().decode("utf-8").replace("\r\n", "\n")
    fonte = json.loads(G.FONTE.read_text(encoding="utf-8"))
    anotacoes = [(p.name, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(G.ANOTACOES.glob("*.json"))]
    curadoria = json.loads(G.CURADORIA.read_text(encoding="utf-8"))
    esperado = G.gerar(corpus_txt, fonte, anotacoes, curadoria)
    publicado = json.loads(G.SAIDA.read_text(encoding="utf-8"))
    assert publicado == esperado
    assert publicado["fonte"]["sha256_confere"] is True
    assert publicado["auditoria"]["aceitas"] == len(publicado["obrigacoes"]) > 0
    for o in publicado["obrigacoes"]:
        texto = publicado["dispositivos"][o["dispositivo"]]
        for p, (ini, fim) in o["posicoes"].items():
            assert texto[ini:fim] == o["trechos"][p]


def test_corpus_um_dispositivo_por_linha_sem_vetados():
    linhas = G.CORPUS.read_bytes().decode("utf-8").replace("\r\n", "\n").splitlines()
    rotulos = [l.split("\t", 1)[0] for l in linhas]
    assert rotulos[0] == "Art. 37" and rotulos[-1] == "Art. 51"
    assert len(set(rotulos)) == len(rotulos)
    assert "Art. 48, § 1º, I" in rotulos
    assert not any(re.search(r"\((VETADO|Revogad)", l, re.I) for l in linhas)


def test_pagina_tem_aba_juridico_sem_em_breve():
    html = (RAIZ / "src" / "semiomorfologia" / "web" / "index.html").read_text(encoding="utf-8")
    aba = re.search(r'<button[^>]*id="aba-juridico"[^>]*>.*?</button>', html, re.S).group(0)
    painel = re.search(r'<section class="painel" id="juridico".*?</section>', html, re.S).group(0)
    assert "Jurídico" in aba
    assert "em breve" not in aba and "em breve" not in painel
    assert 'id="obrigacoes"' in painel and 'id="f-disp"' in painel
    assert 'id="selo-jur"' in painel and "curadoria" in painel
    assert "não constitui aconselhamento jurídico" in painel
    assert "/static/dados/obrigacoes.json" in html


def test_curadoria_define_a_classe_e_a_origem_sem_alterar_padrao():
    cur = {"classe_por_dispositivo": {"Art. 48": "obrigação de reparar"}, "decisoes": []}
    doc = {"anotador": "t", "obrigacoes": [_obr(), _obr(dispositivo="Art. 37", G_="devem manter", S="O controlador")]}
    corpus = CORPUS.replace("Art. 48\t", "Art. 37\tArt. 37. O controlador e o operador devem manter registro.\nArt. 48\t", 1)
    d = G.gerar(corpus, {}, [("t.json", doc)], cur)
    classes = {o["dispositivo"]: (o["classe"], o["classe_origem"]) for o in d["obrigacoes"]}
    assert classes == {"Art. 48": ("obrigação de reparar", "curadoria"), "Art. 37": ("dever", "padrao_gerador")}
    assert d["curadoria"]["decisoes"] == []
    sem_curadoria = G.gerar(corpus, {}, [("t.json", doc)])
    assert sem_curadoria["curadoria"] is None
    assert {o["classe_origem"] for o in sem_curadoria["obrigacoes"]} == {"padrao_gerador"}


def test_copia_origem_da_data_sem_inventar_valor():
    fonte = {"coletado_em": "2026-12-02T13:14:21Z", "coletado_em_origem": "metadado histórico"}
    assert G._fonte(fonte, CORPUS)["coletado_em_origem"] == "metadado histórico"
    assert G._fonte({}, CORPUS)["coletado_em_origem"] is None


def test_curadoria_publicada_cobre_as_tres_decisoes():
    publicado = json.loads(G.SAIDA.read_text(encoding="utf-8"))
    c = publicado["curadoria"]
    assert len(c["decisoes"]) == 3
    assert "curadoria" in c["natureza"].lower()
    usadas = {o["classe"] for o in publicado["obrigacoes"]}
    assert usadas <= set(c["classes"])
