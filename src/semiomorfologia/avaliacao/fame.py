"""
Avaliação FAME em seis dimensões.

As fontes teóricas do projeto (preprint e ``docs/TEORIA.md``) não definem
operacionalmente as dimensões analogia, significância, novidade, solidez,
utilidade e informatividade. Por isso nenhuma dimensão é derivada de outra
pontuação: cada uma só é avaliada quando informada explicitamente. As não
informadas ficam como ``None`` e são listadas em
``dimensoes_nao_avaliadas``. A média harmônica (``fame``) só existe quando as
seis dimensões foram avaliadas; não há escore agregado parcial.

Os valores são devolvidos sem arredondamento; arredondar é responsabilidade
da apresentação (REV-09). Componente EXPERIMENTAL (SPEC §6).
"""
import math
from typing import Any, Dict, List, Optional

DIMENSOES = ("analogia", "significancia", "novidade", "solidez", "utilidade", "informatividade")


def _validar_unitario(nome: str, valor: Any) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nome} deve ser numérico")
    valor = float(valor)
    if not math.isfinite(valor) or not 0.0 <= valor <= 1.0:
        raise ValueError(f"{nome} deve estar em [0, 1]")
    return valor


def _media_harmonica(valores: List[float]) -> float:
    if any(v == 0.0 for v in valores):
        return 0.0  # limite da média harmônica com um componente nulo
    return len(valores) / sum(1.0 / v for v in valores)


class AvaliadorFAME:
    def __init__(self):
        self.resultados = []

    def avaliar(self, pontuacao: float, dimensoes: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Registra as dimensões informadas; não infere as ausentes.

        ``pontuacao`` é preservada como ``pontuacao_informada`` e não gera
        valores de dimensões.
        """
        p = _validar_unitario("pontuacao", pontuacao)
        dimensoes = dict(dimensoes or {})
        desconhecidas = sorted(set(dimensoes) - set(DIMENSOES))
        if desconhecidas:
            raise ValueError(f"dimensões desconhecidas: {desconhecidas}")
        valores = {d: (_validar_unitario(d, dimensoes[d]) if d in dimensoes else None)
                   for d in DIMENSOES}
        avaliadas = [d for d in DIMENSOES if valores[d] is not None]
        completas = len(avaliadas) == len(DIMENSOES)
        h = _media_harmonica([valores[d] for d in DIMENSOES]) if completas else None
        r = {"pontuacao_informada": p, "fame": h, **valores, "media_harmonica": h,
             "dimensoes_avaliadas": avaliadas,
             "dimensoes_nao_avaliadas": [d for d in DIMENSOES if valores[d] is None],
             "estado": "known" if completas else "not_evaluated"}
        self.resultados.append(r)
        return r

    def avaliar_conjunto(self, pontuacoes: List[float]) -> Dict[str, Any]:
        """Estatísticas por dimensão sobre os valores efetivamente avaliados.

        Calculadas sobre os valores originais; o arredondamento a 4 casas é
        aplicado só ao resumo apresentado.
        """
        rs = [self.avaliar(p) for p in pontuacoes]
        stats = {}
        for d in ("fame",) + DIMENSOES + ("media_harmonica",):
            vals = [r[d] for r in rs if r[d] is not None]
            stats[d] = {"media": round(sum(vals) / len(vals), 4) if vals else None,
                        "min": round(min(vals), 4) if vals else None,
                        "max": round(max(vals), 4) if vals else None,
                        "n_avaliadas": len(vals)}
        return stats

    def avaliar_contrato(self, resultado_au: Dict) -> Dict[str, Any]:
        """Avalia um contrato de anti-unificação.

        O grau de similaridade da anti-unificação é registrado, mas não define
        nenhuma das seis dimensões; todas ficam como não avaliadas.
        """
        g = _validar_unitario("grau_similaridade", resultado_au.get("grau_similaridade", 0))
        r = self.avaliar(g)
        r["grau_similaridade"] = g
        r["motivo"] = ("a anti-unificação não define operacionalmente as dimensões FAME; "
                       "dimensões não avaliadas")
        return r
