"""
Teste de Aderência ao Padrão PANVIEIRA (TAP-PAN)

Procedimento estatístico em 4 etapas para verificar se um sistema semiótico
realmente adere ao padrão PANVIEIRA — e não apenas a uma aproximação superficial.

Referência: Proposição 6 e §3.5 do preprint PANVIEIRA (Machado, 2026).

Cada etapa termina num de três estados: ``satisfeita``, ``nao_satisfeita`` ou
``evidencia_insuficiente``. O resultado global é ``aderente`` somente se as
quatro etapas forem satisfeitas, ``nao_aderente`` se alguma não for, e
``evidencia_insuficiente`` nos demais casos. Ausência de significância ou
amostra insuficiente não refutam a estrutura; apenas não a confirmam.

Componente EXPERIMENTAL (SPEC §6): resultados não devem ser publicados como
evidência de aderência. Questões científicas abertas: REV-02 (etapa 1),
REV-03 (validade do modelo gaussiano isotrópico da etapa 4), REV-12
(não rejeição ≠ evidência de independência); ver
``docs/research/PANV-SCIENTIFIC-BACKLOG.md``.
"""
import numpy as np
from typing import Callable, List, Dict, Optional
from scipy import stats
from collections import Counter

from semiomorfologia.motor.operadores import IDENTIFICADO, contract_texto
from semiomorfologia.similaridade.validacao_vetorial import (
    tem_norma_nula,
    validar_cadeias,
    validar_matriz,
)

SATISFEITA = "satisfeita"
NAO_SATISFEITA = "nao_satisfeita"
INSUFICIENTE = "evidencia_insuficiente"

ADERENTE = "aderente"
NAO_ADERENTE = "nao_aderente"

# Modelos nulos previstos no preprint (§3.5, etapa 4) e ainda não implementados.
NULOS_PREVISTOS = ("cadeia_de_markov", "lda", "automato_finito")


class ResultadoTAPPAN:
    """Resultado completo do TAP-PAN com todas as 4 etapas."""
    def __init__(self):
        self.etapa1_invariancia: Optional[float] = None  # diagnóstico bootstrap
        self.etapa1_variancia_G: Optional[float] = None
        self.etapa1_estado: Optional[str] = None
        self.etapa1_motivo: str = ""
        self.etapa2_chi2: Optional[float] = None
        self.etapa2_p_valor: Optional[float] = None
        self.etapa2_info_mutua: Optional[float] = None
        self.etapa2_estado: Optional[str] = None
        # "nao_rejeicao": p > α não rejeita a independência; não é evidência positiva dela
        self.etapa2_interpretacao: str = "nao_rejeicao"
        self.etapa2_motivo: str = ""
        self.etapa3_erros: List[float] = []
        self.etapa3_erro_medio: Optional[float] = None
        self.etapa3_G_por_exclusao: List[Optional[str]] = []
        self.etapa3_erro_medio_centroide: Optional[float] = None  # diagnóstico legado
        self.etapa3_estado: Optional[str] = None
        self.etapa3_motivo: str = ""
        self.etapa4_aic_pan: Optional[float] = None
        self.etapa4_bic_pan: Optional[float] = None
        self.etapa4_aicc_pan: Optional[float] = None  # diagnóstico (AIC corrigido)
        self.etapa4_resultados_nulos: Dict[str, Dict[str, float]] = {}
        self.etapa4_amostra_suficiente: Optional[bool] = None
        self.etapa4_nulos_previstos_ausentes = NULOS_PREVISTOS
        self.etapa4_estado: Optional[str] = None
        self.etapa4_motivo: str = ""
        self.G_identificado: Optional[str] = None
        self.proveniencia_espaco: Dict[str, object] = {}
        self.estado: str = INSUFICIENTE
        self.motivo: str = ""
        self.aderencia_global: Optional[float] = None  # diagnóstico 0-1, não é probabilidade
        self.aderencia: bool = False


class TAPPAN:
    """
    Teste de Aderência ao Padrão PANVIEIRA (TAP-PAN).

    Etapas:
        1. Invariância de G — variância angular das instâncias no espaço semântico
        2. Independência entre {Sᵢ} e {Cᵢ} — qui-quadrado + informação mútua
        3. Validação cruzada por exclusão — remove (Sₖ, Cₖ), re-estima G por
           ABSTRACT e reconstrói a instância removida
        4. Benchmark contra modelos nulos — AIC e BIC contra todos os nulos

    O espaço vetorial padrão é o backend lexical ``hash_bow`` do
    :class:`MotorSemantico` (função φ fixa, com proveniência registrada).
    """

    def __init__(self, epsilon1: float = 0.15, epsilon2: float = 0.3,
                 alpha: float = 0.05, semente: int = 42,
                 compor: Optional[Callable[[str, str, str], str]] = None,
                 motor=None):
        self.semente = semente  # reprodutibilidade do bootstrap
        self.epsilon1 = epsilon1  # limiar variância G
        self.epsilon2 = epsilon2  # limiar erro predição
        self.alpha = alpha  # nível de significância
        self.compor = compor or (lambda s, g, c: f"{s} {g} {c}")
        self._motor = motor

    @property
    def motor(self):
        if self._motor is None:
            from semiomorfologia.similaridade.semantica import MotorSemantico
            self._motor = MotorSemantico()
        return self._motor

    def executar(self, instancias: List[str], S_labels: List[str],
                 C_labels: List[str], embeddings: Optional[np.ndarray] = None,
                 n_bootstrap: int = 1000) -> ResultadoTAPPAN:
        """
        Executa as 4 etapas do TAP-PAN.

        Args:
            instancias: Lista de instâncias completas eᵢ = Sᵢ ⊗ G ⊗ Cᵢ
            S_labels: Diferenciadores correspondentes
            C_labels: Loci correspondentes
            embeddings: Matriz (n, d) — se None, usa o MotorSemantico (hash_bow)
            n_bootstrap: Número de iterações bootstrap da etapa 1

        Returns:
            ResultadoTAPPAN com todas as métricas e estados
        """
        resultado = ResultadoTAPPAN()
        instancias = validar_cadeias(instancias, "instancias")
        S_labels = validar_cadeias(S_labels, "S_labels")
        C_labels = validar_cadeias(C_labels, "C_labels")
        n = len(instancias)
        if not (n == len(S_labels) == len(C_labels)):
            raise ValueError("Tamanhos inconsistentes entre instâncias, S e C")

        if embeddings is None:
            embeddings = self._vetorizar(instancias)
            resultado.proveniencia_espaco["etapas_1_e_4"] = self.motor.proveniencia()
        else:
            resultado.proveniencia_espaco["etapas_1_e_4"] = {
                "modalidade": "fornecido_pelo_chamador", "identidade": "unknown"}
        embeddings = validar_matriz(embeddings, n)

        g = contract_texto(instancias)
        resultado.G_identificado = g.G if g.estado == IDENTIFICADO else None

        self._etapa1_invariancia(embeddings, resultado, n_bootstrap)
        self._etapa2_independencia(S_labels, C_labels, resultado)
        self._etapa3_validacao_cruzada(instancias, S_labels, C_labels, embeddings, resultado)
        self._etapa4_benchmark(instancias, embeddings, resultado)

        resultado.aderencia = self._calcular_aderencia(resultado)
        resultado.aderencia_global = self._score_global(resultado)
        return resultado

    # --- vetorização --------------------------------------------------------

    def _vetorizar(self, textos: List[str]) -> np.ndarray:
        vetores = [self.motor.vetorizar(t) for t in textos]
        dim = next((len(v) for v in vetores if v is not None), 1)
        return np.array([v if v is not None else [0.0] * dim for v in vetores], dtype=float)

    def _tfidf_embeddings(self, textos: List[str]) -> np.ndarray:
        """TF-IDF ajustado à própria entrada (legado; não é uma função φ fixa).

        O IDF atribui o menor peso aos termos presentes em todas as
        instâncias, isto é, justamente ao invariante G.
        """
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.decomposition import TruncatedSVD
            # token_pattern r'(?u)\b\w+\b' aceita tokens de 1 char
            vec = TfidfVectorizer(max_features=100, token_pattern=r'(?u)\b\w+\b')
            X = vec.fit_transform(textos)
            if X.shape[1] == 0:
                return self._hash_embeddings(textos)
            if X.shape[1] > 50:
                svd = TruncatedSVD(n_components=50, random_state=42)
                X = svd.fit_transform(X)
            return X.toarray() if hasattr(X, 'toarray') else X
        except (ImportError, ValueError):
            return self._hash_embeddings(textos)

    def _hash_embeddings(self, textos: List[str]) -> np.ndarray:
        """Fallback mínimo usando hash fingerprints (legado)."""
        dim = 64
        mat = np.zeros((len(textos), dim))
        for i, t in enumerate(textos):
            for j, ch in enumerate(t[:dim*4]):
                mat[i, j % dim] += ord(ch) * (0.1 ** (j // dim))
            norm = np.linalg.norm(mat[i])
            if norm > 0:
                mat[i] /= norm
        return mat

    @staticmethod
    def _cosseno(u: np.ndarray, v: np.ndarray) -> Optional[float]:
        nu, nv = np.linalg.norm(u), np.linalg.norm(v)
        if nu == 0 or nv == 0:
            return None
        return float(np.clip(np.dot(u, v) / (nu * nv), -1.0, 1.0))

    # --- etapas -------------------------------------------------------------

    def _etapa1_invariancia(self, embeddings: np.ndarray, resultado: ResultadoTAPPAN,
                            n_bootstrap: int = 1000):
        """
        Etapa 1 — Invariância de G.
        Mede a variância angular entre os embeddings das instâncias.
        Baixa variância = G invariante: Var < ε₁.
        """
        n = len(embeddings)
        if n < 2:
            resultado.etapa1_estado, resultado.etapa1_motivo = INSUFICIENTE, "menos de duas instâncias"
            return
        if tem_norma_nula(embeddings):
            resultado.etapa1_estado = INSUFICIENTE
            resultado.etapa1_motivo = "instância sem representação vetorial"
            return

        centroides = np.mean(embeddings, axis=0)
        centroides_norm = centroides / (np.linalg.norm(centroides) + 1e-10)
        cossenos = np.array([np.dot(e / np.linalg.norm(e), centroides_norm) for e in embeddings])
        resultado.etapa1_variancia_G = float(np.var(1 - cossenos))

        # Diagnóstico bootstrap (não entra no critério da etapa)
        bootstrap_vars = []
        rng = np.random.RandomState(self.semente)
        for _ in range(n_bootstrap):
            sample = embeddings[rng.choice(n, n, replace=True)]
            cent = np.mean(sample, axis=0)
            cent_norm = cent / (np.linalg.norm(cent) + 1e-10)
            cos_sample = [np.dot(e / np.linalg.norm(e), cent_norm) for e in sample]
            bootstrap_vars.append(np.var(1 - np.array(cos_sample)))
        resultado.etapa1_invariancia = float(
            np.mean(np.array(bootstrap_vars) <= resultado.etapa1_variancia_G))

        ok = resultado.etapa1_variancia_G < self.epsilon1
        resultado.etapa1_estado = SATISFEITA if ok else NAO_SATISFEITA
        resultado.etapa1_motivo = f"Var = {resultado.etapa1_variancia_G:.6f}; ε₁ = {self.epsilon1}"

    def _etapa2_independencia(self, S_labels: List[str], C_labels: List[str],
                              resultado: ResultadoTAPPAN):
        """
        Etapa 2 — Independência entre {Sᵢ} e {Cᵢ}.
        Teste qui-quadrado + informação mútua.

        O qui-quadrado só é interpretado quando a aproximação assintótica é
        válida (regra de Cochran: nenhuma frequência esperada < 1 e no máximo
        20% das células com frequência esperada < 5). Fora disso a etapa
        registra evidência insuficiente; a estatística continua disponível
        como diagnóstico.
        """
        matriz = self._contingencia(S_labels, C_labels)
        self._qui_quadrado(matriz, resultado)
        resultado.etapa2_info_mutua = self._informacao_mutua_normalizada(matriz)

    @staticmethod
    def _contingencia(S_labels: List[str], C_labels: List[str]) -> np.ndarray:
        todos_S = sorted(set(S_labels))
        todos_C = sorted(set(C_labels))
        matriz = np.zeros((len(todos_S), len(todos_C)))
        for (s, c), count in Counter(zip(S_labels, C_labels)).items():
            matriz[todos_S.index(s), todos_C.index(c)] = count
        return matriz

    def _qui_quadrado(self, matriz: np.ndarray, resultado: ResultadoTAPPAN) -> None:
        if matriz.shape[0] < 2 or matriz.shape[1] < 2:
            resultado.etapa2_estado = INSUFICIENTE
            resultado.etapa2_motivo = "S ou C com uma única categoria; independência não testável"
            return
        chi2, p, dof, expected = stats.chi2_contingency(matriz)
        resultado.etapa2_chi2 = float(chi2)
        resultado.etapa2_p_valor = float(p)
        if expected.min() < 1 or float(np.mean(expected < 5)) > 0.2:
            resultado.etapa2_estado = INSUFICIENTE
            resultado.etapa2_motivo = (
                "aproximação do qui-quadrado inválida (regra de Cochran): "
                f"menor frequência esperada {expected.min():.3f}")
            return
        resultado.etapa2_estado = SATISFEITA if p > self.alpha else NAO_SATISFEITA
        resultado.etapa2_motivo = (f"p = {p:.4f}; α = {self.alpha}; "
                                   + ("independência não rejeitada (não é evidência positiva)"
                                      if p > self.alpha else "independência rejeitada"))

    @staticmethod
    def _entropia(marginais: np.ndarray) -> float:
        q = marginais[marginais > 0]
        return float(-np.sum(q * np.log2(q)))

    def _informacao_mutua_normalizada(self, matriz: np.ndarray) -> float:
        """I(S; C) / (H(S) + H(C)), diagnóstico."""
        total = matriz.sum()
        if total <= 0:
            return 0.0
        pxy = matriz / total
        px, py = pxy.sum(axis=1), pxy.sum(axis=0)
        nz = pxy > 0
        mi = float(np.sum(pxy[nz] * np.log2(pxy[nz] / np.outer(px, py)[nz])))
        denom = self._entropia(px) + self._entropia(py)
        return float(mi / denom) if denom > 0 else 0.0

    def _etapa3_validacao_cruzada(self, instancias: List[str], S_labels: List[str],
                                   C_labels: List[str], embeddings: np.ndarray,
                                   resultado: ResultadoTAPPAN):
        """
        Etapa 3 — Validação cruzada por exclusão (preprint §3.5).

        Para cada k: remove (Sₖ, Cₖ), re-estima G a partir das instâncias
        restantes por ABSTRACT, reconstrói êₖ = Sₖ ⊗ Gₖ ⊗ Cₖ e mede o erro de
        predição εₖ = 1 − cos(φ(êₖ), φ(eₖ)) no espaço fixo do MotorSemantico.
        A etapa é satisfeita se εₖ < ε₂ para todo k.
        """
        n = len(instancias)

        # Diagnóstico legado: distância de cada instância ao centróide das demais
        if n >= 2:
            erros_c = []
            for k in range(n):
                cos = self._cosseno(embeddings[k],
                                    np.mean(embeddings[[i for i in range(n) if i != k]], axis=0))
                erros_c.append(1.0 if cos is None else 1 - cos)
            resultado.etapa3_erro_medio_centroide = float(np.mean(erros_c))

        if n < 3:
            resultado.etapa3_estado = INSUFICIENTE
            resultado.etapa3_motivo = "exclusão deixa menos de duas instâncias para re-estimar G"
            return

        erros, gs, falhas = [], [], []
        for k in range(n):
            resto = [instancias[i] for i in range(n) if i != k]
            r = contract_texto(resto)
            gs.append(r.G if r.estado == IDENTIFICADO else None)
            if r.estado != IDENTIFICADO:
                falhas.append(f"k={k}: {r.estado}")
                continue
            reconstruida = self.compor(S_labels[k], r.G, C_labels[k])
            v_rec = self.motor.vetorizar(reconstruida)
            v_obs = self.motor.vetorizar(instancias[k])
            cos = None if v_rec is None or v_obs is None else self._cosseno(
                np.array(v_rec), np.array(v_obs))
            if cos is None:
                falhas.append(f"k={k}: sem representação vetorial")
                continue
            erros.append(1 - cos)

        resultado.etapa3_G_por_exclusao = gs
        resultado.proveniencia_espaco["etapa_3"] = self.motor.proveniencia()
        if falhas:
            resultado.etapa3_estado = INSUFICIENTE
            resultado.etapa3_motivo = "G não re-estimável em todas as exclusões: " + "; ".join(falhas)
            resultado.etapa3_erros = [float(e) for e in erros]
            return
        resultado.etapa3_erros = [float(e) for e in erros]
        resultado.etapa3_erro_medio = float(np.mean(erros))
        ok = max(erros) < self.epsilon2
        resultado.etapa3_estado = SATISFEITA if ok else NAO_SATISFEITA
        resultado.etapa3_motivo = f"max εₖ = {max(erros):.4f}; ε₂ = {self.epsilon2}"

    @staticmethod
    def _criterios_informacao(residuos: float, N: int, k: int) -> Dict[str, float]:
        """AIC, AICc e BIC do modelo gaussiano isotrópico com N observações escalares.

        -2 log L = N log(RSS / N) + constante; a constante é comum aos modelos
        ajustados aos mesmos dados e não altera as comparações.
        """
        termo = N * np.log(residuos / N)
        aic = 2 * k + termo
        aicc = aic + (2 * k * (k + 1)) / (N - k - 1) if N - k - 1 > 0 else float("inf")
        return {"aic": float(aic), "aicc": float(aicc), "bic": float(k * np.log(N) + termo),
                "k": k}

    def _etapa4_benchmark(self, instancias: List[str], embeddings: np.ndarray,
                           resultado: ResultadoTAPPAN):
        """
        Etapa 4 — Benchmark contra modelos nulos via AIC/BIC.
        Compara o PANVIEIRA contra a média escalar global.

        Modelo PANVIEIRA: gaussiano isotrópico com centróide por dimensão
        (d parâmetros) e uma variância; nulo: média escalar e uma variância.
        Ambos descrevem as N = n·d coordenadas, e a verossimilhança usa N
        (REV-03). AIC/BIC exigem N > k + 1; resíduo nulo torna a
        verossimilhança ilimitada. Nos dois casos a etapa registra evidência
        insuficiente. A adequação do modelo gaussiano a vetores lexicais
        normalizados é questão científica aberta (REV-03).
        """
        n, d = embeddings.shape
        N = n * d
        residuos_pan = float(np.sum((embeddings - np.mean(embeddings, axis=0)) ** 2))
        residuos_null1 = float(np.sum((embeddings - np.mean(embeddings)) ** 2))
        # Com k = d + 1 nos dois modelos, AIC_PAN <= AIC_nulo seria identidade
        # algébrica (o centróide por dimensão nunca tem resíduo maior que a
        # média escalar), e a etapa 4 não poderia falhar.
        k_pan, k_null1 = d + 1, 2
        resultado.etapa4_amostra_suficiente = N > max(k_pan, k_null1) + 1
        if min(residuos_pan, residuos_null1) <= 0:
            resultado.etapa4_estado = INSUFICIENTE
            resultado.etapa4_motivo = "variância residual nula: verossimilhança ilimitada"
            return
        pan = self._criterios_informacao(residuos_pan, N, k_pan)
        resultado.etapa4_aic_pan, resultado.etapa4_bic_pan = pan["aic"], pan["bic"]
        resultado.etapa4_aicc_pan = pan["aicc"]
        resultado.etapa4_resultados_nulos["media_global"] = self._criterios_informacao(
            residuos_null1, N, k_null1)
        self._avaliar_etapa4(resultado, k_pan)

    @staticmethod
    def _comparacao_disponivel(resultado: ResultadoTAPPAN) -> bool:
        tem_pan = None not in (resultado.etapa4_aic_pan, resultado.etapa4_bic_pan)
        return tem_pan and bool(resultado.etapa4_resultados_nulos)

    def _avaliar_etapa4(self, resultado: ResultadoTAPPAN, k_pan: Optional[int] = None):
        """Agrega os modelos nulos: o PANVIEIRA só é aceito se AIC_PAN < AIC_nulo
        e BIC_PAN < BIC_nulo para todos os nulos testados (preprint §3.5)."""
        nulos = resultado.etapa4_resultados_nulos
        if not self._comparacao_disponivel(resultado):
            resultado.etapa4_estado, resultado.etapa4_motivo = INSUFICIENTE, "sem modelos para comparar"
            return
        if resultado.etapa4_amostra_suficiente is False:
            resultado.etapa4_estado = INSUFICIENTE
            resultado.etapa4_motivo = (
                f"amostra insuficiente para AIC/BIC (N = n·d deve exceder k + 1; k_PAN = {k_pan})")
            return
        vencidos = [nome for nome, r in nulos.items() if not self._supera(resultado, r)]
        resultado.etapa4_estado = NAO_SATISFEITA if vencidos else SATISFEITA
        resultado.etapa4_motivo = (
            "PANVIEIRA não supera: " + ", ".join(sorted(vencidos)) if vencidos
            else f"PANVIEIRA supera os {len(nulos)} nulos testados em AIC e BIC")

    @staticmethod
    def _supera(resultado: ResultadoTAPPAN, nulo: Dict[str, float]) -> bool:
        aic_menor = resultado.etapa4_aic_pan < nulo["aic"]
        bic_menor = resultado.etapa4_bic_pan < nulo["bic"]
        return aic_menor and bic_menor

    def _calcular_aderencia(self, resultado: ResultadoTAPPAN) -> bool:
        """
        Agrega as quatro etapas: aderente somente se todas forem satisfeitas;
        não aderente se alguma não for; evidência insuficiente nos demais casos.
        """
        estados = [resultado.etapa1_estado, resultado.etapa2_estado,
                   resultado.etapa3_estado, resultado.etapa4_estado]
        if NAO_SATISFEITA in estados:
            resultado.estado = NAO_ADERENTE
            resultado.motivo = "etapa(s) não satisfeita(s): " + ", ".join(
                str(i + 1) for i, e in enumerate(estados) if e == NAO_SATISFEITA)
        elif all(e == SATISFEITA for e in estados):
            resultado.estado = ADERENTE
            resultado.motivo = "as quatro etapas foram satisfeitas"
        else:
            resultado.estado = INSUFICIENTE
            resultado.motivo = "etapa(s) sem evidência suficiente: " + ", ".join(
                str(i + 1) for i, e in enumerate(estados) if e != SATISFEITA)
        return resultado.estado == ADERENTE

    def _score_global(self, resultado: ResultadoTAPPAN) -> Optional[float]:
        """Diagnóstico 0-1 das etapas 1-3; ausente se alguma etapa não foi avaliada."""
        estados = (resultado.etapa1_estado, resultado.etapa2_estado,
                   resultado.etapa3_estado, resultado.etapa4_estado)
        if INSUFICIENTE in estados or None in estados:
            return None
        scores = [
            max(0, 1 - resultado.etapa1_variancia_G / self.epsilon1),
            min(1, resultado.etapa2_p_valor / (2 * self.alpha)),
            max(0, 1 - resultado.etapa3_erro_medio / self.epsilon2),
        ]
        return float(np.mean(scores))
