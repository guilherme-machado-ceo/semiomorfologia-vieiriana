# Tasks — Arquitetura de governança de IA

## Estado desta spec

A Sprint 1A formaliza a ADR-0002, os requisitos, o design e o backlog. As tarefas de implementação abaixo não são iniciadas automaticamente. Em especial, esta spec não autoriza a Sprint 2A.1 nem alterações no núcleo científico.

A engenharia é remote-first no ambiente autorizado; o produto é offline-first. Processamento pesado não será executado no notebook do fundador. Interromper a engenharia se workspace, terminal ou subprocessos remotos autorizados não puderem ser confirmados.

## TSK-001 — Aprovar contrato e vocabulário

- **Requisitos:** REQ-001 a REQ-018.
- **Arquivos potenciais:** `docs/ADR-0002-governanca-ia-auditabilidade.md`, documentação de governança.
- **Dependências:** decisão do fundador e revisão técnica independente do documento; não exige revisão especializada de domínio.
- **Critérios de aceitação:** taxonomia distingue integridade, literalidade, estrutura, semântica, concordância, curadoria e revisão especializada; não contradiz ADR-0001; não altera G, S ou C.
- **Testes:** revisão documental e busca por claims incompatíveis.
- **Riscos:** vocabulário ambíguo ou sobreposição com ADR-0001.
- **Esforço:** 0,5–1 dia.
- **Rollback:** retirar ou retornar a ADR ao estado `PROPOSED`.

## TSK-002 — Implementar modelo interno `audit-manifest/v1`

- **Requisitos:** REQ-001–006, REQ-009–012, REQ-015 e REQ-018.
- **Arquivos potenciais:** novo módulo de governança e testes próprios.
- **Dependências:** TSK-001 aprovada.
- **Critérios de aceitação:** biblioteca padrão; validação de campos obrigatórios; exatamente os seis estados de evidência autorizados; múltiplos anotadores; perfil PANVIEIRA verifica quantidade, famílias e cegamento; os quatro identificadores têm semântica e campos incluídos/excluídos documentados; commit, estado do worktree, identificação do código sujo relevante, regras, prompts, manuais, modelos/backends/parâmetros, Python major.minor e dependências algorítmicas relevantes ficam em `provenance`; metadados voláteis, patch do Python e dependências auxiliares ficam em `execution`; nenhuma dependência de fornecedor.
- **Testes:** manifesto mínimo válido, campo ausente, múltiplos anotadores, versão incompatível, perfil com um anotador, famílias iguais, cegamento desconhecido, estabilidade de `material_sha256`, `provenance_sha256` e `manifest_id`, e campos de runtime.
- **Riscos:** schema excessivamente amplo ou acoplado às verticais atuais.
- **Esforço:** 1–1,5 dia.
- **Rollback:** remover módulo isolado sem tocar nos geradores.

## TSK-003 — Canonicalização e integridade

- **Requisitos:** REQ-002, REQ-005, REQ-013 e NFR-001.
- **Arquivos potenciais:** módulo de integridade e testes.
- **Dependências:** TSK-002.
- **Critérios de aceitação:** `material_sha256`, `provenance_sha256` e `manifest_id` estáveis; `run_id` individual fora dos hashes; alteração de byte detectada; material e proveniência separados de execução; distinção documentada entre integridade e autenticidade.
- **Testes:** reordenação de chaves, alteração de fonte, mudança apenas de timestamp, `run_id`, host, patch do Python ou dependência auxiliar sem alterar hashes; alteração de commit, código sujo relevante, regra, modelo/backend, parâmetro, Python major.minor ou dependência algorítmica com material idêntico altera proveniência e manifest ID; rejeição de NaN/Infinity e ausência de autorreferência.
- **Riscos:** canonicalização incompatível entre versões.
- **Esforço:** 1 dia.
- **Rollback:** preservar hashes existentes e retirar apenas hash canônico do sidecar.

## TSK-004 — Verificador offline

- **Requisitos:** REQ-002, REQ-006, REQ-013 e REQ-017.
- **Arquivos potenciais:** módulo verificador, CLI e testes.
- **Dependências:** TSK-002 e TSK-003.
- **Critérios de aceitação:** zero rede para o produto; códigos de saída documentados; detecção de arquivo ausente e hash divergente; bloqueio de path traversal; mensagens sem segredos; execução em CI remoto não cria dependência remota para o verificador local.
- **Testes:** pacote íntegro, fonte adulterada, saída adulterada, caminho `../` e schema desconhecido.
- **Riscos:** falsos positivos em caminhos relativos.
- **Esforço:** 1–1,5 dia.
- **Rollback:** remover CLI e manter sidecars apenas como documentação.

## TSK-005 — Adaptador Humanidades

- **Requisitos:** REQ-001–010, REQ-012 e REQ-015.
- **Arquivos potenciais:** adaptador Humanidades e testes.
- **Dependências:** TSK-002–004.
- **Critérios de aceitação:** registra corpus, manual, anotadores, hashes, auditoria e matching; demonstra ou nega explicitamente quantidade, diversidade de famílias e cegamento; preserva IDs legados; `semantic_validity.evidence_status = not_evaluated` quando não houver referência independente; não altera `concordancia.json`.
- **Testes:** manifesto do artefato atual, F1 classificado como concordância, hashes, estabilidade dos IDs, controles do perfil PANVIEIRA e igualdade byte a byte do JSON legado.
- **Riscos:** acoplamento aos nomes atuais dos modelos.
- **Esforço:** 1 dia.
- **Rollback:** remover adaptador sem impacto na vertical.

## TSK-006 — Adaptador Jurídico e curadoria

- **Requisitos:** REQ-001–012 e REQ-015.
- **Arquivos potenciais:** adaptador Jurídico e testes.
- **Dependências:** TSK-002–004.
- **Critérios de aceitação:** registra anotadores separadamente; demonstra ou nega explicitamente quantidade, diversidade de famílias e cegamento; `concordance.evidence_status = not_evaluated` quando matching não for calculado; registra decisões, pareceres consultados e escopo; preserva IDs legados; detecta classe desconhecida e decisão sem alvo; não altera `obrigacoes.json`.
- **Testes:** curadoria válida, parecer ausente registrado como limitação, dispositivo inexistente, classe não definida, estabilidade dos IDs, curadoria ausente e fallback legado registrado como limitação.
- **Riscos:** expor inconsistências que exigem decisão de migração.
- **Esforço:** 1–1,5 dia.
- **Rollback:** manter curadoria atual e remover somente o adaptador.

## TSK-007 — Política de eventos, falhas e dados públicos

- **Requisitos:** REQ-011, REQ-012 e REQ-016–018.
- **Arquivos potenciais:** módulo de eventos, política de publicação e testes.
- **Dependências:** TSK-002.
- **Critérios de aceitação:** falhas, abstenções e controles não avaliados distintos pelos seis estados autorizados; allowlist pública; ausência de credenciais; logs não descritos como imutáveis; backend e fallback registrados; revisão especializada opcional representável; sensibilidade e política de publicação registráveis; limites de arquivos e bytes; recursos externos exigem registro de autorização; fine-tuning, treinamento e GPU não são requisitos.
- **Testes:** token simulado, classificação de campo pessoal e resultado da política, limite de bytes, recurso externo sem autorização, fine-tuning ausente do caminho obrigatório, falha não convertida em sucesso, revisão especializada registrada e decisão substituída preservada.
- **Riscos:** detector de segredo com falsos positivos e escopo excessivo da política.
- **Esforço:** 1–1,5 dia.
- **Rollback:** remover módulo e política de eventos, retornando aos artefatos atuais; manter apenas a allowlist documental se aprovada separadamente.

## TSK-008 — Exportação mínima de evidências

- **Requisitos:** REQ-014 e REQ-017.
- **Arquivos potenciais:** script de exportação e testes.
- **Dependências:** TSK-004–007.
- **Critérios de aceitação:** exporta manifesto e relatório local; não contém credenciais; usa nomes seguros; material determinístico.
- **Testes:** exportação íntegra, arquivo ausente, colisão de nomes e path traversal.
- **Riscos:** duplicação de grandes corpora.
- **Esforço:** 0,5–1 dia.
- **Rollback:** limitar exportação ao manifesto e relatório.

## TSK-009 — Integração em modo shadow

- **Requisitos:** todos os requisitos MVP.
- **Arquivos potenciais:** geradores, workflow de testes e testes de integração.
- **Dependências:** TSK-005–008.
- **Critérios de aceitação:** sidecars opcionais; artefatos legados inalterados; testes sem rede; nenhuma dependência nova; CI verifica manifestos.
- **Testes:** geração repetida, comparação byte a byte, Python 3.10/3.12 e manifesto adulterado.
- **Riscos:** aumento do tempo de CI ou alteração acidental dos artefatos públicos.
- **Esforço:** 1–2 dias.
- **Rollback:** desativar integração shadow sem remover os módulos.

## TSK-010 — Reconciliar claims da interface [P1]

- **Prioridade:** P1.
- **Requisitos:** REQ-007–012 e REQ-017.
- **Arquivos potenciais:** interface, testes de texto e documentação.
- **Dependências:** decisão específica do fundador; esta revisão não autoriza alterar a interface.
- **Critérios de aceitação:** mantém o aviso de que não constitui aconselhamento jurídico; explicita que literalidade não prova interpretação, concordância não prova acurácia, propostas não equivalem automaticamente a obrigações reconciliadas, curadoria não equivale a revisão especializada e revisão especializada é opcional; não alega acurácia.
- **Testes:** assertions de interface, incluindo evidência literal `known` com resultado `passed`, negativo ou ausente (somente o primeiro permite claim positivo), busca por claims incompatíveis e sintaxe JavaScript.
- **Riscos:** mudança involuntária do posicionamento do produto.
- **Esforço:** 0,5–1 dia.
- **Rollback:** reverter somente os textos.

## Ordem operacional obrigatória

1. Sprint 1A — ADR-0002.
2. Sprint 2A.1 — R-01 e R-02.
3. Sprint 2A.2 — R-13.
4. Sprint 2A.3 — R-14.
5. TSK-010 — Claims da interface, prioridade P1.
6. Sprint 1B em diante — Contrato de governança.

A Sprint 1A não inicia a Sprint 2A.1. TSK-009 depende de TSK-005 a TSK-008 porque declara cobertura de todos os requisitos MVP. Cada PR futuro deve permanecer pequeno, reversível e vinculado aos requisitos correspondentes.

## Matriz de rastreabilidade

| Requisito | Tarefas | Evidência de teste prevista |
|---|---|---|
| REQ-001 | TSK-002, TSK-005, TSK-006 | fonte conhecida e fonte `unknown` com razão |
| REQ-002 | TSK-003, TSK-004 | corpus e saída adulterados |
| REQ-003 | TSK-002, TSK-005, TSK-006 | múltiplos anotadores, famílias e cegamento |
| REQ-004 | TSK-002, TSK-005, TSK-006 | hash de manual/prompt e prompt indisponível |
| REQ-005 | TSK-002, TSK-003, TSK-009 | manifesto mínimo, runtime e separação de timestamp |
| REQ-006 | TSK-002, TSK-005, TSK-006 | referências válidas e estabilidade dos IDs legados |
| REQ-007 | TSK-005, TSK-006 | auditoria literal das duas verticais |
| REQ-008 | TSK-005, TSK-006 | validador estrutural ou estado não aplicável |
| REQ-009 | TSK-005, TSK-006 | `not_evaluated` com razão e ausência de inferência de acurácia |
| REQ-010 | TSK-005, TSK-006 | matching de Humanidades e `not_evaluated` com razão no Jurídico |
| REQ-011 | TSK-006, TSK-007 | decisão, parecer, revisão opcional e `supersedes` |
| REQ-012 | TSK-002, TSK-007 | distinção entre unknown, abstenção e falha |
| REQ-013 | TSK-004, TSK-009 | execução com rede bloqueada |
| REQ-014 | TSK-008 | exportação íntegra e sem segredos |
| REQ-015 | TSK-005, TSK-006, TSK-009 | adaptadores e igualdade byte a byte dos legados |
| REQ-016 | TSK-007, TSK-009 | limite de bytes, autorização externa e zero chamada paga |
| REQ-017 | TSK-004, TSK-007, TSK-008 | path traversal, segredo e política de sensibilidade |
| REQ-018 | TSK-002, TSK-007 | manifesto sem fornecedor obrigatório e sem fine-tuning |
| NFR-001 | TSK-003 | hashes determinísticos de material, proveniência e manifesto |
| NFR-002 | TSK-005, TSK-006, TSK-009 | snapshots legados inalterados |
| NFR-003 | TSK-004 | códigos de saída para falhas |
| NFR-004 | TSK-004, TSK-007 | erro identifica artefato sem expor conteúdo |
| NFR-005 | TSK-004, TSK-007 | payload malicioso tratado como dado |
| NFR-006 | todas | diff do núcleo científico permanece vazio |
| NFR-007 | TSK-004, TSK-009 | CI remoto sem dependência remota do produto; nenhum processamento pesado no notebook do fundador |
