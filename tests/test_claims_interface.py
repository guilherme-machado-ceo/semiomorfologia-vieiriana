"""Contratos editoriais e comerciais da sprint TSK-010."""
import json
import pathlib
import re
import shutil
import subprocess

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


def bloco_claims():
    match = re.search(r"/\* claims:inicio \*/(.*?)/\* claims:fim \*/", WEB, re.S)
    assert match, "helpers puros de claims ausentes"
    return match.group(1)


def executar_claims():
    if not shutil.which("node"):
        return None
    script = bloco_claims() + "\nconsole.log(JSON.stringify({" \
        "hash:[indicadorHashHistorico(true),indicadorHashHistorico(false),indicadorHashHistorico()," \
        "indicadorHashHistorico('true'),indicadorHashHistorico(1),indicadorHashHistorico(null,true)]," \
        "origem:[origemClasse({classe:'dever',classe_origem:'curadoria'})," \
        "origemClasse({classe:'dever',classe_origem:'padrao_gerador'}),origemClasse({classe:'dever'})]," \
        "contador:[contadorPropostas([],4),contadorPropostas([{}],4)]}));"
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


def test_hash_historico_exige_booleano_estrito_e_falha_oculta_indicadores():
    resultado = executar_claims()
    if resultado is None:
        return
    assert resultado["hash"] == [
        "Conferência SHA-256 do texto-fonte: positiva no registro.",
        "Conferência SHA-256 do texto-fonte: negativa no registro.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Conferência SHA-256 do texto-fonte: não demonstrada.",
        "Registro de conferência indisponível.",
    ]
    assert '$("#selo-jur").hidden=true' in WEB
    assert "Dados jurídicos indisponíveis." in WEB


def test_contador_e_origem_da_classe_nao_inferem_validacao():
    resultado = executar_claims()
    if resultado is None:
        return
    assert resultado["contador"] == ["Nenhuma proposta neste filtro.", "1 de 4 propostas"]
    assert resultado["origem"] == [
        "dever · decisão de curadoria",
        "dever · regra padrão do gerador (sem decisão de curadoria)",
        "dever · origem não registrada",
    ]
    assert {o["classe_origem"] for o in DADOS["obrigacoes"]} <= {"curadoria", "padrao_gerador"}
    assert "validacao_humana" in DADOS["obrigacoes"][0]


def test_seo_e_navegacao_usam_urls_canonicas_autorizadas():
    for texto, url in ((LANDING, "https://guilherme-machado-ceo.github.io/semiomorfologia-vieiriana/"), (WEB, "https://panvieira.hubstry.dev/")):
        assert f'href="{url}"' in texto
        assert f'content="{url}"' in texto
    assert "Explorar a demonstração" in LANDING
    assert 'href="https://panvieira.hubstry.dev/"' in LANDING
    assert "Conversar sobre um projeto-piloto" in LANDING
    assert "https://www.linkedin.com/in/guilhermegoncalvesmachado" in LANDING
    assert "https://guilherme-machado-ceo.github.io/semiomorfologia-vieiriana/" in WEB
    assert "Analogias" not in LANDING


def test_analogias_permanece_bloqueada_e_limites_humanidades_permanecem():
    assert "O módulo só entra em operação depois de demonstrar, em teste cego" in WEB
    assert "Nesta vertical, não há registro de decisão de curadoria" in WEB
    assert "F1 de concordância estrita entre os dois anotadores (não é acurácia)." in WEB
    assert "Confiança declarada é o valor informado pelo próprio modelo" in WEB
