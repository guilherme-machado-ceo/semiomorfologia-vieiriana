# Tasks — Arquitetura de governança de IA

## Estado desta spec

A Sprint 1A formaliza a ADR-0002, os requisitos, o design e o backlog. As tarefas de implementação abaixo não são iniciadas automaticamente. Em especial, esta spec não autoriza a Sprint 2A.1 nem alterações no núcleo científico.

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
- **Critérios de aceitação:** biblioteca padrão; validação de campos obrigatórios; estados desconhecidos explícitos; múltiplos anotadores; perfil PANVIEIRA verifica quantidade, famílias e cegamento; commit, estado do worktree, Python e dependências são representáveis; nenhuma dependência de fornecedor.
- **Testes:** manifesto mínimo válido, campo ausente, múltiplos anotadores, versão incompatível, perfil com um anotador, famílias iguais, cegamento desconhecido e campos de runtime.
- **Riscos:** schema excessivamente amplo ou acoplado às verticais atuais.
- **Esforço:** 1–1,5 dia.
- **Rollback:** remover módulo isolado sem tocar nos geradores.

## TSK-003 — Canonicalização e integridade

- **Requisitos:** REQ-002, REQ-005, REQ-013 e NFR-001.
- **Arquivos potenciais:** módulo de integridade e testes.
- **Dependências:** TSK-002.
- **Critérios de aceitação:** hash estável; alteração de byte detectada; material separado de execução; distinção documentada entre integridade e autenticidade.
- **Testes:** reordenação de chaves, alteração de fonte, mudança apenas de timestamp e rejeição de NaN/Infinity.
- **Riscos:** canonicalização incompatível entre versões.
- **Esforço:** 1 dia.
- **Rollback:** preservar hashes existentes e retirar apenas hash canônico do sidecar.

## TSK-004 — Verificador offline

- **Requisitos:** REQ-002, REQ-006, REQ-013 e REQ-017.
- **Arquivos potenciais:** módulo verificador, CLI e testes.
- **Dependências:** TSK-002 e TSK-003.
- **Critérios de aceitação:** zero rede; códigos de saída documentados; detecção de arquivo ausente e hash divergente; bloqueio de path traversal; mensagens sem segredos.
- **Testes:** pacote íntegro, fonte adulterada, saída adulterada, caminho `../` e schema desconhecido.
- **Riscos:** falsos positivos em caminhos relativos.
- **Esforço:** 1–1,5 dia.
- **Rollback:** remover CLI e manter sidecars apenas como documentação.

## TSK-005 — Adaptador Humanidades

- **Requisitos:** REQ-001–010, REQ-012 e REQ-015.
- **Arquivos potenciais:** adaptador Humanidades e testes.
- **Dependências:** TSK-002–004.
- **Critérios de aceitação:** registra corpus, manual, anotadores, hashes, auditoria e matching; demonstra ou nega explicitamente quantidade, diversidade de famílias e cegamento; preserva IDs legados; `semantic_validity = not_measured`; não altera `concordancia.json`.
- **Testes:** manifesto do artefato atual, F1 classificado como concordância, hashes, estabilidade dos IDs, controles do perfil PANVIEIRA e igualdade byte a byte do JSON legado.
- **Riscos:** acoplamento aos nomes atuais dos modelos.
- **Esforço:** 1 dia.
- **Rollback:** remover adaptador sem impacto na vertical.

## TSK-006 — Adaptador Jurídico e curadoria

- **Requisitos:** REQ-001–012 e REQ-015.
- **Arquivos potenciais:** adaptador Jurídico e testes.
- **Dependências:** TSK-002–004.
- **Critérios de aceitação:** registra anotadores separadamente; demonstra ou nega explicitamente quantidade, diversidade de famílias e cegamento; `concordance = not_computed`; registra decisões, pareceres consultados e escopo; preserva IDs legados; detecta classe desconhecida e decisão sem alvo; não altera `obrigacoes.json`.
- **Testes:** curadoria válida, parecer ausente registrado como limitação, dispositivo inexistente, classe não definida, estabilidade dos IDs, curadoria ausente e fallback legado registrado como limitação.
- **Riscos:** expor inconsistências que exigem decisão de migração.
- **Esforço:** 1–1,5 dia.
- **Rollback:** manter curadoria atual e remover somente o adaptador.

## TSK-007 — Política de eventos, falhas e dados públicos

- **Requisitos:** REQ-011, REQ-012 e REQ-016–018.
- **Arquivos potenciais:** módulo de eventos, política de publicação e testes.
- **Dependências:** TSK-002.
- **Critérios de aceitação:** falhas e abstenções distintas; allowlist pública; ausência de credenciais; logs não descritos como imutáveis; backend e fallback registrados; revisão especializada opcional representável; sensibilidade e política de publicação registráveis; limites de arquivos e bytes; recursos externos exigem registro de autorização; fine-tuning, treinamento e GPU não são requisitos.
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
- **Dependências:** TSK-005–007.
- **Critérios de aceitação:** sidecars opcionais; artefatos legados inalterados; testes sem rede; nenhuma dependência nova; CI verifica manifestos.
- **Testes:** geração repetida, comparação byte a byte, Python 3.10/3.12 e manifesto adulterado.
- **Riscos:** aumento do tempo de CI ou alteração acidental dos artefatos públicos.
- **Esforço:** 1–2 dias.
- **Rollback:** desativar integração shadow sem remover os módulos.

## TSK-010 — Reconciliar claims da interface

- **Requisitos:** REQ-007–012 e REQ-017.
- **Arquivos potenciais:** interface, testes de texto e documentação.
- **Dependências:** decisão específica do fundador.
- **Critérios de aceitação:** elimina contradição entre “revisor humano pendente” e curadoria; mantém aviso jurídico; explicita que literalidade não prova interpretação; distingue propostas de obrigações reconciliadas; não alega acurácia.
- **Testes:** assertions de interface, busca por claims incompatíveis e sintaxe JavaScript.
- **Riscos:** mudança involuntária do posicionamento do produto.
- **Esforço:** 0,5–1 dia.
- **Rollback:** reverter somente os textos.

## Ordem recomendada de PRs futuros

1. ADR e contrato aprovados.
2. Schema e canonicalização.
3. Verificador offline.
4. Adaptador Humanidades.
5. Adaptador Jurídico.
6. Eventos e política de publicação.
7. Integração shadow.
8. Exportação de evidências.
9. Claims da interface, após decisão de produto.

Cada PR futuro deve permanecer pequeno, reversível e vinculado aos requisitos correspondentes.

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
| REQ-009 | TSK-005, TSK-006 | `not_measured` e ausência de inferência de acurácia |
| REQ-010 | TSK-005, TSK-006 | matching de Humanidades e `not_computed` no Jurídico |
| REQ-011 | TSK-006, TSK-007 | decisão, parecer, revisão opcional e `supersedes` |
| REQ-012 | TSK-002, TSK-007 | distinção entre unknown, abstenção e falha |
| REQ-013 | TSK-004, TSK-009 | execução com rede bloqueada |
| REQ-014 | TSK-008 | exportação íntegra e sem segredos |
| REQ-015 | TSK-005, TSK-006, TSK-009 | adaptadores e igualdade byte a byte dos legados |
| REQ-016 | TSK-007, TSK-009 | limite de bytes, autorização externa e zero chamada paga |
| REQ-017 | TSK-004, TSK-007, TSK-008 | path traversal, segredo e política de sensibilidade |
| REQ-018 | TSK-002, TSK-007 | manifesto sem fornecedor obrigatório e sem fine-tuning |
| NFR-001 | TSK-003 | hash material determinístico |
| NFR-002 | TSK-005, TSK-006, TSK-009 | snapshots legados inalterados |
| NFR-003 | TSK-004 | códigos de saída para falhas |
| NFR-004 | TSK-004, TSK-007 | erro identifica artefato sem expor conteúdo |
| NFR-005 | TSK-004, TSK-007 | payload malicioso tratado como dado |
| NFR-006 | todas | diff do núcleo científico permanece vazio |
