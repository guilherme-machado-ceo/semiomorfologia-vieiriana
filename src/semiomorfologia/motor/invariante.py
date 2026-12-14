"""
Extração determinística do invariante G a partir de instâncias textuais.

Contrato legado sobre :func:`semiomorfologia.motor.operadores.contract_texto`,
que documenta as condições de identificação. Cada instância tem a forma
eᵢ = Sᵢ ⊗ G ⊗ Cᵢ (justaposição de tokens).

Limites conhecidos (documentados de propósito):
- Com uma única instância, ou com instâncias idênticas, G não é
  identificável (Proposição 3): a função devolve "".
- Se mais de um fator comum satisfaz as condições de identificação, a
  função lança :class:`InvarianteAmbiguo` em vez de escolher um deles.
- Elipse (G omitido em ramos, como em "a vegetativa, nos espinhos") não é
  recuperável por comparação de cadeias; isso exige anotação ou extração
  estruturada sobre o texto (ver ``operadores.contract_segmentado``).
"""

from typing import List, Optional

from .operadores import AMBIGUO, InvarianteAmbiguo, contract_texto

__all__ = ["extrair_invariante", "invariante_ou_none", "InvarianteAmbiguo"]


def extrair_invariante(instancias: List[str]) -> str:
    """
    Devolve o invariante G identificado nas instâncias.

    Retorna "" quando G não é identificável ou não há fator comum elegível.
    Lança :class:`InvarianteAmbiguo` quando há mais de um candidato.
    """
    if not instancias:
        return ""
    r = contract_texto(instancias)
    if r.estado == AMBIGUO:
        raise InvarianteAmbiguo(r)
    return r.G or ""


def invariante_ou_none(instancias: List[str]) -> Optional[str]:
    """Versão que devolve None em vez de cadeia vazia."""
    g = extrair_invariante(instancias)
    return g if g else None
