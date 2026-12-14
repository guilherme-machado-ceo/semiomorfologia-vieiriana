"""
Verificação limitada (bounded) com Z3 de propriedades do núcleo textual.

Referência: docs/specifications/PANV-CORE-SPEC-v1.0.md, §5.2–5.3.
Executado no CI remoto (``pip install z3-solver``). Tokens são inteiros
simbólicos; cada consulta pede um CONTRAEXEMPLO e o resultado esperado é
``unsat`` (nenhum contraexemplo nos limites declarados). Isto é verificação
de um modelo abstrato em domínio limitado, não prova da implementação Python.

Saída: JSON com cada propriedade, limites e resultado.
"""
import itertools
import json
import sys

import z3

LIMITE_N = (2, 3)        # número de instâncias
LIMITE_PARTE = (1, 2)    # tokens em cada Sᵢ e Cᵢ
LIMITE_G = (1, 2)        # tokens em G


def _instancias(n, ls, lc, lg):
    G = [z3.Int(f"g{j}") for j in range(lg)]
    S = [[z3.Int(f"s{i}_{j}") for j in range(ls[i])] for i in range(n)]
    C = [[z3.Int(f"c{i}_{j}") for j in range(lc[i])] for i in range(n)]
    return G, S, C, [S[i] + G + C[i] for i in range(n)]


def _hipotese_A(G, S, C):
    """Cada token de Sᵢ ∪ Cᵢ difere de todo token das outras instâncias e de G.
    Repetições dentro de G ou dentro da mesma instância continuam permitidas."""
    restricoes = []
    for i in range(len(S)):
        for t in S[i] + C[i]:
            outros = [u for j in range(len(S)) if j != i for u in S[j] + C[j]]
            restricoes += [t != u for u in outros + G]
    return z3.And(*restricoes) if restricoes else z3.BoolVal(True)


def condicao_A_fator_comum_contido_em_G():
    """Sob A, todo fator comum às duas primeiras instâncias só usa posições de G
    nas duas: não existe fator comum que toque Sᵢ ou Cᵢ."""
    casos, falhas = 0, []
    for n in LIMITE_N:
        for lg in LIMITE_G:
            for ls in itertools.product(LIMITE_PARTE, repeat=n):
                for lc in itertools.product(LIMITE_PARTE, repeat=n):
                    G, S, C, E = _instancias(n, ls, lc, lg)
                    e1, e2 = E[0], E[1]
                    g1 = range(len(S[0]), len(S[0]) + lg)
                    for L in range(1, min(len(e1), len(e2)) + 1):
                        for p1 in range(len(e1) - L + 1):
                            for p2 in range(len(e2) - L + 1):
                                fora_de_G = any(p1 + k not in g1 for k in range(L))
                                if not fora_de_G:
                                    continue
                                s = z3.Solver()
                                s.add(_hipotese_A(G, S, C))
                                s.add(*[e1[p1 + k] == e2[p2 + k] for k in range(L)])
                                casos += 1
                                if s.check() != z3.unsat:
                                    falhas.append({"n": n, "ls": ls, "lc": lc, "lg": lg,
                                                   "L": L, "p1": p1, "p2": p2})
    return {"propriedade": "Proposição auxiliar A: fator comum ⊆ G", "consultas": casos,
            "contraexemplos": falhas, "resultado": "unsat" if not falhas else "sat"}


def lema1_extensao_elegivel():
    """Se Sᵢ = s'ᵢ ++ x (x e s'ᵢ não vazios), x ++ G ocorre internamente em cada
    eᵢ: a igualdade posicional é válida para quaisquer valores dos tokens."""
    casos, falhas = 0, []
    for n in LIMITE_N:
        for lx in (1, 2):
            for lg in LIMITE_G:
                for ls in itertools.product(LIMITE_PARTE, repeat=n):
                    x = [z3.Int(f"x{j}") for j in range(lx)]
                    G = [z3.Int(f"g{j}") for j in range(lg)]
                    for i in range(n):
                        s_ = [z3.Int(f"s{i}_{j}") for j in range(ls[i])]
                        c = [z3.Int(f"c{i}")]
                        e = s_ + x + G + c
                        fator = x + G
                        p = len(s_)
                        s = z3.Solver()
                        s.add(z3.Not(z3.And(*[e[p + k] == fator[k] for k in range(len(fator))])))
                        interno = p > 0 and p + len(fator) < len(e)
                        casos += 1
                        if s.check() != z3.unsat or not interno:
                            falhas.append({"n": n, "lx": lx, "lg": lg, "i": i})
    return {"propriedade": "Lema 1: x⊗G ocorre internamente", "consultas": casos,
            "contraexemplos": falhas, "resultado": "unsat" if not falhas else "sat"}


def serialize_bijecao():
    """Para n ≤ 6: se σ é permutação (Distinct, 0 ≤ σ(k) < n) e
    origem[σ(k)] = serie[k] = v[σ(k)], então origem = v."""
    casos, falhas = 0, []
    for n in range(1, 7):
        sig = [z3.Int(f"sig{k}") for k in range(n)]
        v = z3.Array("v", z3.IntSort(), z3.IntSort())
        origem = z3.Array("origem", z3.IntSort(), z3.IntSort())
        s = z3.Solver()
        s.add(z3.Distinct(*sig), *[z3.And(0 <= x, x < n) for x in sig])
        s.add(*[z3.Select(origem, sig[k]) == z3.Select(v, sig[k]) for k in range(n)])
        i = z3.Int("i")
        s.add(0 <= i, i < n, z3.Select(origem, i) != z3.Select(v, i))
        casos += 1
        if s.check() != z3.unsat:
            falhas.append({"n": n})
    return {"propriedade": "SERIALIZE: restaurar ∘ serializar = id", "consultas": casos,
            "contraexemplos": falhas, "resultado": "unsat" if not falhas else "sat"}


if __name__ == "__main__":
    resultados = [condicao_A_fator_comum_contido_em_G(), lema1_extensao_elegivel(),
                  serialize_bijecao()]
    saida = {"z3": z3.get_version_string(), "limites": {
        "n": LIMITE_N, "tokens_S_C": LIMITE_PARTE, "tokens_G": LIMITE_G, "serialize_n": "1..6"},
        "resultados": resultados}
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    sys.exit(0 if all(r["resultado"] == "unsat" for r in resultados) else 1)
