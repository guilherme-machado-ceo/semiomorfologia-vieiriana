"""
Mede o comportamento dos operadores do núcleo sobre o corpus anotado.

Uso:
    python scripts/medir_nucleo_corpus.py [--saida ARQUIVO.json] [--controles]

Somente leitura: lê ``src/semiomorfologia/web/dados/concordancia.json`` e
escreve um resumo JSON em stdout (ou em ``--saida``). Executado no CI
remoto, que publica o resultado como artifact.

Para cada ocorrência usa a anotação do Claude ou, na ausência dela, a do
Gemini. As anotações são propostas de modelos, não conjunto-ouro: as taxas
medem a relação entre os operadores e essas propostas, não acurácia.

Comparação com o G anotado (REV-10), em categorias disjuntas:
* ``igual_literal``: mesma sequência de tokens, sem alteração de caixa;
* ``igual_normalizado``: igual só após casefold e remoção de pontuação de borda;
* ``contido_literal`` / ``contido_normalizado``: o G anotado ocorre como
  subsequência contígua de tokens do G obtido;
* ``sem_contencao``; ou o estado não identificado do operador.

Medições (REV-11):
* ``um_ciclo``: recuperação em um ciclo, CONTRACT(SERIALIZE(EXPAND(G)));
* ``iterativa``: circularidade iterativa (até 3 ciclos), com desfecho;
* ``contract_literal_exata`` e ``contract_literal_casefold``: CONTRACT sobre os
  trechos do parágrafo, sem reconstrução, aplicável quando todos os ramos têm
  G explícito e as posições de S, G e C.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import pathlib
import platform
import string
import sys
import time
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from semiomorfologia.motor.circularidade import ConfigCircularidade, circularidade  # noqa: E402
from semiomorfologia.motor.operadores import ErroOperador, Politica, contract_texto  # noqa: E402

DADOS = RAIZ / "src" / "semiomorfologia" / "web" / "dados" / "concordancia.json"
_PONTUACAO = string.punctuation + "«»“”‘’…—–¿¡"


def _literal(texto):
    return texto.split()


def _normalizado(texto):
    return [k for k in (t.strip(_PONTUACAO).casefold() for t in texto.split()) if k]


def _contem(maior, menor):
    m = len(menor)
    return m > 0 and any(maior[i:i + m] == menor for i in range(len(maior) - m + 1))


def classificar(g_anotado, g_obtido, estado):
    """Categoria disjunta da comparação entre o G obtido e o anotado."""
    if estado != "identificado":
        return estado
    if _literal(g_obtido) == _literal(g_anotado):
        return "igual_literal"
    if _normalizado(g_obtido) == _normalizado(g_anotado):
        return "igual_normalizado"
    if _contem(_literal(g_obtido), _literal(g_anotado)):
        return "contido_literal"
    if _contem(_normalizado(g_obtido), _normalizado(g_anotado)):
        return "contido_normalizado"
    return "sem_contencao"


def _tem_posicoes(ramo):
    return all(ramo[k] for k in ("S_pos", "C_pos", "G_pos"))


def segmentos_literais(anotacao, texto):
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


MEDICOES = ("um_ciclo", "iterativa", "garantia_A", "contract_literal_exata",
            "contract_literal_casefold", "literal_nao_aplicavel")


def _anotacao_e_texto(o, paragrafos):
    a = o["anotacoes"].get("claude") or o["anotacoes"].get("gemini")
    texto = paragrafos[o["paragrafo_id"]]
    return a, (texto if isinstance(texto, str) else texto["texto"])


class Medidor:
    """Acumula as contagens das medições sobre as ocorrências do corpus."""

    def __init__(self):
        self.contagens = {k: Counter() for k in MEDICOES}
        self.exemplos, self.erros = {}, []

    def registrar(self, chave, classe, oid):
        self.contagens[chave][classe] += 1
        self.exemplos.setdefault(f"{chave}:{classe}", oid)

    def circularidade(self, oid, a):
        pares = [(r["S"], r["C"]) for r in a["ramos"]]
        try:
            c = circularidade(a["G"], pares, ConfigCircularidade(max_iter=3))
        except ErroOperador as exc:  # entrada fora do domínio de EXPAND (ex.: S ou C vazio)
            self._fora_do_dominio(oid, exc)
            return
        primeiro = c.iteracoes[0]
        self.registrar("um_ciclo", classificar(a["G"], primeiro.G or "", primeiro.estado), oid)
        self.registrar("iterativa", c.estado, oid)
        self.contagens["garantia_A"][str(c.garantia_exata)] += 1

    def _fora_do_dominio(self, oid, exc):
        for chave in ("um_ciclo", "iterativa"):
            self.contagens[chave]["fora_do_dominio"] += 1
        self.erros.append({"id": oid, "medicao": "dominio", "mensagem": str(exc)})

    def literal(self, oid, a, texto):
        segmentos, motivo = segmentos_literais(a, texto)
        if segmentos is None:
            self.contagens["literal_nao_aplicavel"][motivo] += 1
            return
        for norm in ("exata", "casefold"):
            r = contract_texto(segmentos, normalizacao=norm)
            self.registrar(f"contract_literal_{norm}", classificar(a["G"], r.G or "", r.estado), oid)

    def medir(self, o, paragrafos):
        a, texto = _anotacao_e_texto(o, paragrafos)
        self.circularidade(o["id"], a)
        self.literal(o["id"], a, texto)


def medir():
    bruto = DADOS.read_bytes()
    dados = json.loads(bruto.decode("utf-8"))
    medidor = Medidor()
    inicio = time.perf_counter()
    for o in dados["ocorrencias"]:
        medidor.medir(o, dados["paragrafos"])
    duracao = time.perf_counter() - inicio
    return {
        "entrada": {"arquivo": "src/semiomorfologia/web/dados/concordancia.json",
                    "sha256_bytes_lidos": hashlib.sha256(bruto).hexdigest(),
                    "sha256_lf": hashlib.sha256(bruto.replace(b"\r\n", b"\n")).hexdigest()},
        "politica_padrao": asdict(Politica()),
        "n_ocorrencias": len(dados["ocorrencias"]),
        "medicoes": {k: dict(sorted(v.items())) for k, v in medidor.contagens.items()},
        "denominador_literal": sum(medidor.contagens["contract_literal_exata"].values()),
        "exemplos": dict(sorted(medidor.exemplos.items())),
        "erros": medidor.erros,
        "duracao_segundos": round(duracao, 3),
        "ambiente": {"python": platform.python_version(), "plataforma": platform.platform()},
    }


def controles():
    """oc0005 e controles sintéticos para TAP-PAN e CSI (componentes experimentais)."""
    from semiomorfologia.motor.operadores import expand
    from semiomorfologia.similaridade.csi import CSICalculador
    from semiomorfologia.similaridade.tap_pan import TAPPAN

    oc0005 = [("A natureza insensivel", "nas pedras"), ("a vegetativa", "nos espinhos"),
              ("a sensitiva", "nas aves"), ("a racional", "nos homens")]
    casos = {
        "oc0005_reconstruida": (list(expand("o perseguiu", oc0005).superficies),
                                [s for s, _ in oc0005], [c for _, c in oc0005]),
        "positivo_sintetico_n8": ([f"s{i} invariante comum aqui c{i}" for i in range(8)],
                                  [f"s{i}" for i in range(8)], [f"c{i}" for i in range(8)]),
        "negativo_sem_G": (["gato preto dorme", "bicicleta azul corre",
                            "telescopio velho brilha", "sopa quente esfria"],
                           ["gato", "bicicleta", "telescopio", "sopa"],
                           ["dorme", "corre", "brilha", "esfria"]),
    }
    saida = {}
    for nome, (inst, S, C) in casos.items():
        t = TAPPAN().executar(inst, S, C, n_bootstrap=200)
        c = CSICalculador(n_bootstrap=500).calcular(inst)
        saida[nome] = {
            "G": t.G_identificado, "tappan_estado": t.estado,
            "etapas": [t.etapa1_estado, t.etapa2_estado, t.etapa3_estado, t.etapa4_estado],
            "etapa1_variancia": t.etapa1_variancia_G, "etapa4_motivo": t.etapa4_motivo,
            "csi": c.csi, "tau": c.tau, "csi_categoria": c.categoria_fundamentada,
            "p_monte_carlo": c.p_monte_carlo,
        }
    return saida


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--saida")
    p.add_argument("--controles", action="store_true")
    args = p.parse_args()
    resultado = medir()
    if args.controles:
        resultado["controles_experimentais"] = controles()
    texto = json.dumps(resultado, ensure_ascii=False, indent=2, default=str)
    if args.saida:
        pathlib.Path(args.saida).write_text(texto, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)
