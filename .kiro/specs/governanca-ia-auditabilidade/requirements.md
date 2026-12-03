# Requisitos — Governança transversal de IA

## Escopo

Esta especificação define o contrato transversal de auditoria e proveniência do PANVIEIRA. Ela não altera G, S, C, algoritmos científicos, limiares matemáticos ou os artefatos públicos existentes.

Classificação:

- **MVP:** necessário para a primeira versão do contrato.
- **FUTURO:** previsto pelo contrato, mas fora da primeira implementação.

A engenharia é remote-first: desenvolvimento, revisão e CI podem ocorrer no ambiente remoto autorizado. O produto permanece offline-first: gerar, verificar e exportar manifestos não depende de rede, fornecedor ou infraestrutura remota. Como política operacional vigente, processamento pesado não será executado no notebook do fundador.

## REQ-001 — Proveniência documental [MVP]

WHEN uma fonte for usada por uma execução
THE SYSTEM SHALL registrar identificador estável, referência de origem, tipo de conteúdo, tamanho em bytes e SHA-256 dos bytes efetivamente processados.

WHEN URL, data de coleta, revisão ou edição não forem conhecidas
THE SYSTEM SHALL registrar o valor como `unknown` com uma justificativa, sem inferi-lo.

WHEN uma transformação documental for aplicada
THE SYSTEM SHALL identificar regra, versão do extrator, entrada e artefato resultante.

## REQ-002 — Integridade criptográfica das fontes [MVP]

WHEN o verificador receber uma fonte local
THE SYSTEM SHALL recalcular seu SHA-256 e compará-lo ao manifesto.

IF o hash calculado divergir
THEN THE SYSTEM SHALL retornar falha explícita e identificar o artefato divergente.

THE SYSTEM SHALL distinguir integridade dos bytes de autenticidade da origem.

THE SYSTEM SHALL NOT afirmar que um hash isolado comprova autoria, autenticidade ou cadeia de custódia.

## REQ-003 — Identificação e versionamento dos modelos [MVP]

WHEN uma execução contiver uma ou mais anotações
THE SYSTEM SHALL registrar cada anotador individualmente.

FOR EACH anotador
THE SYSTEM SHALL registrar identificador interno, família, nome do modelo, revisão quando conhecida, fornecedor quando aplicável e origem do artefato.

WHEN a revisão exata não for conhecida
THE SYSTEM SHALL registrar `unknown`, sem derivá-la do nome do arquivo.

WHEN o perfil de garantia por processo do PANVIEIRA for avaliado
THE SYSTEM SHALL exigir pelo menos dois anotadores de famílias diferentes e registrar, para cada rodada, se a anotação foi cega e qual evidência sustenta essa declaração.

IF quantidade, diversidade de famílias ou cegamento não puderem ser demonstrados
THEN THE SYSTEM SHALL registrar o qualificador de perfil `not_demonstrated`, separado dos estados de evidência, sem tratar o manifesto como comprovação da ADR-0001.

## REQ-004 — Versionamento de prompts e manuais [MVP]

WHEN uma anotação depender de manual ou prompt
THE SYSTEM SHALL registrar identificador, versão e SHA-256 do artefato disponível.

IF o prompt completo não puder ser publicado
THEN THE SYSTEM SHALL registrar seu hash e a razão da restrição.

WHEN apenas um critério resumido estiver disponível
THE SYSTEM SHALL identificá-lo como resumo, não como prompt reproduzível.

## REQ-005 — Manifesto de execução e identificadores [MVP]

WHEN um gerador produzir ou verificar um artefato
THE SYSTEM SHALL poder produzir um sidecar compatível com `audit-manifest/v1`.

THE SYSTEM SHALL separar material e proveniência determinísticos de metadados voláteis de execução.

THE SYSTEM SHALL registrar quatro identificadores com semânticas distintas:

- `material_sha256`: SHA-256 do conteúdo material determinístico canonizado;
- `provenance_sha256`: SHA-256 da proveniência determinística canonizada;
- `run_id`: identificador individual e opaco de uma execução, sem função de igualdade de conteúdo;
- `manifest_id`: SHA-256 do envelope canônico composto por `schema_version`, `material_sha256` e `provenance_sha256`.

THE SYSTEM SHALL registrar em `provenance` o commit, estado clean/dirty, identificação verificável do código relevante executado quando sujo (ou limitação explícita), regras, prompts, manuais, modelos/backends/parâmetros determinísticos, Python major.minor e dependências algorítmicas declaradas relevantes. Host/SO, patch exato do Python, dependências auxiliares e metadados voláteis pertencem a `execution`, fora dos hashes determinísticos.

THE SYSTEM SHALL representar campos desconhecidos explicitamente e não poderá derivar `manifest_id` de um SHA de commit.

A definição de canonicalização, campos incluídos, campos excluídos e ausência de autorreferência é normativa no design.

## REQ-006 — Rastreabilidade de resultados [MVP]

WHEN um resultado for registrado
THE SYSTEM SHALL vinculá-lo às fontes, anotações, validadores e saídas que o produziram.

WHEN uma decisão de curadoria afetar resultados
THE SYSTEM SHALL identificar os IDs ou o escopo exato afetado.

THE SYSTEM SHALL preservar os IDs legados das verticais.

## REQ-007 — Validação literal [MVP]

WHEN uma vertical executar validação literal
THE SYSTEM SHALL registrar nome e versão do validador, resultado, contagens de aceitação e descarte e referências às evidências.

THE SYSTEM SHALL NOT interpretar aprovação literal como validade semântica.

IF a vertical não possuir validação literal
THEN THE SYSTEM SHALL registrar `not_applicable` ou `not_evaluated`, com razão.

## REQ-008 — Validação estrutural [MVP]

WHEN uma vertical executar validação estrutural
THE SYSTEM SHALL registrar regra, versão, resultado, alertas e descartes.

THE SYSTEM SHALL manter as definições científicas de G, S e C inalteradas.

WHEN não houver validação estrutural transversal
THE SYSTEM SHALL registrar os validadores específicos da vertical.

## REQ-009 — Avaliação semântica independente [MVP/FUTURO]

THE SYSTEM SHALL manter avaliação semântica separada de literalidade, estrutura e concordância.

WHEN nenhuma referência independente tiver sido aplicada
THE SYSTEM SHALL registrar `semantic_validity.evidence_status: not_evaluated` e a razão.

WHEN uma avaliação futura for executada
THE SYSTEM SHALL registrar conjunto de referência, versão, métricas, escopo, limitações e independência em relação ao desenvolvimento.

THE SYSTEM SHALL NOT inferir acurácia de concordância entre modelos.

A execução do benchmark é FUTURA; o campo e seus estados são MVP.

## REQ-010 — Concordância e divergência entre anotadores [MVP/FUTURO]

WHEN múltiplos anotadores participarem
THE SYSTEM SHALL identificá-los separadamente.

WHEN houver algoritmo de correspondência
THE SYSTEM SHALL registrar versão, limiares, método, scores e estados de concordância ou divergência.

WHEN não houver correspondência calculada
THE SYSTEM SHALL registrar `concordance.evidence_status: not_evaluated` e a razão.

Matching jurídico novo é FUTURO; seu estado uniforme é MVP.

## REQ-011 — Curadoria e fundamentação [MVP]

WHEN uma decisão de curadoria for registrada
THE SYSTEM SHALL incluir identificador, decisor ou papel, data, questão, decisão, fundamento e escopo afetado.

WHEN uma decisão substituir outra
THE SYSTEM SHALL preservar a decisão anterior e registrar `supersedes`.

THE SYSTEM SHALL distinguir curadoria do projeto de revisão especializada.

WHEN a curadoria usar pareceres de modelos de famílias diferentes
THE SYSTEM SHALL registrar cada parecer como evidência identificável ou registrar explicitamente que o artefato do parecer não está disponível.

WHEN revisão especializada ocorrer
THE SYSTEM SHALL registrar especialista ou papel, escopo, conclusão, evidências, limitações e vínculo com o histórico preservado.

THE SYSTEM SHALL NOT afirmar revisão especializada quando ela não ocorreu.

WHEN a interface exibir evidências, THE SYSTEM SHALL derivar seus claims do estado e resultado registrados e não inferir interpretação correta, acurácia, obrigação reconciliada ou revisão especializada. Para claims positivos de literalidade, THE SYSTEM SHALL exigir `evidence_status = known` e resultado explícito `passed`; disponibilidade isolada não comprova aprovação.

## REQ-012 — Abstenção e incerteza [MVP]

WHEN um anotador se abstiver, falhar ou não responder
THE SYSTEM SHALL registrar estado e motivo distintos.

THE SYSTEM SHALL distinguir os seis estados de evidência `known`, `unknown`, `not_applicable`, `not_evaluated`, `abstained` e `failed`.

`not_verified` é reservado à autenticidade de origem e `not_demonstrated` ao perfil de garantia por processo.

THE SYSTEM SHALL NOT substituir silenciosamente valor desconhecido por valor substantivo.

## REQ-013 — Reprodutibilidade offline [MVP]

THE SYSTEM SHALL verificar manifestos e artefatos sem acesso à rede.

THE SYSTEM SHALL usar biblioteca padrão Python e dependências já autorizadas.

WHEN um backend externo ou modelo não puder ser reproduzido
THE SYSTEM SHALL registrar a limitação e verificar ao menos os artefatos locais.

## REQ-014 — Exportação de evidências [MVP/FUTURO]

THE SYSTEM SHALL permitir exportar manifesto e relatório de verificação como arquivos locais.

A FUTURA exportação em pacote deverá reunir manifesto, entradas permitidas, saídas, auditoria e instruções de verificação.

THE SYSTEM SHALL NOT incluir credenciais, segredos ou dados pessoais não autorizados.

## REQ-015 — Compatibilidade entre verticais [MVP]

THE SYSTEM SHALL oferecer adaptadores para Humanidades e Jurídico.

THE SYSTEM SHALL preservar os JSON e CSV públicos atuais durante a adoção inicial.

WHEN uma vertical não suportar determinado controle
THE SYSTEM SHALL registrar estado explícito, sem inventar equivalência.

THE SYSTEM SHALL permitir namespaces de extensão sem alterar o núcleo comum.

## REQ-016 — Controle de custos computacionais [MVP]

THE SYSTEM SHALL operar offline por padrão.

THE SYSTEM SHALL NOT fazer chamadas pagas durante verificação ou testes.

WHEN uma execução usar recurso externo
THE SYSTEM SHALL registrar backend e autorização quando conhecidos.

THE SYSTEM SHALL permitir limites de quantidade de arquivos e bytes processados.

THE SYSTEM SHALL NOT exigir fine-tuning, treinamento de modelo ou GPU dedicada para gerar ou verificar manifestos.

## REQ-017 — Segurança e proteção de informações [MVP]

THE SYSTEM SHALL usar uma lista permitida de campos públicos no manifesto.

THE SYSTEM SHALL NOT registrar tokens, credenciais, cookies, cabeçalhos de autenticação ou variáveis de ambiente completas.

WHEN um documento contiver instruções
THE SYSTEM SHALL tratá-las como dados não confiáveis, não como comandos.

WHEN houver possível dado pessoal ou sensível
THE SYSTEM SHALL registrar classificação de sensibilidade e aplicar a política de publicação definida pelo projeto.

## REQ-018 — Independência de fornecedores [MVP]

THE SYSTEM SHALL usar campos genéricos para modelos e backends.

THE SYSTEM SHALL NOT exigir AWS, GCP, Anthropic, OpenAI ou outro fornecedor.

WHEN um fornecedor não fornecer revisão imutável
THE SYSTEM SHALL registrar essa limitação.

THE SYSTEM SHALL aceitar artefatos offline produzidos por qualquer anotador compatível.

## Requisitos não funcionais

### NFR-001 — Determinismo

WHEN as entradas materiais e de proveniência forem idênticas
THE SYSTEM SHALL produzir as mesmas representações canônicas, `material_sha256`, `provenance_sha256` e `manifest_id`.

Mudanças restritas a metadados de `execution`, inclusive `run_id`, horários, host/SO, patch exato do Python e dependências auxiliares, SHALL NOT alterar esses três hashes determinísticos. Com material idêntico, mudanças na proveniência determinística SHALL alterar `provenance_sha256` e `manifest_id`, preservando `material_sha256`.

### NFR-002 — Compatibilidade

A introdução do manifesto em modo sidecar SHALL NOT alterar os bytes dos artefatos públicos atuais na primeira implementação.

### NFR-003 — Falhas explícitas

O verificador SHALL retornar código diferente de zero para schema inválido, arquivo ausente ou hash divergente.

### NFR-004 — Auditabilidade

Cada falha SHALL informar campo, artefato e razão sem expor conteúdo sensível.

### NFR-005 — Segurança

O verificador SHALL operar sem `eval`, execução dinâmica ou comandos derivados dos documentos analisados.

### NFR-006 — Fronteira científica

A implementação SHALL NOT alterar algoritmos científicos, G, S, C ou limiares matemáticos.

### NFR-007 — Contextos de execução

A engenharia SHALL ser remote-first no ambiente autorizado. O produto SHALL ser offline-first e não depender de execução remota. Processamento pesado SHALL NOT ser executado no notebook do fundador. Se workspace, terminal ou subprocessos remotos autorizados não puderem ser confirmados, a execução de engenharia SHALL ser interrompida.
