"""
Extrai do HTML compilado do Planalto o texto vigente dos arts. 37 a 51 da
LGPD (Lei 13.709/2018), um dispositivo por linha, com rótulo.

Uso:
    python scripts/extrair_lgpd.py CAMINHO_DO_HTML

O HTML é baixado à parte (o script não acessa a rede) de
https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm

Saídas:
    corpus/juridico/lgpd-arts-37-51.txt   (RÓTULO<TAB>texto, uma linha por dispositivo)
    corpus/juridico/fonte.json            (URL, coleta, SHA-256 e regra de limpeza)

Regra de limpeza: ver REGRA abaixo (também gravada em fonte.json).
"""
import hashlib
import html.parser
import json
import pathlib
import re
import sys
from datetime import datetime, timezone

RAIZ = pathlib.Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "corpus" / "juridico"
TXT = DESTINO / "lgpd-arts-37-51.txt"
FONTE = DESTINO / "fonte.json"
URL = "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm"
PRIMEIRO, ULTIMO = 37, 51
REGRA = [
    "Decodifica o HTML como windows-1252 (a página não declara outra codificação).",
    "Cada <p> é um parágrafo; o texto é a concatenação dos nós de texto, com espaços colapsados.",
    "Texto dentro de <strike>, <s>, <del> ou de elemento com 'text-decoration: line-through' "
    "é descartado (redação revogada tachada).",
    "Notas editoriais entre parênteses são removidas: (Incluído…), (Redação dada…), (Vide…), "
    "(Promulgação…), (Regulamento…), e a palavra 'Vigência' das âncoras; espaço antes de pontuação é removido.",
    "Parágrafos que, depois disso, contêm '(VETADO)', '(Revogado)' ou '(Revogada)' são descartados "
    "por inteiro e listados em 'descartados'.",
    "Recorte: do parágrafo que começa com 'Art. 37.' até o anterior ao que começa com 'Art. 52.'; "
    "títulos de capítulo e seção ficam fora.",
    "Rótulo: 'Art. N', seguido de ', parágrafo único' ou ', § Nº', de ', I' (inciso, romano) e de "
    "', a' (alínea), conforme o início do parágrafo.",
]

TACHADOS = {"strike", "s", "del"}
NOTA = re.compile(r"\((?:Incluíd|Redação dada|Vide|Promulgação|Regulamento)[^)]*\)", re.I)
DESCARTE = re.compile(r"\((?:VETADO|Revogad[oa])", re.I)
ART = re.compile(r"^Art\. (\d+)(?:º|°)?(?:-[A-Z])?\.?\s")
PAR = re.compile(r"^§ (\d+)º\s")
UNICO = re.compile(r"^Parágrafo único\.?\s")
INCISO = re.compile(r"^([IVXLC]+) - ")
ALINEA = re.compile(r"^([a-z])\) ")


class _Paragrafos(html.parser.HTMLParser):
    """Texto de cada <p>, sem o que estiver tachado."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paragrafos, self._atual, self._pilha = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self._fechar()
            self._atual, self._pilha = [], []
            return
        if tag in ("br", "img", "meta", "link", "hr", "input"):
            return
        estilo = (dict(attrs).get("style") or "").replace(" ", "").lower()
        self._pilha.append((tag, tag in TACHADOS or "line-through" in estilo))

    def handle_endtag(self, tag):
        if tag == "p":
            self._fechar()
            return
        for i in range(len(self._pilha) - 1, -1, -1):
            if self._pilha[i][0] == tag:
                del self._pilha[i:]
                break

    def handle_data(self, data):
        if self._atual is not None and not any(t for _, t in self._pilha):
            self._atual.append(data)

    def _fechar(self):
        if self._atual is not None:
            self.paragrafos.append(" ".join("".join(self._atual).split()))
        self._atual = None

    def close(self):
        super().close()
        self._fechar()


def limpar(texto):
    texto = NOTA.sub(" ", texto)
    texto = re.sub(r"\bVigência\b", " ", texto)
    texto = " ".join(texto.split())
    return re.sub(r"\s+([.,;:])", r"\1", texto)


def _rotulo(texto, eh_artigo, art, par, inc):
    """(rótulo ou None, par, inc) do parágrafo, atualizando a posição na hierarquia."""
    if eh_artigo:
        return art, par, inc
    if UNICO.match(texto):
        return f"{art}, parágrafo único", "parágrafo único", None
    m = PAR.match(texto)
    if m:
        par = f"§ {m.group(1)}º"
        return f"{art}, {par}", par, None
    m = INCISO.match(texto)
    if m:
        inc = m.group(1)
        return ", ".join(x for x in (art, par, inc) if x), par, inc
    m = ALINEA.match(texto)
    if m:
        return ", ".join(x for x in (art, par, inc, m.group(1)) if x), par, inc
    return None, par, inc  # títulos de capítulo e seção


def rotular(paragrafos):
    """[(rótulo, texto)] dos arts. PRIMEIRO..ULTIMO; [(texto, motivo)] descartados."""
    linhas, descartados = [], []
    art = par = inc = None
    dentro = False
    for bruto in paragrafos:
        texto = limpar(bruto)
        m = ART.match(texto)
        if m:
            n = int(m.group(1))
            if n == ULTIMO + 1:
                break
            dentro = PRIMEIRO <= n <= ULTIMO
            art, par, inc = f"Art. {n}", None, None
        if not dentro or not texto:
            continue
        if DESCARTE.search(texto):
            descartados.append({"texto": texto, "motivo": "vetado ou revogado"})
            continue
        rotulo, par, inc = _rotulo(texto, bool(m), art, par, inc)
        if rotulo:
            linhas.append((rotulo, texto))
    return linhas, descartados

def main(caminho):
    bruto = pathlib.Path(caminho).read_bytes()
    p = _Paragrafos()
    p.feed(bruto.decode("windows-1252"))
    p.close()
    linhas, descartados = rotular(p.paragrafos)
    rotulos = [r for r, _ in linhas]
    if len(set(rotulos)) != len(rotulos):
        raise SystemExit("rótulos repetidos: confira a regra de rotulagem")
    DESTINO.mkdir(parents=True, exist_ok=True)
    conteudo = "".join(f"{r}\t{t}\n" for r, t in linhas)
    TXT.write_bytes(conteudo.encode("utf-8"))
    fonte = {
        "norma": "Lei nº 13.709, de 14 de agosto de 2018 (LGPD), texto compilado",
        "recorte": f"arts. {PRIMEIRO} a {ULTIMO}",
        "url": URL,
        "coletado_em": datetime.fromtimestamp(pathlib.Path(caminho).stat().st_mtime, timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "coletado_em_origem": "data de modificação do HTML baixado (momento do download)",
        "html_sha256": hashlib.sha256(bruto).hexdigest(),
        "arquivo": TXT.name,
        "sha256": hashlib.sha256(conteudo.encode("utf-8")).hexdigest(),
        "dispositivos": len(linhas),
        "formato": "uma linha por dispositivo: RÓTULO<TAB>texto, UTF-8, fim de linha LF",
        "regra_de_limpeza": REGRA,
        "descartados": descartados,
        "extrator": "scripts/extrair_lgpd.py",
        "direitos": "Texto de lei, sem proteção autoral (Lei 9.610/1998, art. 8º, IV).",
    }
    FONTE.write_bytes((json.dumps(fonte, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(f"{len(linhas)} dispositivos, {len(descartados)} descartados -> {TXT.relative_to(RAIZ)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
