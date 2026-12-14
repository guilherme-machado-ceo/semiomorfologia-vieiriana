"""
Motor MapReduce PANVIEIRA.

Implementa EXPAND e CONTRACT no paradigma MapReduce:
    EXPAND ≈ Map: G x {(Sᵢ,Cᵢ)} -> {Sᵢ⊗G⊗Cᵢ}
    CONTRACT ≈ Reduce: {eᵢ} -> G

A fase EXPAND mantém a ordem dos pares de entrada. Falhas ordinárias são
coletadas integralmente e interrompem o pipeline antes da redução.

A fase CONTRACT usa :func:`semiomorfologia.motor.operadores.contract_texto`,
a mesma redução do Hylomorphism. Quando G não é identificável, o resultado
traz ``G == ""`` e o estado correspondente; nenhuma instância é promovida a G
por proximidade semântica.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from .operadores import IDENTIFICADO, contract_texto, serialize


@dataclass(frozen=True)
class FalhaExpansao:
    """Registro imutável de uma falha ordinária em um par de EXPAND."""

    indice: int
    s: str
    c: str
    tipo_excecao: str
    mensagem: str
    excecao: Exception


class ErroExpansao(RuntimeError):
    """Falha fechada de EXPAND, com diagnósticos e resultados parciais.

    ``falhas`` é ordenada pela posição do par na entrada. ``parciais`` fica
    alinhada à mesma entrada, com ``None`` nas posições que falharam.
    """

    def __init__(
        self,
        falhas: Tuple[FalhaExpansao, ...],
        parciais: Tuple[Optional[str], ...],
    ) -> None:
        self.falhas = falhas
        self.parciais = parciais
        super().__init__(f"EXPAND falhou em {len(falhas)} par(es)")


class MapReduceEngine:
    """Motor MapReduce para o padrão PANVIEIRA."""

    def __init__(self, compor: Optional[Callable] = None, n_workers: int = 4):
        self.compor = compor or self._compor_padrao
        self.n_workers = n_workers

    def _compor_padrao(self, s: str, g: str, c: str) -> str:
        return f"{s} {g} {c}"

    def _expandir_par(self, indice: int, s: str, g: str, c: str) -> Tuple[int, str]:
        instancia = self.compor(s, g, c)
        if not isinstance(instancia, str):
            raise TypeError(
                f"EXPAND retornou {type(instancia).__name__}; esperada uma string"
            )
        return indice, instancia

    @staticmethod
    def _criar_falha(
        indice: int, s: str, c: str, excecao: Exception
    ) -> FalhaExpansao:
        try:
            mensagem = str(excecao)
        except Exception:
            mensagem = "<mensagem indisponível>"
        return FalhaExpansao(
            indice=indice,
            s=s,
            c=c,
            tipo_excecao=type(excecao).__name__,
            mensagem=mensagem,
            excecao=excecao,
        )

    def _expandir_sequencialmente(
        self, g: str, pares: List[Tuple[str, str]]
    ) -> Tuple[List[Optional[str]], List[FalhaExpansao]]:
        parciais: List[Optional[str]] = [None] * len(pares)
        falhas: List[FalhaExpansao] = []
        for indice, (s, c) in enumerate(pares):
            try:
                _, instancia = self._expandir_par(indice, s, g, c)
                parciais[indice] = instancia
            except Exception as excecao:
                falhas.append(self._criar_falha(indice, s, c, excecao))
        return parciais, falhas

    def _expandir_paralelamente(
        self, g: str, pares: List[Tuple[str, str]], workers: int
    ) -> Tuple[List[Optional[str]], List[FalhaExpansao]]:
        parciais: List[Optional[str]] = [None] * len(pares)
        falhas: List[FalhaExpansao] = []
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futuros = {
                executor.submit(self._expandir_par, indice, s, g, c): (indice, s, c)
                for indice, (s, c) in enumerate(pares)
            }
            for futuro in as_completed(futuros):
                indice, s, c = futuros[futuro]
                try:
                    _, instancia = futuro.result()
                    parciais[indice] = instancia
                except Exception as excecao:
                    falhas.append(self._criar_falha(indice, s, c, excecao))
        return parciais, falhas

    @staticmethod
    def _validar_pares(pares: object) -> List[Tuple[str, str]]:
        """Exige uma sequência de pares (Sᵢ, Cᵢ); rejeita cadeias isoladas (SPEC §2.2)."""
        if isinstance(pares, (str, bytes)):
            raise ValueError("pares deve ser uma sequência de pares (Sᵢ, Cᵢ), não uma cadeia")
        lista = list(pares)
        invalidos = [p for p in lista if not (isinstance(p, (tuple, list)) and len(p) == 2)]
        if invalidos:
            raise ValueError(f"par inválido: {invalidos[0]!r}")
        return [tuple(p) for p in lista]

    @staticmethod
    def _lancar_falhas(
        falhas: List[FalhaExpansao], parciais: List[Optional[str]]
    ) -> None:
        falhas_ordenadas = tuple(sorted(falhas, key=lambda falha: falha.indice))
        erro = ErroExpansao(falhas_ordenadas, tuple(parciais))
        raise erro from falhas_ordenadas[0].excecao

    def map_expand(
        self,
        g: str,
        pares: List[Tuple[str, str]],
        n_workers: Optional[int] = None,
    ) -> List[str]:
        """Expande pares preservando a ordem original da entrada.

        Cada par é avaliado, mesmo depois de uma falha ordinária. Se existir
        qualquer falha, lança :class:`ErroExpansao` com as falhas ordenadas e
        os resultados parciais alinhados à entrada. ``KeyboardInterrupt``,
        ``SystemExit`` e outras subclasses de ``BaseException`` não são
        convertidas em registros de falha. No caminho paralelo, tarefas já
        iniciadas podem terminar antes de o executor encerrar.
        """
        if not isinstance(g, str) or not g.strip():
            raise ValueError("G deve ser uma cadeia não vazia (Definição 1)")
        pares = self._validar_pares(pares)
        workers = n_workers or self.n_workers
        if workers <= 1 or len(pares) <= 1:
            parciais, falhas = self._expandir_sequencialmente(g, pares)
        else:
            parciais, falhas = self._expandir_paralelamente(g, pares, workers)

        if falhas:
            self._lancar_falhas(falhas, parciais)

        return [instancia for instancia in parciais if instancia is not None]

    def reduce_contract(
        self, instancias: List[str], reduzir: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """Agrega instâncias ao genérico G, preservando os diferenciadores.

        Sem ``reduzir``, devolve também ``estado``, ``motivo``, ``candidatos``
        e ``diferenciadores`` (pares (Sᵢ, Cᵢ), quando a decomposição de cada
        instância é única). ``metadados`` mantém as instâncias, por
        compatibilidade.
        """
        if not instancias:
            return {"G": "", "n": 0, "metadados": []}

        if reduzir:
            return {"G": reduzir(instancias), "n": len(instancias),
                    "metadados": instancias, "estado": "reducao_externa"}

        r = contract_texto(instancias)
        return {
            "G": r.G or "",
            "n": len(instancias),
            "metadados": instancias,
            "estado": r.estado,
            "motivo": r.motivo,
            "candidatos": list(r.candidatos),
            "diferenciadores": [list(p) for p in r.diferenciadores],
        }

    def mapreduce(
        self,
        g: str,
        pares: List[Tuple[str, str]],
        n_workers: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Executa EXPAND, SERIALIZE e CONTRACT para uma coleção não vazia."""
        if not pares:
            raise ValueError("MapReduce requer ao menos um par para reduzir")

        expandido = self.map_expand(g, pares, n_workers)
        serie = serialize(expandido)
        resultado = self.reduce_contract(list(serie.instancias))
        resultado["G_original"] = g
        resultado["invariante"] = (
            resultado.get("estado") == IDENTIFICADO and resultado["G"].split() == g.split()
        )
        return resultado
