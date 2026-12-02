"""Gera o mapa jurídico de obrigações a partir do corpus LGPD e suas anotações.

Uso:
    python scripts/gerar_obrigacoes.py

A geração é determinística: não inclui relógio, UUID ou ordem do sistema de
arquivos. Antes de publicar cada anotação, confere os trechos literais de G,
S e C no dispositivo indicado, com fronteiras de palavra Unicode.
"""
import argparse
import hashlib
import json
import pathlib
from typing import Any, Iterable

RAIZ = pathlib.Path(__file__).resolve().parents[1]
CORPUS_PADRAO = RAIZ / "corpus" / "juridico" / "lgpd-arts-37-51.txt"
ANOTACOES_PADRAO = RAIZ / "corpus" / "juridico" / "anotacoes"
FONTE_PADRAO = RAIZ / "corpus" / "juridico" / "fonte.json"
SAIDA_PADRAO = RAIZ / "src" / "semiomorfologia" / "web" / "dados" / "obrigacoes.json"

MOTIVOS = ("dispositivo_inexistente", "trecho_inexistente", "trecho_sem_fronteira", "anotacao_invalida")


def ler_corpus(caminho: pathlib.Path) -> dict[str, str]:
    """Lê o formato ``Rótulo. texto`` e devolve texto por dispositivo."""
    dispositivos: dict[str, str] = {}
    for numero_linha, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
        prefixo, separador_artigo, restante = linha.partition(". ")
        numero, separador_dispositivo, texto = restante.partition(". ")
        rotulo = f"{prefixo}. {numero}" if prefixo == "Art" else ""
        if not separador_artigo or not separador_dispositivo or not rotulo or not texto or rotulo in dispositivos:
            raise ValueError(f"corpus inválido na linha {numero_linha}")
        dispositivos[rotulo] = texto
    return dispositivos


def ocorrencias_literais(texto: str, trecho: str) -> tuple[bool, bool]:
    """Devolve (existe_com_fronteira, existe_apenas_como_parte_de_palavra)."""
    if not isinstance(trecho, str) or not trecho:
        return False, False
    parcial = False
    inicio = texto.find(trecho)
    while inicio >= 0:
        fim = inicio + len(trecho)
        antes = inicio > 0 and texto[inicio - 1].isalnum() and trecho[0].isalnum()
        depois = fim < len(texto) and texto[fim].isalnum() and trecho[-1].isalnum()
        if not antes and not depois:
            return True, parcial
        parcial = True
        inicio = texto.find(trecho, inicio + 1)
    return False, parcial


def validar_anotacao(dispositivos: dict[str, str], anotacao: dict[str, Any]) -> str | None:
    """Valida uma anotação, devolvendo seu motivo de descarte ou ``None``."""
    if not isinstance(anotacao, dict):
        return "anotacao_invalida"
    dispositivo = anotacao.get("dispositivo")
    trechos = anotacao.get("trechos")
    if not isinstance(dispositivo, str) or dispositivo not in dispositivos:
        return "dispositivo_inexistente"
    if not isinstance(trechos, dict):
        return "anotacao_invalida"

    texto = dispositivos[dispositivo]
    for papel in ("G", "S", "C"):
        valor, literal = anotacao.get(papel), trechos.get(papel)
        if valor is None:
            if literal is not None:
                return "anotacao_invalida"
            continue
        if not isinstance(valor, str) or not valor or not isinstance(literal, str) or not literal:
            return "anotacao_invalida"
        valido, parcial = ocorrencias_literais(texto, literal)
        if not valido:
            return "trecho_sem_fronteira" if parcial else "trecho_inexistente"
    confianca = anotacao.get("confianca")
    if not isinstance(confianca, (int, float)) or isinstance(confianca, bool) or not 0 <= confianca <= 1:
        return "anotacao_invalida"
    return None


def _entrada_aceita(anotacao: dict[str, Any], modelo: str, indice: int) -> dict[str, Any]:
    return {
        "id": f"{modelo}-{indice:03d}",
        "modelo": modelo,
        "dispositivo": anotacao["dispositivo"],
        "G": anotacao["G"],
        "S": anotacao["S"],
        "C": anotacao["C"],
        "trechos": {papel: anotacao["trechos"][papel] for papel in ("G", "S", "C")},
        "confianca": anotacao["confianca"],
        "validacao_humana": "nao_validado",
    }


def gerar(
    corpus: pathlib.Path = CORPUS_PADRAO,
    anotacoes: Iterable[pathlib.Path] | None = None,
    saida: pathlib.Path = SAIDA_PADRAO,
    fonte: pathlib.Path = FONTE_PADRAO,
) -> dict[str, Any]:
    """Valida as anotações e grava o artefato web, retornando seu conteúdo."""
    dispositivos = ler_corpus(corpus)
    caminhos = sorted(anotacoes if anotacoes is not None else ANOTACOES_PADRAO.glob("*.json"), key=lambda p: str(p))
    auditoria = {"brutas": 0, "aceitas": 0, "descartadas": {motivo: 0 for motivo in MOTIVOS}}
    obrigacoes: list[dict[str, Any]] = []

    for caminho in caminhos:
        documento = json.loads(caminho.read_text(encoding="utf-8"))
        modelo = documento.get("modelo")
        itens = documento.get("anotacoes")
        if not isinstance(modelo, str) or not modelo or not isinstance(itens, list):
            auditoria["brutas"] += 1
            auditoria["descartadas"]["anotacao_invalida"] += 1
            continue
        for indice, anotacao in enumerate(itens, start=1):
            auditoria["brutas"] += 1
            motivo = validar_anotacao(dispositivos, anotacao)
            if motivo:
                auditoria["descartadas"][motivo] += 1
                continue
            obrigacoes.append(_entrada_aceita(anotacao, modelo, indice))
            auditoria["aceitas"] += 1

    integridade = hashlib.sha256(corpus.read_bytes()).hexdigest()
    referencia = json.loads(fonte.read_text(encoding="utf-8")) if fonte.exists() else {}
    dados = {
        "escopo": "LGPD (Lei nº 13.709/2018), arts. 37 a 51",
        "fonte": {"url": referencia.get("url"), "sha256": integridade},
        "dispositivos": sorted(dispositivos),
        "obrigacoes": obrigacoes,
        "auditoria": auditoria,
        "aviso": "Ferramenta de apoio à leitura; não constitui aconselhamento jurídico.",
    }
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return dados


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera dados do mapa de obrigações LGPD.")
    parser.add_argument("--corpus", type=pathlib.Path, default=CORPUS_PADRAO)
    parser.add_argument("--anotacoes", type=pathlib.Path, default=ANOTACOES_PADRAO)
    parser.add_argument("--saida", type=pathlib.Path, default=SAIDA_PADRAO)
    parser.add_argument("--fonte", type=pathlib.Path, default=FONTE_PADRAO)
    args = parser.parse_args()
    dados = gerar(args.corpus, sorted(args.anotacoes.glob("*.json")), args.saida, args.fonte)
    print(f"{dados['auditoria']['aceitas']} obrigações aceitas; {dados['auditoria']['brutas'] - dados['auditoria']['aceitas']} descartadas")


if __name__ == "__main__":
    main()
