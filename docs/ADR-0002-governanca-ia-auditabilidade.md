# ADR-0002: Governança de IA, auditabilidade e robustez algorítmica por design

- **Status:** PROPOSED
- **Data:** 2026-12-03
- **Decisor:** Guilherme Gonçalves Machado
- **Relacionada:** [ADR-0001 — Garantia por processo, não por revisor externo](ADR-0001-garantia-por-processo.md)

---

## 1. Política de execução (REV-01)

A engenharia do projeto é **remote-first**: desenvolvimento, revisão, validação documental e CI são executados no ambiente remoto do Kiro Web. Esta revisão foi executada remotamente na branch `docs/adr-0002-governanca-ia`.

O produto é **offline-first**: a geração, a verificação e a exportação de manifestos devem funcionar sem acesso à rede, sem serviço remoto obrigatório e sem chamadas a fornecedores externos. A execução remota é um contexto de engenharia, não um requisito para usar ou verificar o produto.

Se workspace, terminal e subprocessos não puderem ser confirmados como remotos e autorizados, interromper a execução. Como política operacional vigente, é proibido executar processamento pesado no notebook do fundador. Processamentos de engenharia que excedam a revisão documental, inclusive testes extensos, benchmarks e builds, devem permanecer na infraestrutura remota autorizada ou no CI existente.

- **Determinismo:** entradas materiais idênticas produzem as mesmas representações canônicas e os mesmos hashes determinísticos.
- **Verificação:** o verificador opera localmente e sem rede; falhas ou limites de recursos são registrados como evidência, sem alterar os contratos legados.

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

### 2.3 Identificadores e integridade do documento

A versão inicial desta proposta está associada ao commit `4172303dcc15b2550cce752c03885619fb79cb28`, na branch `docs/adr-0002-governanca-ia` e no PR #19. Esse SHA identifica um commit Git; ele não é `manifest_id`, `material_sha256` nem `provenance_sha256`.

O contrato `audit-manifest/v1` define quatro identificadores distintos:

| Campo | Semântica |
|---|---|
| `material_sha256` | Hash SHA-256 do conteúdo material determinístico canonizado. |
| `provenance_sha256` | Hash SHA-256 da proveniência determinística canonizada, incluindo código, regras, modelos e dependências algorítmicas relevantes conforme o design. |
| `run_id` | Identificador individual, opaco e volátil de uma execução. |
| `manifest_id` | Hash SHA-256 do envelope de versão e dos dois hashes determinísticos; identifica exatamente a combinação material-proveniência. |

O design especifica os campos incluídos e excluídos, a canonicalização, a ausência de autorreferência e a diferença entre hashes do manifesto e do repositório. Qualquer alteração subsequente permanece rastreável pelo histórico Git e pelos identificadores do sidecar.

---

## 3. Roadmap operacional (REV-03)

A ordem operacional obrigatória é:

1. **Sprint 1A — ADR-0002.** Formalização e revisão documental desta decisão.
2. **Sprint 2A.1 — R-01 e R-02.** Não iniciada por esta ADR.
3. **Sprint 2A.2 — R-13.** Depende da conclusão aplicável da Sprint 2A.1.
4. **Sprint 2A.3 — R-14.** Depende da conclusão aplicável da Sprint 2A.2.
5. **TSK-010 — Claims da interface, prioridade P1.** Requer decisão de produto específica; não altera a interface nesta revisão documental.
6. **Sprint 1B em diante — Contrato de governança.** Implementação progressiva, reversível e sujeita às dependências em `tasks.md`.

As cinco revisões desta entrega estão aplicadas ao ADR e às três peças da spec: REV-01 (execução), REV-02 (identificadores), REV-03 (roadmap), REV-04 (estados) e REV-05 (claims). A ADR permanece `PROPOSED` e não autoriza a Sprint 2A.1.

---

## 4. Estados de evidência (REV-04)

Todo campo que expresse evidência usa exatamente um dos seis estados autorizados:

| Estado | Significado |
|---|---|
| `known` | A evidência ou o valor foi identificado e registrado. |
| `unknown` | Não é possível determinar o valor a partir das evidências disponíveis. |
| `not_applicable` | O controle não se aplica ao escopo registrado. |
| `not_evaluated` | O controle aplicável ainda não foi avaliado. |
| `abstained` | O anotador ou avaliador se absteve, com motivo registrado. |
| `failed` | A avaliação ou o controle falhou, com motivo registrado. |

`not_verified` é reservado exclusivamente para autenticidade de origem. `not_demonstrated` é reservado exclusivamente para o perfil de garantia por processo. Ambos são qualificadores específicos, não estados gerais de evidência. Valores ausentes não serão convertidos silenciosamente em classificações substantivas.

---

## 5. Claims da interface (REV-05)

TSK-010 é prioridade **P1**, mas esta revisão é somente documental: nenhuma interface é modificada agora. Quando autorizada, a reconciliação dos textos deverá preservar o aviso de que a vertical Jurídico **não constitui aconselhamento jurídico** e observar:

- Literalidade não comprova interpretação correta.
- Concordância não comprova acurácia.
- Propostas não equivalem automaticamente a obrigações reconciliadas.
- Curadoria não equivale a revisão especializada.
- Revisão especializada é opcional e não pode ser alegada quando não ocorreu.

| Claim a evitar | Claim condicionado à evidência registrada |
|---|---|
| "Revisor humano pendente" | "Decisão de curadoria", quando houver decisão registrada; a revisão especializada permanece uma camada opcional separada. |
| "Acurácia estimada" | Não exibir estimativa de acurácia sem avaliação semântica independente registrada como `known`. |
| "Validação aprovada" | "Literalidade verificada" somente quando a evidência literal estiver `known` e o resultado explícito da validação for `passed`; isso não afirma validade semântica. |
| Proposta apresentada como obrigação | Identificar a proposta e a decisão de curadoria ou reconciliação correspondente, quando existir. |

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
7. Avaliar o perfil de garantia da ADR-0001: pelo menos dois anotadores de famílias diferentes, registro de cegamento e pareceres usados pela curadoria; controles não demonstráveis recebem o qualificador de perfil `not_demonstrated`.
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

SHA-256 será usado para identificar e verificar bytes locais. Um hash isolado não comprova autoria, autenticidade da origem ou imutabilidade. Quando não houver evidência adicional de origem, o manifesto deverá registrar o qualificador de autenticidade `not_verified`, separado do estado de evidência.

Manifestos e logs locais também podem ser substituídos por quem controla o repositório. Eles fornecem rastreabilidade e detecção de alterações em relação à referência conhecida, não um registro externo imutável.

## Falhas e valores desconhecidos

O contrato usa os seis estados de evidência definidos na seção REV-04. `not_verified` permanece restrito à autenticidade de origem, e `not_demonstrated` permanece restrito ao perfil de garantia. Valores ausentes não serão convertidos silenciosamente em classificações substantivas. Falhas de hash, schema, referência ou arquivo serão explícitas no verificador.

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
