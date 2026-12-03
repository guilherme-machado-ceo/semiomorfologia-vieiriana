"""
Gera os dados da vertical Jurídico (mapa de obrigações) a partir do corpus
de dispositivos e das anotações.

Uso:
    python scripts/gerar_obrigacoes.py

Entradas:
    corpus/juridico/lgpd-arts-37-51.txt   (RÓTULO<TAB>texto, uma linha por dispositivo)
    corpus/juridico/fonte.json
    corpus/juridico/anotacoes/*.json      (um arquivo por anotador)

Saída:
    src/semiomorfologia/web/dados/obrigacoes.json

Princípios:
- Validação independente: cada trecho literal (G, S, C) é procurado no
  dispositivo indicado, como palavra inteira ("ia" não casa dentro de
  "indicar"); cada papel deve estar contido no seu trecho. Não se confia no
  anotador.
- Uma obrigação que falha é descartada e contada na auditoria, pelo primeiro
  motivo encontrado; nada é corrigido nem completado.
- Determinístico: a saída depende só das entradas (sem data de geração);
  a mesma entrada gera o mesmo arquivo, byte a byte.
- A saída é apoio à leitura: não afirma violação legal nem dá conselho.
"""
import hashlib
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parents[1]
JURIDICO = RAIZ / "corpus" / "juridico"
CORPUS = JURIDICO / "lgpd-arts-37-51.txt"
FONTE = JURIDICO / "fonte.json"
CURADORIA = JURIDICO / "curadoria" / "curadoria.json"
ANOTACOES = JURIDICO / "anotacoes"
SAIDA = RAIZ / "src" / "semiomorfologia" / "web" / "dados" / "obrigacoes.json"
PAPEIS = ("G", "S", "C")
MOTIVOS = ("sem_G", "confianca_invalida", "dispositivo_inexistente", "trecho_inexistente",
           "trecho_so_dentro_de_palavra", "papel_fora_do_trecho")
AVISO = ("Ferramenta de apoio à leitura. As propostas de obrigações vêm de modelos de linguagem "
         "e são submetidas ao procedimento de conferência literal contra o dispositivo. A conferência "
         "literal não comprova que a interpretação está correta. A classificação de determinados "
         "dispositivos foi decidida pela curadoria do projeto, que não equivale a revisão jurídica "
         "especializada. A tabela não é uma lista de obrigações juridicamente validadas, não afirma "
         "cumprimento ou descumprimento da lei e não constitui aconselhamento jurídico. Na dúvida, "
         "prevalece o texto oficial. Não há registro de validação jurídica especializada neste conjunto.")


def _nulo(v):
    """Normaliza ausência: None, "", "null", "None" → None."""
    if v is None:
        return None
    if isinstance(v, str) and v.strip().lower() in ("", "null", "none"):
        return None
    return v


def _cola_antes(texto, cadeia, i):
    return i > 0 and texto[i - 1].isalnum() and cadeia[0].isalnum()


def _cola_depois(texto, cadeia, f):
    return f < len(texto) and texto[f].isalnum() and cadeia[-1].isalnum()


def ocorrencias(texto, cadeia):
    """Todas as ocorrências da cadeia com fronteira de palavra: [(ini, fim)]."""
    if not cadeia:
        return []
    achados, i = [], texto.find(cadeia)
    while i >= 0:
        f = i + len(cadeia)
        if not (_cola_antes(texto, cadeia, i) or _cola_depois(texto, cadeia, f)):
            achados.append((i, f))
        i = texto.find(cadeia, i + 1)
    return achados


def ler_corpus(texto):
    """{rótulo: texto do dispositivo}, na ordem do arquivo."""
    dispositivos = {}
    for n, linha in enumerate(texto.splitlines(), 1):
        if not linha.strip():
            continue
        rotulo, sep, corpo = linha.partition("\t")
        if not sep or rotulo in dispositivos:
            raise ValueError(f"linha {n} do corpus: rótulo ausente ou repetido")
        dispositivos[rotulo] = corpo
    return dispositivos


def _confianca_valida(k):
    return not isinstance(k, bool) and isinstance(k, (int, float)) and 0 <= k <= 1


def _motivo_previo(o, trechos, dispositivos):
    """Falhas que dispensam olhar os trechos, na ordem de prioridade."""
    if not _nulo(o.get("G")) or not _nulo(trechos.get("G")):
        return "sem_G"
    if not _confianca_valida(o.get("confianca")):
        return "confianca_invalida"
    if o.get("dispositivo") not in dispositivos:
        return "dispositivo_inexistente"
    return None


def _posicao_papel(texto, t, papel):
    """(motivo, None) se o papel falha; (None, posição ou None) se está ok."""
    if t is None:
        return ("papel_fora_do_trecho" if papel is not None else None), None
    occ = ocorrencias(texto, t)
    if not occ:
        return ("trecho_so_dentro_de_palavra" if t in texto else "trecho_inexistente"), None
    if papel is None or not ocorrencias(t, papel):
        return "papel_fora_do_trecho", None
    return None, list(occ[0])


def validar(o, dispositivos):
    """(motivo, None) se a obrigação falha; (None, posições dos trechos) se é aceita."""
    trechos = o.get("trechos") or {}
    motivo = _motivo_previo(o, trechos, dispositivos)
    if motivo:
        return motivo, None
    texto = dispositivos[o["dispositivo"]]
    posicoes = {}
    for p in PAPEIS:
        motivo, pos = _posicao_papel(texto, _nulo(trechos.get(p)), _nulo(o.get(p)))
        if motivo:
            return motivo, None
        if pos is not None:
            posicoes[p] = pos
    return None, posicoes


def _aceita(o, anotador, pos):
    return {
        "id": f"{anotador}:{o.get('id')}",
        "anotador": anotador,
        "dispositivo": o["dispositivo"],
        "G": o["G"], "S": _nulo(o.get("S")), "C": _nulo(o.get("C")),
        "trechos": {p: _nulo(o["trechos"].get(p)) for p in PAPEIS},
        "posicoes": pos,
        "confianca": o["confianca"],
        "tipo": o.get("tipo"),
        "validacao_humana": False,
    }


def _classificar(anotacoes, dispositivos):
    """Separa aceitas e descartes de todos os anotadores; devolve também o total bruto."""
    aceitas, descartes, brutas = [], [], 0
    for nome, doc in sorted(anotacoes, key=lambda x: x[0]):
        anotador = doc.get("anotador") or pathlib.Path(nome).stem
        for o in doc.get("obrigacoes", []):
            brutas += 1
            motivo, pos = validar(o, dispositivos)
            if motivo:
                descartes.append({"anotador": anotador, "id": o.get("id"),
                                  "dispositivo": o.get("dispositivo"), "motivo": motivo})
            else:
                aceitas.append(_aceita(o, anotador, pos))
    return aceitas, descartes, brutas


def _fonte(fonte, corpus_txt):
    sha = hashlib.sha256(corpus_txt.encode("utf-8")).hexdigest()
    return {
        "norma": fonte.get("norma"), "recorte": fonte.get("recorte"), "url": fonte.get("url"),
        "coletado_em": fonte.get("coletado_em"),
        "coletado_em_origem": fonte.get("coletado_em_origem"),
        "arquivo": fonte.get("arquivo"), "sha256": sha,
        "sha256_confere": sha == fonte.get("sha256"),
    }


def _auditoria(brutas, aceitas, descartes):
    return {
        "brutas": brutas,
        "aceitas": len(aceitas),
        "descartadas": len(descartes),
        "descartadas_por_motivo": {m: sum(d["motivo"] == m for d in descartes) for m in MOTIVOS},
        "descartes": descartes,
        "validadas_por_humano": 0,
        "criterio": "trecho literal no dispositivo indicado, como palavra inteira; papel contido no trecho",
    }


def _classe(o, curadoria):
    """Classe publicada e sua origem registrada, sem alterar o valor substantivo."""
    classes = (curadoria or {}).get("classe_por_dispositivo", {})
    if o["dispositivo"] in classes:
        return classes[o["dispositivo"]], "curadoria"
    return "dever", "padrao_gerador"


def _resumo_curadoria(curadoria):
    if not curadoria:
        return None
    campos = ("versao", "data", "decidido_por", "natureza", "pareceres_consultados", "classes", "decisoes", "camada_opcional")
    return {k: curadoria.get(k) for k in campos}


def gerar(corpus_txt, fonte, anotacoes, curadoria=None):
    """anotacoes: [(nome_do_arquivo, documento)] em qualquer ordem."""
    dispositivos = ler_corpus(corpus_txt)
    ordem = {r: i for i, r in enumerate(dispositivos)}
    aceitas, descartes, brutas = _classificar(anotacoes, dispositivos)
    for o in aceitas:
        o["classe"], o["classe_origem"] = _classe(o, curadoria)
    aceitas.sort(key=lambda x: (ordem[x["dispositivo"]], x["posicoes"]["G"][0], x["id"]))
    usados = {o["dispositivo"] for o in aceitas}
    return {
        "aviso": AVISO,
        "fonte": _fonte(fonte, corpus_txt),
        "auditoria": _auditoria(brutas, aceitas, descartes),
        "dispositivos": {r: t for r, t in dispositivos.items() if r in usados},
        "curadoria": _resumo_curadoria(curadoria),
        "obrigacoes": aceitas,
    }

def main():
    corpus_txt = CORPUS.read_bytes().decode("utf-8")
    fonte = json.loads(FONTE.read_text(encoding="utf-8"))
    anotacoes = [(p.name, json.loads(p.read_text(encoding="utf-8")))
                 for p in sorted(ANOTACOES.glob("*.json"))]
    curadoria = json.loads(CURADORIA.read_text(encoding="utf-8")) if CURADORIA.exists() else None
    dados = gerar(corpus_txt, fonte, anotacoes, curadoria)
    SAIDA.write_bytes((json.dumps(dados, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    a = dados["auditoria"]
    print(f"{a['brutas']} brutas, {a['aceitas']} aceitas, {a['descartadas']} descartadas "
          f"{ {m: n for m, n in a['descartadas_por_motivo'].items() if n} }")


if __name__ == "__main__":
    main()
