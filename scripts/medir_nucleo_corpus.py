"""
Mede o comportamento de CONTRACT/EXPAND do núcleo sobre o corpus anotado.

Uso:
    python scripts/medir_nucleo_corpus.py [--normalizacao exata|casefold]

Somente leitura. Lê ``src/semiomorfologia/web/dados/concordancia.json`` e
escreve um resumo JSON em stdout. Nada é gravado em disco.

Para cada ocorrência usa a anotação do Claude ou, na ausência dela, a do
Gemini. As anotações são propostas de modelos, não conjunto-ouro: as taxas
medem a relação entre o operador e essas propostas, não acurácia.

Duas medições independentes:

* circularidade — ``HylomorphismEngine().hylomorphism(G, [(S, C), ...])``:
  EXPAND reconstrói as instâncias a partir do G anotado; CONTRACT recebe só
  as cadeias serializadas.
* CONTRACT literal — sem reconstrução: cada ramo é o trecho do parágrafo que
  vai da primeira à última posição anotada de S, G e C. Aplicável apenas
  quando todos os ramos têm G explícito e as três posições.
"""
import argparse
import hashlib
import json
import pathlib
import sys
import time
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from semiomorfologia.motor.hylomorphism import HylomorphismEngine  # noqa: E402

try:  # núcleo corrigido (PANV-MATH-CORRECTION-01)
    from semiomorfologia.motor.operadores import contract_texto
except ImportError:  # núcleo anterior
    contract_texto = None
    from semiomorfologia.motor.invariante import extrair_invariante

DADOS = RAIZ / "src" / "semiomorfologia" / "web" / "dados" / "concordancia.json"


def _norm(texto):
    return " " + " ".join(texto.casefold().split()) + " "


def _classificar(g_anotado, g_obtido, estado):
    if estado not in (None, "identificado"):
        return estado
    if not g_obtido:
        return "vazio"
    if _norm(g_obtido) == _norm(g_anotado):
        return "igual"
    if _norm(g_anotado) in _norm(g_obtido):
        return "contido_sem_igualdade"
    return "sem_contencao"


def _tem_posicoes(ramo):
    return all(ramo[k] for k in ("S_pos", "C_pos", "G_pos"))


def _segmentos_literais(anotacao, texto):
    ramos = anotacao["ramos"]
    if any(r["G_elidido"] for r in ramos):
        return None, "elisao"
    if not all(_tem_posicoes(r) for r in ramos):
        return None, "posicao_ausente"
    segmentos = []
    for r in ramos:
        ini = min(r["S_pos"][0], r["C_pos"][0], r["G_pos"][0])
        fim = max(r["S_pos"][1], r["C_pos"][1], r["G_pos"][1])
        segmentos.append(texto[ini:fim])
    return segmentos, None


def _contract_literal(segmentos, normalizacao):
    if contract_texto is not None:
        r = contract_texto(segmentos, normalizacao=normalizacao)
        return r.G or "", r.estado
    return extrair_invariante(segmentos), None


def medir(normalizacao="exata"):
    bruto = DADOS.read_bytes()
    dados = json.loads(bruto.decode("utf-8"))
    paragrafos = dados["paragrafos"]

    circ, lit, nao_aplic = Counter(), Counter(), Counter()
    exemplos = {}
    erros = []
    inicio = time.perf_counter()
    for o in dados["ocorrencias"]:
        a = o["anotacoes"].get("claude") or o["anotacoes"].get("gemini")
        texto = paragrafos[o["paragrafo_id"]]
        texto = texto if isinstance(texto, str) else texto["texto"]
        pares = [(r["S"], r["C"]) for r in a["ramos"]]
        try:
            hy = HylomorphismEngine().hylomorphism(a["G"], pares)
            classe = _classificar(a["G"], hy["G_recuperado"], hy.get("estado"))
        except Exception as exc:  # registrado, nunca convertido em resultado
            classe = "erro"
            erros.append({"id": o["id"], "medicao": "circularidade",
                          "tipo": type(exc).__name__, "mensagem": str(exc)})
        circ[classe] += 1
        exemplos.setdefault("circ:" + classe, o["id"])

        segmentos, motivo = _segmentos_literais(a, texto)
        if segmentos is None:
            nao_aplic[motivo] += 1
            continue
        try:
            g, estado = _contract_literal(segmentos, normalizacao)
            classe = _classificar(a["G"], g, estado)
        except Exception as exc:
            classe = "erro:" + type(exc).__name__
            erros.append({"id": o["id"], "medicao": "literal",
                          "tipo": type(exc).__name__, "mensagem": str(exc)})
        lit[classe] += 1
        exemplos.setdefault("lit:" + classe, o["id"])
    duracao = time.perf_counter() - inicio

    return {
        "entrada": {"arquivo": str(DADOS.relative_to(RAIZ)).replace("\\", "/"),
                    "sha256": hashlib.sha256(bruto).hexdigest()},
        "nucleo": "corrigido" if contract_texto is not None else "anterior",
        "normalizacao": normalizacao if contract_texto is not None else "exata (implícita)",
        "n_ocorrencias": len(dados["ocorrencias"]),
        "circularidade": dict(sorted(circ.items())),
        "contract_literal": {"denominador": sum(lit.values()),
                             "resultado": dict(sorted(lit.items())),
                             "nao_aplicavel": dict(sorted(nao_aplic.items()))},
        "exemplos": dict(sorted(exemplos.items())),
        "erros": erros,
        "duracao_segundos": round(duracao, 3),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--normalizacao", default="exata", choices=["exata", "casefold"])
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(medir(args.normalizacao), ensure_ascii=False, indent=2))
