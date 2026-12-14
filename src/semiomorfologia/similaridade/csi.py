"""
Coerência Semântica Interna (CSI)

Métrica que distingue padrões semióticos genuínos de coincidências formais.
CSI(G, {Sᵢ}, {Cᵢ}) = (1/n) Σ sim(φ(eᵢ), ē_φ)

Referência: Proposição 7 e §3.6 do preprint PANVIEIRA (Machado, 2026).

φ é uma função de embebição fixa: a CSI observada e as CSIs da distribuição
nula são medidas no mesmo espaço. O padrão é o backend lexical ``hash_bow``
do :class:`MotorSemantico`, cuja proveniência acompanha o resultado. Um
TF-IDF reajustado a cada lista mudaria o espaço a cada amostra e, por
construção, daria o menor peso aos termos comuns a todas as instâncias,
isto é, a G.

Componente EXPERIMENTAL (SPEC §6). O limiar τ = p75 da distribuição nula
corresponde, pelo preprint, a um nível nominal de 0,25; não equivale à
significância convencional (REV-05). O valor-p de Monte Carlo é reportado
como diagnóstico. Evidência insuficiente nunca é classificada como negativa.
"""
import numpy as np
from typing import Callable, List, Optional, Sequence, Tuple

from semiomorfologia.similaridade.validacao_vetorial import (
    centroide_degenerado,
    tem_norma_nula,
    validar_cadeias,
    validar_matriz,
    validar_vetor,
)

CALCULADO = "calculado"
INSUFICIENTE = "evidencia_insuficiente"

Phi = Callable[[str], Optional[Sequence[float]]]


class ResultadoCSI:
    """Resultado da análise de CSI."""
    def __init__(self, csi: Optional[float], tau: Optional[float],
                 significativo: Optional[bool], csi_por_instancia: List[float],
                 categoria: str, estado: str = CALCULADO, motivo: str = "",
                 categoria_fundamentada: Optional[str] = None,
                 proveniencia_espaco: Optional[dict] = None, n_nulos: int = 0,
                 p_monte_carlo: Optional[float] = None, nivel_nominal: Optional[float] = None):
        self.csi = csi
        self.tau = tau
        # True se CSI > τ; False se não; None quando a evidência é insuficiente
        self.significativo = significativo
        self.csi_por_instancia = csi_por_instancia
        # "significativo" (CSI > τ), "parcial" (0,75τ ≤ CSI ≤ τ), "insignificante"
        # ou "evidencia_insuficiente". A fronteira 0,75τ não está definida no
        # preprint; ver categoria_fundamentada.
        self.categoria = categoria
        self.estado = estado
        self.motivo = motivo
        # "acima_de_tau", "nao_acima_de_tau" ou "evidencia_insuficiente"
        self.categoria_fundamentada = categoria_fundamentada
        self.proveniencia_espaco = proveniencia_espaco or {}
        self.n_nulos = n_nulos
        # (1 + #{CSI_nulo >= CSI}) / (B + 1): diagnóstico, não critério do preprint
        self.p_monte_carlo = p_monte_carlo
        # 1 - percentil/100: nível nominal do limiar τ (0,25 para p75)
        self.nivel_nominal = nivel_nominal


class CSICalculador:
    """
    Calcula a Coerência Semântica Interna (CSI) de um padrão PANVIEIRA.

    A CSI mede o grau em que todas as instâncias de um padrão orbitam
    em torno do mesmo sentido profundo, distinguindo padrões semióticos
    genuínos (Vieira, ladainhas, fugas) de coincidências formais vazias
    (listas de compras, artefatos estilísticos).

    O limiar τ é determinado empiricamente via distribuição nula:
    τ = p₇₅({CSI₁, ..., CSI_B}) sob H₀: "as instâncias foram geradas
    aleatoriamente a partir do vocabulário e do tamanho do corpus observado".
    Cada lista nula tem n instâncias, e a instância i tem o mesmo número de
    tokens da instância observada i, sorteados com reposição do vocabulário.
    """

    def __init__(self, percentil: float = 75.0, n_bootstrap: int = 1000,
                 sementes: int = 42, motor=None):
        self.percentil = percentil
        self.n_bootstrap = n_bootstrap
        self.sementes = sementes
        self._motor = motor

    @property
    def motor(self):
        if self._motor is None:
            from semiomorfologia.similaridade.semantica import MotorSemantico
            self._motor = MotorSemantico()
        return self._motor

    def calcular(self, instancias: List[str], embeddings: Optional[np.ndarray] = None,
                 vetorizar: Optional[Phi] = None) -> ResultadoCSI:
        """
        Calcula CSI para um conjunto de instâncias.

        Args:
            instancias: Sequência de instâncias eᵢ = Sᵢ ⊗ G ⊗ Cᵢ
            embeddings: Matriz (n, d) já calculada pelo chamador (opcional)
            vetorizar: φ do chamador, usada para as listas nulas quando
                ``embeddings`` é fornecido. Sem ela, τ não pode ser estimado
                no mesmo espaço e o resultado registra evidência insuficiente.

        Raises:
            ValueError: entradas malformadas ou espaços vetoriais incompatíveis.
        """
        instancias = validar_cadeias(instancias, "instancias")
        phi, proveniencia, matriz = self._observacao(instancias, embeddings, vetorizar)
        falha = self._insuficiencia_observada(instancias, matriz)
        if falha:
            return self._insuficiente(falha, proveniencia)

        csi, por_instancia = self._calcular_csi(matriz)
        if phi is None:
            return self._insuficiente("φ indisponível para as listas nulas; τ não estimável "
                                      "no mesmo espaço", proveniencia, csi, por_instancia)
        nulos = self._csi_nulos(instancias, phi, matriz.shape[1])
        if not nulos:
            return self._insuficiente("vocabulário insuficiente para a distribuição nula",
                                      proveniencia, csi, por_instancia)
        return self._classificar(csi, por_instancia, nulos, proveniencia)

    # --- etapas -------------------------------------------------------------

    def _observacao(self, instancias, embeddings, vetorizar):
        if embeddings is None:
            phi = self.motor.vetorizar
            return phi, self.motor.proveniencia(), self._vetorizar_com(phi, instancias, None)
        proveniencia = {"modalidade": "fornecido_pelo_chamador", "identidade": "unknown"}
        return vetorizar, proveniencia, validar_matriz(embeddings, len(instancias))

    @staticmethod
    def _insuficiencia_observada(instancias, matriz) -> Optional[str]:
        if len(instancias) < 2:
            return "menos de duas instâncias"
        if matriz is None or tem_norma_nula(matriz):
            return "instância sem representação vetorial"
        if centroide_degenerado(matriz):
            return "centróide degenerado (norma nula)"
        return None

    def _insuficiente(self, motivo, proveniencia, csi=None, por_inst=()):
        return ResultadoCSI(csi, None, None, [float(c) for c in por_inst], INSUFICIENTE,
                            INSUFICIENTE, motivo, INSUFICIENTE, proveniencia,
                            nivel_nominal=1 - self.percentil / 100)

    def _classificar(self, csi, por_instancia, nulos, proveniencia) -> ResultadoCSI:
        tau = float(np.percentile(nulos, self.percentil))
        significativo = csi > tau
        if significativo:
            categoria = "significativo"
        elif csi >= tau * 0.75:
            categoria = "parcial"
        else:
            categoria = "insignificante"
        p_mc = (1 + sum(1 for c in nulos if c >= csi)) / (len(nulos) + 1)
        return ResultadoCSI(
            csi=float(csi), tau=tau, significativo=significativo,
            csi_por_instancia=[float(c) for c in por_instancia], categoria=categoria,
            estado=CALCULADO, motivo=f"τ = p{self.percentil:g} de {len(nulos)} listas nulas",
            categoria_fundamentada="acima_de_tau" if significativo else "nao_acima_de_tau",
            proveniencia_espaco=proveniencia, n_nulos=len(nulos),
            p_monte_carlo=float(p_mc), nivel_nominal=1 - self.percentil / 100)

    @staticmethod
    def _vetorizar_com(phi: Phi, textos: List[str], dim: Optional[int]) -> Optional[np.ndarray]:
        vetores = [phi(t) for t in textos]
        if any(v is None for v in vetores):
            return None
        if dim is None:
            dim = np.asarray(vetores[0], dtype=float).shape[0]
        return np.array([validar_vetor(v, dim) for v in vetores], dtype=float)

    def _calcular_csi(self, embeddings: np.ndarray) -> Tuple[float, List[float]]:
        """
        CSI = (1/n) Σ sim(φ(eᵢ), ē_φ)
        onde sim é similaridade cosseno e ē_φ é o centróide semântico.
        """
        centroide = np.mean(embeddings, axis=0)
        norm_c = np.linalg.norm(centroide)
        por_instancia = [
            float(np.clip(np.dot(e, centroide) / (np.linalg.norm(e) * norm_c), -1.0, 1.0))
            for e in embeddings
        ]
        return float(np.mean(por_instancia)), por_instancia

    def _csi_nulos(self, instancias: List[str], phi: Phi, dim: int) -> List[float]:
        """CSIs sob H₀: listas do mesmo tamanho (tokens por instância) sorteadas
        com reposição do vocabulário observado, vetorizadas pela mesma φ."""
        rng = np.random.RandomState(self.sementes)
        palavras = sorted({p for inst in instancias for p in inst.split()})
        tamanhos = [len(inst.split()) for inst in instancias]
        if not palavras or min(tamanhos) < 1:
            return []
        nulos = []
        for _ in range(self.n_bootstrap):
            lista = [' '.join(rng.choice(palavras, t)) for t in tamanhos]
            emb = self._vetorizar_com(phi, lista, dim)
            if emb is None or tem_norma_nula(emb) or centroide_degenerado(emb):
                continue
            nulos.append(self._calcular_csi(emb)[0])
        return nulos

    def _estimar_tau(self, instancias: List[str], phi: Phi) -> Tuple[Optional[float], int]:
        """τ = p75 das CSIs nulas (mantido para compatibilidade)."""
        nulos = self._csi_nulos(instancias, phi, None)
        if not nulos:
            return None, 0
        return float(np.percentile(nulos, self.percentil)), len(nulos)

    def _tfidf_embeddings(self, textos: List[str]) -> np.ndarray:
        """TF-IDF ajustado à própria entrada (legado; não é uma função φ fixa)."""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.decomposition import TruncatedSVD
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
