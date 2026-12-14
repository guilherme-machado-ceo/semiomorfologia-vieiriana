# PANV-ENGINEERING-GOVERNANCE — Governança de alterações do núcleo PANVIEIRA

| Campo | Valor |
|---|---|
| Vigência | A partir da baseline PANV-CORE-SPEC v1.0 (PR #26) |
| Decisor | Guilherme Gonçalves Machado (fundador) |
| Aplica-se a | `src/semiomorfologia/motor/`, `src/semiomorfologia/similaridade/`, `src/semiomorfologia/avaliacao/`, especificações, testes e artefatos de garantia |

## 1. Princípios

O núcleo segue estes princípios:
- **Specification-Driven Development:** a especificação normativa precede o código.
- **Design by Contract:** pré-condições, pós-condições e estados explícitos.
- **Correctness by Construction:** separação entre domínio inválido (exceção) e condição dos dados (estado).
- **Property-Based Testing.**
- **Formal Methods:** proporcionais, em modelo abstrato.
- **Requirements Traceability.**
- **Configuration Management:** branch, PR, SHA e artifacts do CI.
- **Assurance Case:** a matriz de rastreabilidade e o relatório da release.

A autoridade sobre a correção vem da especificação normativa e das evidências verificáveis, **não de pareceres sucessivos de modelos de IA**.

## 2. Baseline normativa

1. A especificação aprovada (`docs/specifications/PANV-CORE-SPEC-v1.0.md`) é a referência dos testes da release.
2. Ela **não pode ser reinterpretada silenciosamente** por agentes de IA. Mudança de comportamento observável exige, na mesma PR:
   - atualização da especificação (com nova versão);
   - atualização da matriz de rastreabilidade;
   - testes;
   - justificativa registrada.
3. Refatorações sem mudança de comportamento devem demonstrar equivalência: testes inalterados e medição do corpus idêntica.
4. A teoria científica (preprint, `docs/TEORIA.md`) não é alterada por decisões de engenharia. Divergências entre teoria e implementação são delimitadas na especificação e encaminhadas ao backlog científico.

## 3. Classificação de achados

| Classe | Definição | Efeito na release |
|---|---|---|
| **BLOCKER** | Violação de contrato obrigatório, corrupção de dados, regressão crítica ou resultado incorreto no domínio declarado | Impede o encerramento |
| **DEFECT** | Defeito reproduzível que não satisfaz os critérios de bloqueio | Corrigir ou registrar com prazo; não impede o encerramento |
| **SCIENTIFIC QUESTION** | Questão teórica ou empírica não resolvida | Backlog científico |
| **ENHANCEMENT** | Melhoria ou ampliação de capacidade | Backlog |
| **OUT OF SCOPE** | Requisito externo à release | Registrar e não tratar |

Todo achado deve trazer:
- reprodução mínima (entrada, saída obtida, saída esperada pela especificação);
- requisito afetado;
- classe proposta.

Achado sem reprodução não é BLOCKER.

## 4. Regra de encerramento

A release é encerrada quando:
- todos os requisitos obrigatórios da especificação estão satisfeitos, com evidência na matriz e CI aprovado;
- não há BLOCKER conhecido no escopo.

Hipóteses científicas novas, otimizações e funcionalidades adicionais vão para o backlog.

## 5. Reabertura

- Uma baseline **não é reaberta** porque outro modelo de IA propõe uma implementação alternativa ou uma leitura diferente da teoria.
- **Pode** ser reaberta por um contraexemplo reproduzível que viole uma garantia aprovada, ou por decisão científica do fundador que altere a especificação.

## 6. Execução e evidências

- **Remote execution first:** suítes completas, Hypothesis, testes exaustivos, Z3, Lean 4 e medição do corpus rodam no GitHub Actions (runners Linux hospedados). O notebook do fundador serve apenas para edição, Git, GitHub CLI e verificações leves.
- **Rastreabilidade das execuções:** cada release registra IDs das execuções, commit SHA e artifacts (`junit-*`, `baseline-medicao`, `formal-z3-lean`).
- **CI:** usa cache de dependências, controle de concorrência e limites de tempo. Workflows de deploy existentes são preservados.
- **Proibido:** suprimir testes, reduzir critérios ou silenciar gates para obter aprovação.

## 7. Componentes experimentais

TAP-PAN, CSI e FAME permanecem **EXPERIMENTAIS**:
- seus resultados não podem ser publicados como evidência de aderência, significância ou qualidade;
- não podem alimentar a interface pública sem decisão específica;
- os contratos de §6 da especificação continuam obrigatórios (validação, estados, insuficiência explícita).
