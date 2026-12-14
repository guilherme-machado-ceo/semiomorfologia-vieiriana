"""
Verifica a matriz de rastreabilidade contra a especificação e o repositório.

Uso:
    python scripts/verificar_rastreabilidade.py

Falha (código 1) quando:
* um requisito da tabela §8 da especificação não tem linha na matriz;
* uma linha de requisito ou de achado REV não tem evidência;
* uma evidência aponta para arquivo inexistente, ou para teste, função ou
  teorema que não existe no arquivo;
* uma evidência de CI não corresponde a um passo do workflow.

Verifica existência e completude, não a adequação semântica das evidências.
"""
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SPEC = RAIZ / "docs" / "specifications" / "PANV-CORE-SPEC-v1.0.md"
MATRIZ = RAIZ / "docs" / "assurance" / "PANV-CORE-TRACEABILITY-v1.0.md"
WORKFLOW = RAIZ / ".github" / "workflows" / "tests.yml"

REQ = re.compile(r"\bREQ-(?:CORE|EXP|QA)-\d{3}\b")
EVIDENCIA = re.compile(r"`((?:tests|formal|scripts)/[\w./-]+)::(\w+)`")
CI = re.compile(r"`ci:([\w-]+)`")
PASSOS_CI = {
    "integridade-dados": "Integridade do corpus, anotacoes e dados publicos",
    "rastreabilidade": "Rastreabilidade dos requisitos",
    "medicao-corpus": "Medicao consolidada do corpus",
}
DEFINICAO = {".py": r"^\s*def {nome}\(", ".lean": r"^\s*(?:theorem|def|structure) {nome}\b"}


def _requisitos_da_spec():
    texto = SPEC.read_text(encoding="utf-8")
    secao = texto.split("## 8. Requisitos", 1)[1]
    return sorted(set(REQ.findall(secao)))


def _linhas(texto, prefixo):
    return [l for l in texto.splitlines() if l.startswith(prefixo)]


def _verificar_evidencia(arquivo, nome):
    caminho = RAIZ / arquivo
    if not caminho.is_file():
        return f"arquivo inexistente: {arquivo}"
    padrao = DEFINICAO.get(caminho.suffix)
    if padrao is None:
        return f"tipo de evidência não suportado: {arquivo}"
    if not re.search(padrao.format(nome=re.escape(nome)), caminho.read_text(encoding="utf-8"),
                     re.MULTILINE):
        return f"{nome} não encontrado em {arquivo}"
    return None


def _verificar_linha(linha, workflow):
    erros = []
    evidencias = EVIDENCIA.findall(linha)
    ci = CI.findall(linha)
    if not evidencias and not ci:
        erros.append("sem evidência")
    erros += [e for e in (_verificar_evidencia(a, n) for a, n in evidencias) if e]
    for passo in ci:
        nome = PASSOS_CI.get(passo)
        if nome is None or f"name: {nome}" not in workflow:
            erros.append(f"passo de CI inexistente: ci:{passo}")
    return erros


def _erros_requisitos(matriz, workflow):
    linhas = {REQ.search(l).group(0): l for l in _linhas(matriz, "| REQ-")}
    erros = [f"{req}: sem linha na matriz" for req in _requisitos_da_spec() if req not in linhas]
    for req, linha in sorted(linhas.items()):
        erros += [f"{req}: {e}" for e in _verificar_linha(linha, workflow)]
    return erros, len(linhas)


def _erros_rev(matriz, workflow):
    linhas = {l.split("|")[1].strip(): l for l in _linhas(matriz, "| REV-")}
    faltantes = sorted({f"REV-{i:02d}" for i in range(1, 13)} - set(linhas))
    erros = [f"{r}: sem linha na matriz de cobertura" for r in faltantes]
    for rev, linha in sorted(linhas.items()):
        erros += [f"{rev}: {e}" for e in _verificar_linha(linha, workflow)]
    return erros, len(linhas)


def verificar():
    matriz = MATRIZ.read_text(encoding="utf-8")
    workflow = WORKFLOW.read_text(encoding="utf-8")
    erros_req, n_req = _erros_requisitos(matriz, workflow)
    erros_rev, n_rev = _erros_rev(matriz, workflow)
    return erros_req + erros_rev, n_req, n_rev


if __name__ == "__main__":
    erros, n_req, n_rev = verificar()
    for e in erros:
        print("ERRO:", e)
    print(f"requisitos: {n_req}; achados REV: {n_rev}; erros: {len(erros)}")
    sys.exit(1 if erros else 0)
