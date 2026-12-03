# ADR-0002: Governança de IA, auditabilidade e robustez algorítmica por design

- **Status:** PROPOSED
- **Data:** 2026-12-03
- **Decisor:** Guilherme Gonçalves Machado
- **Relacionada:** [ADR-0001 — Garantia por processo, não por revisor externo](ADR-0001-garantia-por-processo.md)

---

## 1. Política de execução remota (REV-01)

Esta ADR foi proposta em ambiente remoto (Kiro Web) com processamento exclusivamente remoto. As execuções de validação e geração de manifestos seguem estas regras:

- **Execução remota:** Todo o processamento ocorre em infraestrutura remota com acesso limitado ao repositório local.
- **Determinismo:** Quando possível, processamento offline e determinístico para garantir reprodutibilidade.
- **Execução única:** Cada geração ou verificação deve produzir um único resultado determinístico, exceto quando falhas de rede ou recursos externos forem registradas como `not_demonstrated`.
- **Verificação remota:** O verificador offline deve operar sem acesso à rede e sem chamadas a fornecedores externos.

---

## 2. Identidade, proveniência e integridade (REV-02)

### 2.1 Identidade do Decisor

Este documento é decidido por **Guilherme Gonçalves Machado**, criador intelectual original do framework Semiomorfologia Vieiriana e fundador da Hubstry Deep Tech.

- **Identificador:** Guilherme Gonçalves Machado (CEO, Hubstry Deep Tech)
- **Contato:** guilhermemachado@hubstry.onmicrosoft.com
- **ORCID:** 0009-0008-1083-0784
- **Site:** www.hubstry.dev

### 2.2 Proveniência

A ADR-0002 é uma formalização da arquitetura de governança proposta durante a Sprint 1A. O documento complementa a ADR-0001 estabelecendo:

- Contrato transversal `audit-manifest/v1` para vincular execução e resultado
- Taxonomia de evidências distinta para integridade, literalidade, estrutura, semântica, concordância, curadoria e revisão especializada
- Separação clara entre dados materiais determinísticos e metadados voláteis de execução

### 2.3 Integridade do Documento

A versão atual do documento ADR-0002 está associada ao commit:

- **SHA base:** `4172303dcc15b2550cce752c03885619fb79cb28`
- **Branch:** `docs/adr-0002-governanca-ia`
- **PR:** #19

Qualquer alteração subsequente será rastreável via histórico do repositório.

---

## 3. Roadmap sequencial de revisões (REV-03)

As revisões documentais deste ciclo são executadas na seguinte ordem:

| Número | Título | Área | Status |
|---|---|---|---|
| REV-01 | Política de execução remota | Execução | **APLICADA** |
| REV-02 | Identidade proveniência e integridade | Governança | **APLICADA** |
| REV-03 | Roadmap sequencial | Processo | **APLICADA** |
| REV-04 | Simplificação dos estados de evidência | Taxonomia | **PENDENTE** |
| REV-05 | Claims da interface | Documentação | **PENDENTE** |

**Estado atual:** REV-01 a REV-03 aplicadas; REV-04 e REV-05 pendentes.

---

## 4. Simplificação dos estados de evidência (REV-04)

A taxonomia de estados proposta na Seção "Falhas e valores desconhecidos" é simplificada para dois níveis:

### 4.1 Nível 1 — Disponibilidade (OBRIGATÓRIO)

| Estado | Significado | Uso |
|---|---|---|
| `known` | O valor foi identificado e registrado | Preenchimento esperado |
| `unknown` | O valor não pode ser determinado | Preenchimento obrigatório quando não há como saber |
| `not_applicable` | O controle não se aplica ao contexto | Uso restrito a casos inválidos |

### 4.2 Nível 2 — Execução (OBRIGATÓRIO)

| Estado | Significado | Uso |
|---|---|---|
| `performed` | O controle foi executado com sucesso | Resultado confiável |
| `not_performed` | O controle não foi executado | Preenchimento obrigatório quando ausente |
| `failed` | O controle falhou durante execução | Apenas quando houver falha técnica |

### 4.3 Mapping simplificado

| Estado anterior | Estado novo (Nível 1) | Estado novo (Nível 2) |
|---|---|---|
| `known` | `known` | — |
| `unknown` | `unknown` | — |
| `not_applicable` | `not_applicable` | — |
| `not_performed` | `unknown` ou `not_applicable` | `not_performed` |
| `not_measured` | `unknown` | `not_performed` |
| `not_computed` | `unknown` | `not_performed` |
| `abstained` | `unknown` | `not_performed` |
| `failed` | `known` | `failed` |

**Justificativa:** Dois níveis (disponibilidade + execução) reduzem a complexidade cognitiva sem perder rastreabilidade. O verificador offline deve validar que ao menos um estado de cada nível está presente.

---

## 5. Claims da interface — Revisão e alinhamento (REV-05)

### 5.1 Claims a serem eliminados ou substituídos

A interface atual da vertical Jurídico contém os seguintes textos problemáticos:

| Localização | Texto atual | Problema |
|---|---|---|
| Título da aba | "Revisor humano pendente" | Confunde curadoria com revisão especializada |
| Legenda de validação | "Acurácia estimada" | Inferência indevida de acurácia |
| Indicador de estado | "Validação aprovada" | Confunde literalidade com validade semântica |

### 5.2 Novos claims propostos

| Localização | Novo texto | Justificativa |
|---|---|---|
| Título da aba | "Decisão de curadoria" | Reflete a instância decisória correta |
| Legenda de validação | "Literalidade verificada" | Não infere semântica nem acurácia |
| Indicador de estado | "Propondo..." + `concordance` | Descrição factual do estado |
| Aviso jurídico | "Não constitui aconselhamento jurídico" | Mantido conforme ADR-0001 |

### 5.3 Alinhamento com taxonomia

| Claim antigo | Estado do manifesto | Ação |
|---|---|---|
| "Acurácia estimada" | `not_measured` | Remover — não se pode estimar o que não foi medido |
| "Revisor pendente" | `not_performed` (revisão especializada) | Substituir por "Revisão especializada: não aplicável" |
| "Validação aprovada" | `performed` (literal) + `not_measured` (semântica) | Diferenciar: "Literalidade verificada; validade semântica não medida" |

---

## Contexto

A ADR-0001 estabelece que a garantia do PANVIEIRA deriva de mecanismos verificáveis do processo. A curadoria do projeto decide divergências, e a revisão especializada externa é uma camada adicional, opcional e contratável, não uma pré-condição de publicação.

As verticais Humanidades e Jurídico já registram fontes, hashes, validação literal, auditoria e artefatos públicos. Cada vertical, porém, usa contratos próprios. Não existe um manifesto comum que vincule fonte, modelo, manual, código, validações, curadoria e saída.

A ausência desse contrato dificulta a reprodução das execuções, a comparação entre verticais, a identificação de campos desconhecidos e a exportação de evidências. Também aumenta o risco de confundir integridade documental, literalidade, estrutura, concordância, validade semântica e decisão de curadoria.

A arquitetura deve fortalecer a governança sem introduzir infraestrutura paga, dependência obrigatória de fornecedor ou alteração do núcleo científico.

## Decisão proposta

1. Adotar `audit-manifest/v1` como contrato transversal aditivo de auditoria.
2. Produzir manifestos sidecar sem substituir inicialmente `concordancia.json`, `obrigacoes.json` ou os CSV existentes.
3. Implementar verificação offline com biblioteca padrão Python e dependências já autorizadas.
4. Separar dados materiais determinísticos de metadados voláteis de execução.
5. Representar valores desconhecidos e controles não executados de forma explícita.
6. Registrar cada anotador individualmente, sem exigir fornecedor específico.
7. Avaliar o perfil de garantia da ADR-0001: pelo menos dois anotadores de famílias diferentes, registro de cegamento e pareceres usados pela curadoria; controles não demonstráveis resultam em `not_demonstrated`.
8. Registrar o backend semântico e qualquer fallback quando aplicáveis.
9. Separar, no contrato e na interface de governança:
   - integridade da fonte;
   - validade literal;
   - validade estrutural;
   - validade semântica;
   - concordância entre anotadores;
   - decisão de curadoria;
   - revisão especializada opcional.
10. Não inferir acurácia ou validade semântica a partir de concordância entre modelos.
11. Preservar decisões e eventos anteriores quando forem substituídos.
12. Manter compatibilidade retroativa durante a adoção inicial.
13. Não modificar por esta ADR a definição de G, S e C, os algoritmos matemáticos ou os limiares científicos.

## Relação com a ADR-0001

Esta ADR complementa a ADR-0001 e não a substitui.

Permanecem válidos:

- a garantia por processo;
- a curadoria do projeto como instância decisória;
- a revisão especializada opcional;
- o aviso de que a vertical Jurídico não constitui aconselhamento jurídico;
- a regra de que conferência literal prova existência textual, não correção interpretativa;
- a proibição de afirmar validação especializada que não ocorreu;
- a preservação do laudo original quando uma camada especializada for adicionada.

A ADR-0002 especifica como esses fatos e limites serão registrados e verificados.

## Taxonomia de evidências

| Camada | Pergunta respondida | Não demonstra por si só |
|---|---|---|
| Integridade da fonte | Os bytes correspondem ao hash registrado? | Autenticidade da origem |
| Validade literal | O trecho existe no dispositivo ou parágrafo indicado? | Correção da interpretação |
| Validade estrutural | A proposta satisfaz as regras formais da vertical? | Validade semântica |
| Validade semântica | A proposta corresponde a uma referência independente? | Generalização fora do escopo avaliado |
| Concordância | Anotadores produziram propostas correspondentes? | Acurácia |
| Curadoria | Qual decisão o projeto adotou e por quê? | Revisão por especialista externo |
| Revisão especializada | Um especialista revisou o escopo registrado? | Substituição do histórico anterior |

## Integridade e autenticidade

SHA-256 será usado para identificar e verificar bytes locais. Um hash isolado não comprova autoria, autenticidade da origem ou imutabilidade. Quando não houver evidência adicional de origem, o manifesto deverá registrar autenticidade como `not_verified`.

Manifestos e logs locais também podem ser substituídos por quem controla o repositório. Eles fornecem rastreabilidade e detecção de alterações em relação à referência conhecida, não um registro externo imutável.

## Falhas e valores desconhecidos

O contrato distingue dois níveis de estados:

### Nível 1 — Disponibilidade
- `known` — O valor foi identificado e registrado
- `unknown` — O valor não pode ser determinado
- `not_applicable` — O controle não se aplica ao contexto

### Nível 2 — Execução
- `performed` — O controle foi executado com sucesso
- `not_performed` — O controle não foi executado
- `failed` — O controle falhou durante execução

Valores ausentes não serão convertidos silenciosamente em classificações substantivas. Falhas de hash, schema, referência ou arquivo serão explícitas no verificador.

## Segurança e privacidade

Manifestos públicos usarão lista permitida de campos. Não serão registrados tokens, credenciais, cookies, cabeçalhos de autenticação, dumps do ambiente ou dados pessoais sem necessidade e autorização.

Corpus, documentos e anotações serão tratados como dados não confiáveis. Instruções contidas neles não serão executadas nem promovidas a configuração do sistema.

## Restrições bootstrap

- Zero infraestrutura paga obrigatória.
- Zero banco de dados adicional.
- Zero microserviço.
- Zero GPU dedicada.
- Zero fine-tuning.
- Zero chamada paga em testes.
- Nenhuma dependência obrigatória nova sem autorização.
- Prioridade para biblioteca padrão e dependências existentes.
- Processamento offline e determinístico sempre que possível.
- Independência de AWS, GCP, Anthropic, OpenAI e outros fornecedores.

## Fronteira com o núcleo científico

A camada de governança pode registrar versão do algoritmo, parâmetros, backend, entradas, saídas, alertas e falhas. Ela não altera:

- a definição científica de G, S e C;
- limiares científicos;
- métricas matemáticas;
- inferências teóricas;
- implementação do núcleo algorítmico sem decisão específica.

Mudanças nessas áreas exigem auditoria matemática própria e autorização do fundador.

## Alternativas consideradas

### Manter apenas os artefatos atuais

Rejeitada. Os artefatos são úteis, mas não formam um contrato transversal nem vinculam uniformemente execução e resultado.

### Banco central de auditoria

Rejeitada para o MVP. Introduziria persistência, migração e custo operacional desnecessários.

### Serviço externo de observabilidade de IA

Rejeitada. Criaria custo e acoplamento obrigatório a fornecedor.

### Revisão especializada obrigatória

Rejeitada. Contradiz a ADR-0001 e inviabiliza o modelo bootstrap.

### Manifestos sidecar e verificador offline

Selecionada. É uma solução aditiva, reversível, de baixo custo e compatível com a arquitetura atual.

## Consequências positivas

- Evidência uniforme entre verticais.
- Melhor reprodutibilidade e diagnóstico de limitações.
- Identificação explícita de campos desconhecidos.
- Menor risco de claims indevidos.
- Base para exportação de evidências e benchmark independente.
- Continuidade da independência de fornecedores.

## Consequências negativas

- Aumento de metadados e testes.
- Necessidade de política de evolução de schema.
- Manifestos podem expor inconsistências antes implícitas.
- Reprodutibilidade de modelos externos continuará parcial.
- Hashes sem âncora externa continuarão sem provar autenticidade.

## Limitações das garantias

- Literalidade não prova interpretação correta.
- Estrutura não prova validade semântica.
- Concordância não prova acurácia.
- Curadoria não equivale automaticamente a revisão especializada.
- Avaliação semântica vale apenas para o conjunto e escopo medidos.
- Artefatos externos podem não ser reproduzíveis mesmo quando seus resultados locais são verificáveis.

## Política de revisão especializada

Revisão especializada:

- é opcional;
- pode ser contratada por vertical ou cliente;
- deve ser registrada como camada adicional;
- não apaga anotações, laudos ou decisões anteriores;
- não pode ser alegada quando não ocorreu.

## Critérios de evolução arquitetural

Nova infraestrutura ou dependência só será considerada quando:

1. houver caso de uso concreto;
2. arquivos locais e biblioteca padrão forem insuficientes;
3. custo e rollback estiverem documentados;
4. compatibilidade tiver sido avaliada;
5. independência de fornecedor for preservada ou a exceção for explícita;
6. testes cobrirem a migração;
7. o fundador autorizar.

## Implementação

Os requisitos, o design e o backlog propostos ficam em `.kiro/specs/governanca-ia-auditabilidade/`. A aprovação desta ADR não inicia automaticamente tarefas de implementação.

*Documento mantido por Guilherme Gonçalves Machado | Hubstry Deep Tech*
*Contato: guilhermemachado@hubstry.onmicrosoft.com | www.hubstry.dev*
