"""
Hylomorfismo PANVIEIRA

Implementação das operações EXPAND e CONTRACT como anamorfismo (unfold)
e catamorfismo (fold), respectivamente. PANVIEIRA como hylomorfismo:
  unfold(G) -> SERIALIZE -> fold(série) -> G

O hylomorfismo é a composição de um anamorfismo (geração/expansão)
com um catamorfismo (redução/extração), capturando a circularidade
iterativa do padrão vieiriano: G -> EXPAND -> SERIALIZE -> CONTRACT -> G
(Proposição 8). Os operadores formais estão em
:mod:`semiomorfologia.motor.operadores`.
"""
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .invariante import extrair_invariante
from .mapreduce_engine import MapReduceEngine
from .circularidade import diagnosticar_identificacao
from .operadores import (
    IDENTIFICADO,
    InvarianteAmbiguo,
    InvarianteNaoIdentificado,
    ResultadoAbstract,
    ResultadoInvariante,
    Restricao,
    abstract as abstract_formal,
    contract_texto,
    serialize,
)


class HylomorphismEngine:
    """
    Motor de hylomorfismo para o padrão PANVIEIRA.

    Mapeia as 4 operações para o paradigma funcional:
        - EXPAND como anamorfismo (unfold): G -> [e1, ..., en]
        - SERIALIZE como projeção do conjunto numa sequência
        - CONTRACT como catamorfismo (fold): [e1, ..., en] -> G
        - ABSTRACT sobre expressões arbitrárias, sob 𝒫
        - CIRCLE como hylomorfismo: fold ∘ serialize ∘ unfold
    """

    def __init__(self, compor: Optional[Callable] = None,
                 reduzir: Optional[Callable] = None):
        self.compor = compor or self._compor_padrao
        self._reduzir_externo = reduzir
        self.reduzir = reduzir or self._reduzir_padrao
        self._historico = []

    def _compor_padrao(self, s: str, g: str, c: str) -> str:
        """Operador de composição padrão: justaposição em língua natural."""
        return f"{s} {g} {c}"

    def _reduzir_padrao(self, instancias: List[str]) -> str:
        """Redução padrão (CONTRACT): ver :func:`extrair_invariante`."""
        return extrair_invariante(instancias)

    def unfold(self, g: str, pares: List[Tuple[str, str]]) -> List[str]:
        """
        Anamorfismo (EXPAND): G -> [S1⊗G⊗C1, ..., Sn⊗G⊗Cn]

        Usa a mesma política de falhas do MapReduce: todos os pares são
        avaliados e qualquer falha resulta em ``ErroExpansao``.
        """
        if not isinstance(g, str) or not g.strip():
            raise ValueError("G deve ser uma cadeia não vazia (Definição 1)")
        engine = MapReduceEngine(compor=self.compor, n_workers=1)
        parciais, falhas = engine._expandir_sequencialmente(g, MapReduceEngine._validar_pares(pares))
        if falhas:
            engine._lancar_falhas(falhas, parciais)
        return [instancia for instancia in parciais if instancia is not None]

    def fold(self, instancias: List[str]) -> str:
        """
        Catamorfismo (CONTRACT): [e1, ..., en] -> G

        Devolve "" quando G não é identificável e lança
        :class:`InvarianteAmbiguo` quando há mais de um candidato.
        """
        return self.reduzir(instancias)

    def fold_detalhado(self, instancias: Sequence[str]) -> ResultadoInvariante:
        """CONTRACT com estado, candidatos e diferenciadores preservados."""
        return contract_texto(instancias)

    def abstract(self, instancias: List[str]) -> str:
        """
        ABSTRACT: extrai G de expressões arbitrárias.

        Não há aproximação semântica nem escolha da instância mais central:
        se G não for identificável, lança :class:`InvarianteNaoIdentificado`
        (ou :class:`InvarianteAmbiguo`) com o resultado detalhado.
        """
        r = self.abstract_detalhado(instancias).invariante
        if r.estado == IDENTIFICADO:
            return r.G
        if r.estado == "ambiguo":
            raise InvarianteAmbiguo(r)
        raise InvarianteNaoIdentificado(r)

    def abstract_detalhado(self, instancias: Sequence[str],
                           P: Sequence[Restricao] = ()) -> ResultadoAbstract:
        """ABSTRACT com filtragem por 𝒫 e realização de G por instância."""
        return abstract_formal(instancias, P)

    def hylomorphism(self, g: str, pares: List[Tuple[str, str]]) -> Dict[str, Any]:
        """
        Hylomorfismo completo: fold ∘ serialize ∘ unfold

        Executa a circularidade G -> EXPAND -> SERIALIZE -> CONTRACT -> G.
        CONTRACT recebe apenas a série; G não lhe é fornecido.

        Returns:
            Dict com 'G_original', 'instancias', 'G_recuperado', 'invariante',
            'n_instancias', 'estado', 'motivo', 'candidatos', 'diferenciadores'
            e 'diagnostico' (condições necessárias de recuperação exata).
        """
        pares = MapReduceEngine._validar_pares(pares)
        if not pares:
            raise ValueError("o hylomorfismo requer ao menos um par (Sᵢ, Cᵢ)")
        instancias = self.unfold(g, pares)
        serie = serialize(instancias)

        if self._reduzir_externo is not None:
            g_recuperado = self._reduzir_externo(list(serie.instancias))
            detalhe = None
            estado, motivo, candidatos, diferenciadores = (
                "reducao_externa", "redução fornecida pelo chamador", (), ())
        else:
            detalhe = contract_texto(serie)
            g_recuperado = detalhe.G or ""
            estado, motivo = detalhe.estado, detalhe.motivo
            candidatos, diferenciadores = detalhe.candidatos, detalhe.diferenciadores

        identificado = estado in (IDENTIFICADO, "reducao_externa") and bool(g_recuperado)
        diagnostico = diagnosticar_identificacao(g, pares)
        resultado = {
            'G_original': g,
            'instancias': instancias,
            'G_recuperado': g_recuperado,
            'invariante': identificado and g_recuperado.split() == g.split(),
            'n_instancias': len(instancias),
            'estado': estado,
            'motivo': motivo,
            'candidatos': list(candidatos),
            'diferenciadores': [list(p) for p in diferenciadores],
            'serie_criterio': serie.criterio,
            'diagnostico': diagnostico,
            # A recuperação exata só é garantida sob a condição suficiente A (SPEC §5.3).
            'garantia_exata': diagnostico['condicao_suficiente_A'],
        }

        self._historico.append(resultado)
        return resultado

    def circle(self, g: str, pares: List[Tuple[str, str]], n_iter: int = 1) -> List[Dict]:
        """
        CIRCULARIDADE: executa o hylomorfismo até n vezes.
        Cada ciclo usa o G_recuperado como entrada do próximo.

        Cada resultado recebe 'iteracao' e 'ponto_fixo' (G_recuperado igual
        ao G de entrada do ciclo). A iteração para quando G não é
        identificado, porque não há G para o ciclo seguinte.
        """
        resultados = []
        g_atual = g
        for i in range(n_iter):
            res = self.hylomorphism(g_atual, pares)
            res['iteracao'] = i + 1
            res['ponto_fixo'] = res['invariante']
            resultados.append(res)
            if not res['G_recuperado']:
                break
            g_atual = res['G_recuperado']
        return resultados

    def obter_historico(self) -> List[Dict]:
        """Retorna o histórico de execuções do hylomorfismo."""
        return self._historico
