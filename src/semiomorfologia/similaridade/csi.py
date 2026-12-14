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
"""
import numpy as np
from typing import Callable, List, Optional, Sequence, Tuple

CALCULADO = "calculado"
INSUFICIENTE = "evidencia_insuficiente"


class ResultadoCSI:
    """Resultado da análise de CSI."""
    def __init__(self, csi: Optional[float], tau: Optional[float], significativo: bool,
                 csi_por_instancia: List[float], categoria: str,
                 estado: str = CALCULADO, motivo: str = "",
                 categoria_fundamentada: Optional[str] = None,
                 proveniencia_espaco: Optional[dict] = None, n_nulos: int = 0):
        self.csi = csi
        self.tau = tau
        self.significativo = significativo
        self.csi_por_instancia = csi_por_instancia
        # "significativo" (CSI > τ), "parcial" (0,75τ ≤ CSI ≤ τ) ou "insignificante".
        # A fronteira 0,75τ não está definida no preprint; ver categoria_fundamentada.
        self.categoria = categoria
        self.estado = estado
        self.motivo = motivo
        # "acima_de_tau", "nao_acima_de_tau" ou "evidencia_insuficiente"
        self.categoria_fundamentada = categoria_fundamentada
        self.proveniencia_espaco = proveniencia_espaco or {}
        self.n_nulos = n_nulos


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

    def calcular(self, instancias: List[str],
                 embeddings: Optional[np.ndarray] = None,
                 vetorizar: Optional[Callable[[str], Optional[Sequence[float]]]] = None
                 ) -> ResultadoCSI:
        """
        Calcula CSI para um conjunto de instâncias.

        Args:
            instancias: Lista de instâncias eᵢ = Sᵢ ⊗ G ⊗ Cᵢ
            embeddings: Matriz (n, d) já calculada pelo chamador (opcional)
            vetorizar: φ do chamador, usada para as listas nulas quando
                ``embeddings`` é fornecido. Sem ela, τ não pode ser estimado
                no mesmo espaço e o resultado registra evidência insuficiente.

        Returns:
            ResultadoCSI com valor, limiar τ, estado e classificação
        """
        n = len(instancias)
        if embeddings is None:
            phi = self.motor.vetorizar
            proveniencia = self.motor.proveniencia()
            embeddings = self._vetorizar_com(phi, instancias)
        else:
            phi = vetorizar
            proveniencia = {"modalidade": "fornecido_pelo_chamador", "identidade": "unknown"}
            embeddings = np.array(embeddings, dtype=float)

        def insuficiente(motivo, csi=None, por_inst=()):
            return ResultadoCSI(csi, None, False, [float(c) for c in por_inst],
                                "insignificante", INSUFICIENTE, motivo,
                                INSUFICIENTE, proveniencia)

        if n < 2:
            return insuficiente("menos de duas instâncias")
        if embeddings is None or np.any(np.linalg.norm(embeddings, axis=1) == 0):
            return insuficiente("instância sem representação vetorial")

        csi, csi_por_instancia = self._calcular_csi(embeddings)
        if phi is None:
            return insuficiente("φ indisponível para as listas nulas; τ não estimável "
                                "no mesmo espaço", csi, csi_por_instancia)

        tau, n_nulos = self._estimar_tau(instancias, phi)
        if tau is None:
            return insuficiente("vocabulário insuficiente para a distribuição nula",
                                csi, csi_por_instancia)

        significativo = csi > tau
        if significativo:
            categoria = "significativo"
        elif csi >= tau * 0.75:
            categoria = "parcial"
        else:
            categoria = "insignificante"

        return ResultadoCSI(
            csi=float(csi),
            tau=float(tau),
            significativo=significativo,
            csi_por_instancia=[float(c) for c in csi_por_instancia],
            categoria=categoria,
            estado=CALCULADO,
            motivo=f"τ = p{self.percentil:g} de {n_nulos} listas nulas",
            categoria_fundamentada="acima_de_tau" if significativo else "nao_acima_de_tau",
            proveniencia_espaco=proveniencia,
            n_nulos=n_nulos,
        )

    @staticmethod
    def _vetorizar_com(phi, textos: List[str]) -> Optional[np.ndarray]:
        vetores = [phi(t) for t in textos]
        if any(v is None for v in vetores):
            return None
        return np.array(vetores, dtype=float)

    def _calcular_csi(self, embeddings: np.ndarray) -> Tuple[float, List[float]]:
        """
        CSI = (1/n) Σ sim(φ(eᵢ), ē_φ)
        onde sim é similaridade cosseno e ē_φ é o centróide semântico.
        """
        n = embeddings.shape[0]
        centroidoide = np.mean(embeddings, axis=0)
        norm_c = np.linalg.norm(centroidoide)

        csi_por_instancia = []
        for i in range(n):
            emb = embeddings[i]
            norm_e = np.linalg.norm(emb)
            if norm_e > 0 and norm_c > 0:
                cosseno = float(np.clip(np.dot(emb, centroidoide) / (norm_e * norm_c), -1.0, 1.0))
            else:
                cosseno = 0.0
            csi_por_instancia.append(cosseno)

        csi = float(np.mean(csi_por_instancia))
        return csi, csi_por_instancia

    def _estimar_tau(self, instancias: List[str], phi) -> Tuple[Optional[float], int]:
        """
        Estima τ = p₇₅ da distribuição nula.

        Sob H₀: listas do mesmo tamanho (n instâncias, cada uma com o número
        de tokens da instância observada correspondente) sorteadas com
        reposição do vocabulário observado, vetorizadas pela mesma φ.
        """
        rng = np.random.RandomState(self.sementes)
        palavras = sorted({p for inst in instancias for p in inst.split()})
        tamanhos = [len(inst.split()) for inst in instancias]
        if not palavras or min(tamanhos) < 1:
            return None, 0

        csi_nulos = []
        for _ in range(self.n_bootstrap):
            lista = [' '.join(rng.choice(palavras, t)) for t in tamanhos]
            emb = self._vetorizar_com(phi, lista)
            if emb is None or np.any(np.linalg.norm(emb, axis=1) == 0):
                continue
            csi_null, _ = self._calcular_csi(emb)
            csi_nulos.append(csi_null)
        if not csi_nulos:
            return None, 0
        return float(np.percentile(csi_nulos, self.percentil)), len(csi_nulos)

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
