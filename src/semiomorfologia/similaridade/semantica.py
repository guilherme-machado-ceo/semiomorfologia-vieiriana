"""Backends semânticos explícitos, offline e com identidade vetorial."""
from __future__ import annotations

from collections import OrderedDict
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import singledispatch
import hashlib
import json
import inspect
import math
from numbers import Real
from pathlib import Path
import re
from typing import Any, List, Optional, Tuple

import numpy as np


DIM_HASH = 512
LIMITE_CACHE_PADRAO = 256
TOLERANCIA_COSSENO = 1e-9
MENSAGEM_SEM_TOKENS = "texto sem tokens válidos"


class BackendIndisponivel(RuntimeError):
    """Indica que o backend denso explicitamente solicitado não pode operar."""

    def __init__(self, motivo: str) -> None:
        self.motivo = motivo
        super().__init__(f"Backend denso indisponível: {motivo}")


class _ComparacaoNaoAplicavel(ValueError):
    """A identidade ou a norma impede uma comparação matemática válida."""


class _VetorZero(ValueError):
    """Vetor matematicamente não aplicável por não possuir norma."""


class _ValoresInvalidos(ValueError):
    """Valores não finitos ou resultados fora da faixa esperada."""


def _congelar_escalar(tipo: str, valor: Any) -> Tuple[str, Any]:
    return tipo, valor


@singledispatch
def _congelar(valor: Any) -> Any:
    raise TypeError(f"Parâmetro de espaço não é canônico: {type(valor).__name__}")


@_congelar.register
def _congelar_string(valor: str) -> Tuple[str, str]:
    return _congelar_escalar("str", valor)


@_congelar.register
def _congelar_inteiro(valor: int) -> Tuple[str, int]:
    return _congelar_escalar("int", valor)


@_congelar.register
def _congelar_booleano(valor: bool) -> Tuple[str, bool]:
    return _congelar_escalar("bool", valor)


@_congelar.register
def _congelar_float(valor: float) -> Tuple[str, float]:
    if not math.isfinite(valor):
        raise ValueError("parâmetro float deve ser finito")
    return _congelar_escalar("float", valor)


@_congelar.register
def _congelar_nulo(valor: type(None)) -> Tuple[str, None]:
    return _congelar_escalar("none", valor)


@_congelar.register
def _congelar_mapeamento(valor: Mapping) -> Tuple[str, Tuple[Tuple[str, Any], ...]]:
    if not all(isinstance(chave, str) for chave in valor):
        raise TypeError("chaves de parâmetros devem ser strings")
    return "dict", tuple((chave, _congelar(valor[chave])) for chave in sorted(valor))


@_congelar.register
def _congelar_lista(valor: list) -> Tuple[str, Tuple[Any, ...]]:
    return "list", tuple(_congelar(item) for item in valor)


@_congelar.register
def _congelar_tupla(valor: tuple) -> Tuple[str, Tuple[Any, ...]]:
    return "tuple", tuple(_congelar(item) for item in valor)


def _descongelar(valor: Any) -> Any:
    tipo, conteudo = valor
    if tipo == "dict":
        return {chave: _descongelar(item) for chave, item in conteudo}
    if tipo in {"list", "tuple"}:
        return [_descongelar(item) for item in conteudo]
    return conteudo


def _sha256_arquivo(caminho: Path) -> str:
    digest = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(131072), b""):
            digest.update(bloco)
    return digest.hexdigest()


def fingerprint_artefato_local(diretorio: Path) -> str:
    """Gera SHA-256 determinístico do conteúdo relativo de um artefato local."""
    digest = hashlib.sha256()
    for caminho in sorted(diretorio.rglob("*"), key=lambda item: item.as_posix()):
        if caminho.is_symlink():
            raise ValueError("artefato local não pode conter links simbólicos")
        if not caminho.is_file():
            continue
        relativo = caminho.relative_to(diretorio).as_posix()
        digest.update(relativo.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256_arquivo(caminho).encode("ascii"))
        digest.update(b"\n")
    return f"sha256:{digest.hexdigest()}"


def _validar_dimensao_positiva(dim: Any) -> int:
    if isinstance(dim, bool):
        raise ValueError("dim deve ser um inteiro positivo")
    if not isinstance(dim, int):
        raise ValueError("dim deve ser um inteiro positivo")
    if dim <= 0:
        raise ValueError("dim deve ser um inteiro positivo")
    return dim


@dataclass(frozen=True)
class EspacoVetorial:
    """Identidade material e de representação de vetores comparáveis."""

    type: str
    modalidade: str
    model_id: Optional[str]
    revision: Optional[str]
    artefato_fingerprint: Optional[str]
    dim: int
    normalizacao: str
    tokenizador: str
    hash: Optional[str]
    versao_representacao: str
    parametros: Any = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "dim", _validar_dimensao_positiva(self.dim))
        object.__setattr__(self, "parametros", _congelar(self.parametros))


@dataclass(frozen=True)
class VetorIdentificado:
    """Vetor acompanhado da identidade declarada por seu produtor."""

    valores: Tuple[float, ...]
    espaco: EspacoVetorial

    def __post_init__(self) -> None:
        object.__setattr__(self, "valores", tuple(self.valores))


@dataclass(frozen=True)
class ResultadoSimilaridade:
    """Resultado epistemológico plano de uma tentativa de comparação."""

    valor: Optional[float]
    estado: str
    motivo: Optional[str]
    espaco_esquerdo: Optional[EspacoVetorial]
    espaco_direito: Optional[EspacoVetorial]


def _tokens(texto: str) -> List[str]:
    return re.findall(r"\w+", texto.lower())


def _saco_de_palavras(texto: str, dim: int = DIM_HASH) -> Optional[List[float]]:
    """Feature hashing MD5 estável, não uma função criptográfica de segurança."""
    tokens = _tokens(texto)
    if not tokens:
        return None
    vetor = [0.0] * dim
    for token in tokens:
        indice = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % dim
        vetor[indice] += 1.0
    return list(_normalizar_l2(vetor))


def _componente_real(valor: Any) -> float:
    if isinstance(valor, (bool, np.bool_)) or not isinstance(valor, Real):
        raise _ValoresInvalidos("componente vetorial não é real finito")
    valor_float = float(valor)
    if not math.isfinite(valor_float):
        raise _ValoresInvalidos("componente vetorial não é real finito")
    return valor_float


def _escalonar_valores(valores: Tuple[float, ...]) -> Tuple[float, ...]:
    escala = max((abs(valor) for valor in valores), default=0.0)
    if escala == 0.0:
        raise _VetorZero("vetor de norma zero")
    return tuple(valor / escala for valor in valores)


def _norma_l2(valores: Tuple[float, ...]) -> float:
    norma = math.sqrt(math.fsum(valor * valor for valor in valores))
    if not math.isfinite(norma):
        raise _ValoresInvalidos("norma vetorial não finita")
    return norma


def _normalizar_escalados(valores: Tuple[float, ...]) -> Tuple[float, ...]:
    norma = _norma_l2(valores)
    if norma == 0.0:
        raise _VetorZero("vetor de norma zero")
    return tuple(valor / norma for valor in valores)


def _normalizar_l2(valores: Any) -> Tuple[float, ...]:
    componentes = tuple(_componente_real(valor) for valor in valores)
    return _normalizar_escalados(_escalonar_valores(componentes))


def _validar_cache_limit(cache_limit: Any) -> int:
    if isinstance(cache_limit, bool):
        raise ValueError("cache_limit deve ser um inteiro positivo")
    if not isinstance(cache_limit, int):
        raise ValueError("cache_limit deve ser um inteiro positivo")
    if cache_limit <= 0:
        raise ValueError("cache_limit deve ser um inteiro positivo")
    return cache_limit


def _validar_backend(backend: str) -> str:
    if backend not in {"hash_bow", "embedding_denso"}:
        raise ValueError(f"backend desconhecido: {backend}")
    return backend


def _metadados_referenciam_rede(valor: Any) -> bool:
    if isinstance(valor, str):
        return "://" in valor
    if isinstance(valor, Mapping):
        return any(_metadados_referenciam_rede(item) for item in valor.values())
    if isinstance(valor, list):
        return any(_metadados_referenciam_rede(item) for item in valor)
    return False


def _validar_metadados_locais(caminho: Path) -> None:
    try:
        metadados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erro:
        raise BackendIndisponivel("modelo_local_ausente") from erro
    if _metadados_referenciam_rede(metadados):
        raise BackendIndisponivel("contrato_offline_nao_demonstrado")


class MotorSemantico:
    """Motor semântico com backend imutável durante sua vida útil.

    O padrão ``hash_bow`` usa feature hashing lexical local. O backend
    ``embedding_denso`` é estritamente opt-in e aceita apenas um artefato
    local completo; ele nunca faz fallback para o modo lexical.
    """

    def __init__(
        self,
        modelo: Optional[str] = None,
        *,
        backend: str = "hash_bow",
        revision: Optional[str] = None,
        cache_limit: int = LIMITE_CACHE_PADRAO,
    ) -> None:
        cache_limit = _validar_cache_limit(cache_limit)
        backend = _validar_backend(backend)

        self._backend = backend
        self._modelo_nome = modelo
        self._modelo = None
        self._nivel = 0
        self._cache_limit = cache_limit
        self._vetores_cache: OrderedDict[Tuple[EspacoVetorial, str], Tuple[float, ...]] = (
            OrderedDict()
        )
        self._espaco = self._criar_espaco_hash() if backend == "hash_bow" else self._carregar_denso(
            modelo, revision
        )

    @staticmethod
    def _criar_espaco_hash() -> EspacoVetorial:
        return EspacoVetorial(
            type="semantico",
            modalidade="lexical_hash",
            model_id=None,
            revision=None,
            artefato_fingerprint=None,
            dim=DIM_HASH,
            normalizacao="l2",
            tokenizador="regex_unicode_w",
            hash="md5",
            versao_representacao="hash_bow/v1",
            parametros={"dim": DIM_HASH, "colisoes": "buckets_md5_modulo"},
        )

    @staticmethod
    def _diretorio_local_regular(modelo: Optional[str]) -> Path:
        if not modelo:
            raise BackendIndisponivel("modelo_local_ausente")
        diretorio = Path(modelo)
        if diretorio.is_symlink() or not diretorio.is_dir():
            raise BackendIndisponivel("modelo_local_ausente")
        return diretorio

    @staticmethod
    def _componentes_artefato(diretorio: Path) -> Tuple[Path, Path]:
        componentes = diretorio / "modules.json", diretorio / "config.json"
        if not all(componente.is_file() and not componente.is_symlink() for componente in componentes):
            raise BackendIndisponivel("modelo_local_ausente")
        return componentes

    @staticmethod
    def _validar_diretorio_modelo(modelo: Optional[str]) -> Path:
        diretorio = MotorSemantico._diretorio_local_regular(modelo)
        for componente in MotorSemantico._componentes_artefato(diretorio):
            _validar_metadados_locais(componente)
        return diretorio

    @staticmethod
    def _obter_carregador_denso() -> Any:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as erro:
            raise BackendIndisponivel("pacote_ausente") from erro
        try:
            parametros = inspect.signature(SentenceTransformer).parameters
            parametros_encode = inspect.signature(SentenceTransformer.encode).parameters
        except (TypeError, ValueError, AttributeError) as erro:
            raise BackendIndisponivel("contrato_offline_nao_demonstrado") from erro
        if not {
            "local_files_only",
            "trust_remote_code",
        }.issubset(parametros) or "normalize_embeddings" not in parametros_encode:
            raise BackendIndisponivel("contrato_offline_nao_demonstrado")
        return SentenceTransformer

    @staticmethod
    def _obter_fingerprint_artefato(diretorio: Path) -> str:
        try:
            return fingerprint_artefato_local(diretorio)
        except Exception as erro:
            raise BackendIndisponivel("falha_carregamento") from erro

    @staticmethod
    def _instanciar_modelo_local(carregador: Any, diretorio: Path) -> Any:
        try:
            return carregador(str(diretorio), local_files_only=True, trust_remote_code=False)
        except Exception as erro:
            raise BackendIndisponivel("falha_carregamento") from erro

    @staticmethod
    def _validar_dimensao_densa(modelo: Any) -> int:
        try:
            dimensao = modelo.get_sentence_embedding_dimension()
        except Exception as erro:
            raise BackendIndisponivel("falha_carregamento") from erro
        try:
            return _validar_dimensao_positiva(dimensao)
        except ValueError as erro:
            raise BackendIndisponivel("falha_carregamento") from erro

    @staticmethod
    def _verificar_fingerprint_estavel(inicial: str, final: str) -> str:
        if inicial != final:
            raise BackendIndisponivel("falha_carregamento")
        return final

    @classmethod
    def _carregar_modelo_local(cls, carregador: Any, diretorio: Path) -> Tuple[Any, int, str]:
        fingerprint_inicial = cls._obter_fingerprint_artefato(diretorio)
        modelo = cls._instanciar_modelo_local(carregador, diretorio)
        dimensao = cls._validar_dimensao_densa(modelo)
        fingerprint_final = cls._obter_fingerprint_artefato(diretorio)
        fingerprint = cls._verificar_fingerprint_estavel(fingerprint_inicial, fingerprint_final)
        return modelo, dimensao, fingerprint

    @staticmethod
    def _criar_espaco_denso(
        dimensao: int, revision: Optional[str], fingerprint: str
    ) -> EspacoVetorial:
        return EspacoVetorial(
            type="semantico",
            modalidade="embedding_denso",
            model_id=None,
            revision=revision,
            artefato_fingerprint=fingerprint,
            dim=dimensao,
            normalizacao="l2",
            tokenizador="artefato_local",
            hash="sha256",
            versao_representacao="sentence_transformer/local/v1",
            parametros={"local_files_only": True, "trust_remote_code": False},
        )

    def _carregar_denso(
        self, modelo: Optional[str], revision: Optional[str]
    ) -> EspacoVetorial:
        diretorio = self._validar_diretorio_modelo(modelo)
        carregador = self._obter_carregador_denso()
        modelo_carregado, dimensao, fingerprint = self._carregar_modelo_local(carregador, diretorio)
        self._modelo = modelo_carregado
        self._nivel = 3
        return self._criar_espaco_denso(dimensao, revision, fingerprint)

    @property
    def backend(self) -> str:
        """Backend operacional, exposto somente para leitura."""
        return self._backend

    @property
    def modelo_nome(self) -> Optional[str]:
        """Referência declarada do artefato local, exposta somente para leitura."""
        return self._modelo_nome

    @property
    def modelo(self) -> Any:
        """Modelo legado de leitura; não protege mutações internas do objeto retornado."""
        return self._modelo

    @property
    def nivel(self) -> int:
        """Compatibilidade: 0 para lexical e 3 para embedding denso."""
        return self._nivel

    @property
    def espaco(self) -> EspacoVetorial:
        return self._espaco

    def _cache_obter(self, texto: str) -> Optional[Tuple[float, ...]]:
        chave = (self._espaco, texto)
        vetor = self._vetores_cache.get(chave)
        if vetor is not None:
            self._vetores_cache.move_to_end(chave)
        return vetor

    def _cache_armazenar(self, texto: str, valores: Tuple[float, ...]) -> None:
        chave = (self._espaco, texto)
        self._vetores_cache[chave] = valores
        self._vetores_cache.move_to_end(chave)
        while len(self._vetores_cache) > self._cache_limit:
            self._vetores_cache.popitem(last=False)

    def _vetorizar_sem_cache(self, texto: str) -> Optional[Tuple[float, ...]]:
        if self._backend == "hash_bow":
            vetor = _saco_de_palavras(texto, self._espaco.dim)
            return tuple(vetor) if vetor is not None else None

        codificado = self._modelo.encode([texto], normalize_embeddings=True)[0]
        valores = _normalizar_l2(np.asarray(codificado).tolist())
        if len(valores) != self._espaco.dim:
            raise ValueError("dimensão do embedding não corresponde ao espaço declarado")
        return valores

    def vetorizar_identificado(self, texto: str) -> Optional[VetorIdentificado]:
        if not isinstance(texto, str):
            raise TypeError("texto deve ser uma string")
        if not texto or texto.strip() == "":
            return None

        valores = self._cache_obter(texto)
        if valores is None:
            valores = self._vetorizar_sem_cache(texto)
            if valores is None:
                return None
            self._cache_armazenar(texto, valores)
        return VetorIdentificado(valores=valores, espaco=self._espaco)

    def vetorizar(self, texto: str) -> Optional[List[float]]:
        """Contrato legado com cópia defensiva dos valores em cache."""
        vetor = self.vetorizar_identificado(texto)
        return list(vetor.valores) if vetor is not None else None

    @staticmethod
    def _validar_componentes(vetor: VetorIdentificado) -> Tuple[float, ...]:
        if len(vetor.valores) != vetor.espaco.dim:
            raise _ComparacaoNaoAplicavel("dimensão não corresponde ao espaço declarado")
        return tuple(_componente_real(valor) for valor in vetor.valores)

    @staticmethod
    def _normalizar_para_cosseno(valores: Tuple[float, ...]) -> Tuple[float, ...]:
        try:
            return _normalizar_l2(valores)
        except _ValoresInvalidos:
            raise
        except ValueError as erro:
            raise _ComparacaoNaoAplicavel(str(erro)) from erro

    @staticmethod
    def _validar_faixa_cosseno(produto: float, modalidade: str) -> float:
        if not math.isfinite(produto):
            raise _ValoresInvalidos("cosseno não finito")
        limite_inferior = 0.0 if modalidade == "lexical_hash" else -1.0
        if limite_inferior - TOLERANCIA_COSSENO <= produto <= 1.0 + TOLERANCIA_COSSENO:
            return min(1.0, max(limite_inferior, produto))
        raise _ValoresInvalidos("cosseno fora da faixa esperada")

    @classmethod
    def _comparar_identificados(cls, esquerdo: VetorIdentificado, direito: VetorIdentificado) -> float:
        if esquerdo.espaco != direito.espaco:
            raise _ComparacaoNaoAplicavel("espaços vetoriais incompatíveis")
        valores_esquerdos = cls._validar_componentes(esquerdo)
        valores_direitos = cls._validar_componentes(direito)
        if len(valores_esquerdos) != len(valores_direitos):
            raise _ComparacaoNaoAplicavel("dimensões vetoriais incompatíveis")

        esquerdo_normalizado = cls._normalizar_para_cosseno(valores_esquerdos)
        direito_normalizado = cls._normalizar_para_cosseno(valores_direitos)
        produto = math.fsum(
            a * b for a, b in zip(esquerdo_normalizado, direito_normalizado)
        )
        return cls._validar_faixa_cosseno(produto, esquerdo.espaco.modalidade)

    def comparar_vetores(self, esquerdo: VetorIdentificado, direito: VetorIdentificado) -> float:
        """Compara apenas vetores identificados e matematicamente válidos."""
        if not isinstance(esquerdo, VetorIdentificado) or not isinstance(direito, VetorIdentificado):
            raise ValueError("vetores externos exigem VetorIdentificado")
        return self._comparar_identificados(esquerdo, direito)

    @staticmethod
    def _texto_vazio(texto: str) -> bool:
        return not texto or not texto.strip()

    @staticmethod
    def _resultado_texto_vazio() -> ResultadoSimilaridade:
        return ResultadoSimilaridade(None, "not_applicable", "texto vazio", None, None)

    def _vetorizar_textos(self, esquerdo: str, direito: str) -> Tuple[Optional[VetorIdentificado], Optional[VetorIdentificado]]:
        return self.vetorizar_identificado(esquerdo), self.vetorizar_identificado(direito)

    def _resultado_vetores_textuais(
        self, esquerdo: Optional[VetorIdentificado], direito: Optional[VetorIdentificado]
    ) -> ResultadoSimilaridade:
        if esquerdo is None or direito is None:
            return ResultadoSimilaridade(None, "not_applicable", MENSAGEM_SEM_TOKENS, self._espaco, self._espaco)
        return self._resultado_vetorial_detalhado(esquerdo, direito)

    def _resultado_textual_detalhado(
        self, esquerdo: str, direito: str
    ) -> ResultadoSimilaridade:
        if self._texto_vazio(esquerdo) or self._texto_vazio(direito):
            return self._resultado_texto_vazio()
        try:
            vetores = self._vetorizar_textos(esquerdo, direito)
        except _VetorZero as erro:
            return ResultadoSimilaridade(None, "not_applicable", str(erro), self._espaco, self._espaco)
        except Exception as erro:
            return ResultadoSimilaridade(None, "failed", str(erro), self._espaco, self._espaco)
        return self._resultado_vetores_textuais(*vetores)

    @staticmethod
    def _resultado_erro_vetorial(
        erro: Exception, esquerdo: VetorIdentificado, direito: VetorIdentificado
    ) -> ResultadoSimilaridade:
        estado = "not_applicable" if isinstance(erro, _ComparacaoNaoAplicavel) else "failed"
        return ResultadoSimilaridade(None, estado, str(erro), esquerdo.espaco, direito.espaco)

    def _resultado_vetorial_detalhado(
        self, esquerdo: VetorIdentificado, direito: VetorIdentificado
    ) -> ResultadoSimilaridade:
        try:
            valor = self._comparar_identificados(esquerdo, direito)
        except Exception as erro:
            return self._resultado_erro_vetorial(erro, esquerdo, direito)
        return ResultadoSimilaridade(valor, "known", None, esquerdo.espaco, direito.espaco)

    def similaridade_detalhada(
        self, esquerdo: Any, direito: Any
    ) -> ResultadoSimilaridade:
        """Compara textos ou vetores identificados, retornando estado explícito."""
        if esquerdo is None or direito is None:
            return ResultadoSimilaridade(None, "unknown", "entrada ausente", None, None)
        if isinstance(esquerdo, str) and isinstance(direito, str):
            return self._resultado_textual_detalhado(esquerdo, direito)
        if isinstance(esquerdo, VetorIdentificado) and isinstance(direito, VetorIdentificado):
            return self._resultado_vetorial_detalhado(esquerdo, direito)
        return ResultadoSimilaridade(
            None, "not_applicable", "vetores externos exigem identidade", None, None
        )

    def similaridade(self, t1: str, t2: str) -> float:
        """Contrato legado: retorna escore ou lança ``ValueError`` quando inválido."""
        if not isinstance(t1, str) or not isinstance(t2, str):
            raise ValueError("comparação textual exige strings")
        vetor_esquerdo = self.vetorizar_identificado(t1)
        vetor_direito = self.vetorizar_identificado(t2)
        if vetor_esquerdo is None or vetor_direito is None:
            raise ValueError(MENSAGEM_SEM_TOKENS)
        return self.comparar_vetores(vetor_esquerdo, vetor_direito)

    def proveniencia(self) -> dict:
        """Retorna proveniência serializável em JSON estrito do backend ativo."""
        espaco = self._espaco
        return {
            "type": espaco.type,
            "modalidade": espaco.modalidade,
            "model_id": espaco.model_id,
            "revision": espaco.revision,
            "artefato_fingerprint": espaco.artefato_fingerprint,
            "dim": espaco.dim,
            "normalizacao": espaco.normalizacao,
            "tokenizador": espaco.tokenizador,
            "hash": espaco.hash,
            "versao_representacao": espaco.versao_representacao,
            "parametros": _descongelar(espaco.parametros),
            "fallback_used": False,
        }
