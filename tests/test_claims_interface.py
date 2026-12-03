"""Contratos editoriais, comportamentais e comerciais da sprint TSK-010."""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

RAIZ = pathlib.Path(__file__).resolve().parents[1]
WEB = (RAIZ / "src" / "semiomorfologia" / "web" / "index.html").read_text(encoding="utf-8")
LANDING = (RAIZ / "docs" / "index.html").read_text(encoding="utf-8")
DADOS = json.loads((RAIZ / "src" / "semiomorfologia" / "web" / "dados" / "obrigacoes.json").read_text(encoding="utf-8"))
AVISO = (
    "Ferramenta de apoio à leitura. As propostas de obrigações vêm de modelos de linguagem "
    "e são submetidas ao procedimento de conferência literal contra o dispositivo. A conferência "
    "literal não comprova que a interpretação está correta. A classificação de determinados "
    "dispositivos foi decidida pela curadoria do projeto, que não equivale a revisão jurídica "
    "especializada. A tabela não é uma lista de obrigações juridicamente validadas, não afirma "
    "cumprimento ou descumprimento da lei e não constitui aconselhamento jurídico. Na dúvida, "
    "prevalece o texto oficial. Não há registro de validação jurídica especializada neste conjunto."
)


def normalizar(texto):
    return " ".join(re.sub(r"<[^>]+>", " ", texto).split())


def bloco_interface():
    match = re.search(
        r"/\* claims:inicio \*/(.*?)(?=fetch\(\"/static/dados/obrigacoes\.json\")",
        WEB,
        re.S,
    )
    assert match, "helpers e montagem jurídica ausentes"
    return match.group(1)


def executar_claims():
    if not shutil.which("node"):
        pytest.skip("Node.js indisponível: não é possível executar os testes comportamentais JavaScript.")
    script = """
const elementos = {};
function elemento() { return { hidden: false, textContent: "", innerHTML: "" }; }
for (const seletor of [
  "#selo", "#conta", "#kwic", "#cards", "#gov-cards", "#gov-texto",
  "#selo-jur", "#conta-jur", "#f-disp", "#obrigacoes tbody", "#jur-trilha"
]) elementos[seletor] = elemento();
const $ = seletor => elementos[seletor];
const esc = valor => String(valor ?? "");
let D = { ocorrencias: [{ id: "h" }] };
let J = { obrigacoes: [{ id: "j" }] };
""" + bloco_interface() + """
const hashes = [
  indicadorHashHistorico(true), indicadorHashHistorico(false), indicadorHashHistorico(),
  indicadorHashHistorico(null), indicadorHashHistorico("true"), indicadorHashHistorico("false"),
  indicadorHashHistorico(1), indicadorHashHistorico(0), indicadorHashHistorico({}),
  indicadorHashHistorico([]), indicadorHashHistorico(null, true)
];
const origem = [
  origemClasse({classe:"dever", classe_origem:"curadoria"}),
  origemClasse({classe:"dever", classe_origem:"padrao_gerador"}),
  origemClasse({classe:"dever"})
];
const curadoria = {
  versao: "v", data: "2026-12-02", decidido_por: "Curador registrado",
  natureza: "Natureza histórica registrada",
  pareceres_consultados: ["Claude (Anthropic)", "GPT 5.6 Terra, via Kiro", "agente jurídico do Microsoft 365 Copilot"],
  classes: {dever: "Definição"},
  decisoes: [
    {questao: "Q1", decisao: "D1", fundamento: "F1", convergencia: "três pareceres concordantes"},
    {questao: "Q2", decisao: "D2", fundamento: "F2"}
  ]
};
J = {curadoria, obrigacoes: [{id: "j"}]};
const trilhaCuradoria = curadoriaJuridica();
apresentarSeloJuridico(34, 3);
const seloJuridicoAposSucesso = {...elementos["#selo-jur"]};
limparJuridico("Falha durante a montagem jurídica.");
const estadoJuridicoFalho = {
  dadosNulos: J === null, seloOculto: elementos["#selo-jur"].hidden,
  contador: elementos["#conta-jur"].textContent, tabela: elementos["#obrigacoes tbody"].innerHTML,
  trilha: elementos["#jur-trilha"].innerHTML, filtro: elementos["#f-disp"].innerHTML
};
apresentarSeloHumanidades(1);
const seloHumanidadesAposSucesso = {...elementos["#selo"]};
limparHumanidades("Falha durante a montagem de Humanidades.");
const estadoHumanidadesFalho = {
  dadosNulos: D === null, seloOculto: elementos["#selo"].hidden,
  contador: elementos["#conta"].textContent, kwic: elementos["#kwic"].innerHTML,
  cards: elementos["#cards"].innerHTML, governanca: elementos["#gov-texto"].innerHTML
};
console.log(JSON.stringify({
  hashes, origem, contador: [contadorPropostas([], 4), contadorPropostas([{}], 4)],
  convergencia: [qualificarConvergencia("três pareceres concordantes"), qualificarConvergencia()],
  modelos: modelosQueTambemAnotam(curadoria.pareceres_consultados), trilhaCuradoria,
  seloJuridicoAposSucesso, estadoJuridicoFalho, seloHumanidadesAposSucesso, estadoHumanidadesFalho
}));
"""
    return json.loads(subprocess.check_output(["node", "-e", script], text=True))


def test_claims_proibidos_ausentes_nas_superficies_publicas():
    for proibido in ("anotação dupla às cegas", "revisor humano", "auditabilidade nativa"):
        assert proibido not in WEB.lower()
    for proibido in ("auditabilidade nativa", "garante recuperabilidade auditável", "STATUS: ESTASE PRESERVADA"):
        assert proibido.lower() not in LANDING.lower()
    assert "propostas de obrigações" in WEB
    assert "concordância entre modelos não comprova acurácia" in WEB.lower()


def test_aviso_canonico_e_limites_sao_coerentes():
    aviso_ui = re.search(r'<p id="aviso-juridico"[^>]*>(.*?)</p>', WEB, re.S).group(1)
    assert normalizar(aviso_ui) == AVISO
    assert DADOS["aviso"] == AVISO
    assert AVISO in (RAIZ / "README.md").read_text(encoding="utf-8")
    assert AVISO in (RAIZ / "corpus" / "juridico" / "README.md").read_text(encoding="utf-8")
    for claim in ("aviso-juridico", "selo-jur", "limite-literal-jur", "limite-curadoria-jur", "contador-propostas", "indicador-hash-historico"):
        assert f'data-claim="{claim}"' in WEB


def test_hash_historico_exige_booleano_estrito_e_indisponibilidade():
    resultado = executar_claims()
    assert resultado["hashes"] == [
        "Conferência SHA-256 do texto-fonte: positiva no registro.",
        "Conferência SHA-256 do texto-fonte: negativa no registro.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Registro de conferência indisponível.",
    ]


def test_montagem_com_sucesso_e_limpeza_de_falha_sao_comportamentais():
    resultado = executar_claims()
    assert "[hidden]{display:none!important}" in WEB
    assert resultado["seloJuridicoAposSucesso"] == {
        "hidden": False,
        "textContent": "34 propostas · 3 decisões de curadoria registradas",
        "innerHTML": "",
    }
    assert resultado["estadoJuridicoFalho"] == {
        "dadosNulos": True,
        "seloOculto": True,
        "contador": "Registro de conferência indisponível.",
        "tabela": '<tr><td colspan="8">Falha durante a montagem jurídica.</td></tr>',
        "trilha": '<p id="indicador-hash-historico" data-claim="indicador-hash-historico">Registro de conferência indisponível.</p>',
        "filtro": '<option value="">Todos os dispositivos</option>',
    }
    assert resultado["seloHumanidadesAposSucesso"] == {
        "hidden": False,
        "textContent": "Anotação dupla por modelos · 1 propostas",
        "innerHTML": "",
    }
    humanidades = resultado["estadoHumanidadesFalho"]
    assert humanidades["dadosNulos"] and humanidades["seloOculto"]
    assert humanidades["contador"] == ""
    assert "Falha durante a montagem de Humanidades." in humanidades["kwic"]
    assert "Falha durante a montagem de Humanidades." in humanidades["cards"]
    assert "Falha durante a montagem de Humanidades." in humanidades["governanca"]


def test_contador_origem_e_curadoria_preservam_rastreabilidade():
    resultado = executar_claims()
    assert resultado["contador"] == ["Nenhuma proposta neste filtro.", "1 de 4 propostas"]
    assert resultado["origem"] == [
        "dever · decisão de curadoria",
        "dever · regra padrão do gerador (sem decisão de curadoria)",
        "dever · origem não registrada",
    ]
    assert resultado["modelos"] == ["Claude", "GPT 5.6 Terra"]
    assert resultado["convergencia"] == [
        "Convergência conforme declarada pela curadoria; pareceres não publicados. Declaração registrada: três pareceres concordantes.",
        "Convergência conforme declarada pela curadoria; pareceres não publicados. Declaração de convergência não registrada.",
    ]
    for registro in (
        "Curador registrado", "Natureza histórica registrada", "Claude (Anthropic)",
        "GPT 5.6 Terra, via Kiro", "agente jurídico do Microsoft 365 Copilot",
        "Dois dos modelos também atuaram como anotadores neste conjunto: Claude e GPT 5.6 Terra.",
    ):
        assert registro in resultado["trilhaCuradoria"]
    assert resultado["trilhaCuradoria"].count("Convergência conforme declarada pela curadoria; pareceres não publicados.") == 2
    assert {o["classe_origem"] for o in DADOS["obrigacoes"]} <= {"curadoria", "padrao_gerador"}
    assert "validacao_humana" in DADOS["obrigacoes"][0]


def test_seo_navegacao_e_gate_de_analogias_permanecem():
    for texto, url in ((LANDING, "https://guilherme-machado-ceo.github.io/semiomorfologia-vieiriana/"), (WEB, "https://panvieira.hubstry.dev/")):
        assert f'href="{url}"' in texto
        assert f'content="{url}"' in texto
    assert "Explorar a demonstração" in LANDING
    assert "Conversar sobre um projeto-piloto" in LANDING
    assert "https://www.linkedin.com/in/guilhermegoncalvesmachado" in LANDING
    assert "https://guilherme-machado-ceo.github.io/semiomorfologia-vieiriana/" in WEB
    assert "Analogias" not in LANDING
    assert "O módulo só entra em operação depois de demonstrar, em teste cego" in WEB
    assert "Nesta vertical, não há registro de decisão de curadoria" in WEB
